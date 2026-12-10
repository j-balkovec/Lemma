import { spawn, type ChildProcessWithoutNullStreams } from 'node:child_process';
import { dirname } from 'node:path';
import { createHash } from 'node:crypto';
import {
  decodeAnalysis,
  decodeExecution,
  type Analysis,
  type ExecutionSnapshot,
  type ExecutionLine,
  type SourceDocument,
} from './model';

const MAX_SOURCE_BYTES = 512 * 1024;
const MAX_DOCUMENTS = 128;
const MAX_LINES = 10000;
const MAX_PENDING_REQUESTS = 64;
const MAX_REQUEST_BYTES = 4 * 1024 * 1024;
const MAX_RESPONSE_BYTES = 2 * 1024 * 1024;

export { probePython } from './pythonDiscovery';

interface Pending {
  resolve: (value: unknown) => void;
  reject: (error: Error) => void;
  timer: NodeJS.Timeout;
  onMessage: ((response: unknown, identifier: number) => boolean) | undefined;
  bytes: number;
}

/** One owned Python worker. Deadline/protocol failures kill only that child. */
export class LanguageWorkerClient {
  private child: ChildProcessWithoutNullStreams | undefined;
  private buffer = Buffer.alloc(0);
  private sequence = 0;
  private readonly pending = new Map<number, Pending>();
  private disposed = false;
  private readonly python: string;
  private readonly launcher: string;
  private readonly timeout: number;
  private readonly lineTimeout: number;
  constructor(
    python: string,
    launcher: string,
    timeout: number,
    lineTimeout = 0,
  ) {
    this.python = python;
    this.launcher = launcher;
    this.timeout = timeout;
    this.lineTimeout = lineTimeout;
  }

  analyze(documents: SourceDocument[]): Promise<Analysis> {
    if (
      documents.length > MAX_DOCUMENTS ||
      documents.reduce(
        (total, item) => total + Buffer.byteLength(item.text),
        0,
      ) > MAX_SOURCE_BYTES
    )
      return Promise.reject(
        new Error('Source snapshot exceeds the analysis limit.'),
      );
    return this.request('analyze', { documents }, decodeAnalysis);
  }

  run(source: string): Promise<ExecutionSnapshot> {
    if (
      Buffer.byteLength(source) > MAX_SOURCE_BYTES ||
      source.split('\n').length > MAX_LINES
    )
      return Promise.reject(new Error('Program exceeds the execution limit.'));
    return this.request('run', { source }, decodeExecution);
  }

  runStreaming(
    source: string,
    document: string,
    progress: (line: number, result: ExecutionLine | undefined) => void,
  ): Promise<ExecutionSnapshot> {
    const sources = source.split('\n');
    if (
      Buffer.byteLength(source) > MAX_SOURCE_BYTES ||
      sources.length > MAX_LINES
    )
      return Promise.reject(new Error('Program exceeds the execution limit.'));
    const lines: ExecutionLine[] = [];
    let last = 0;
    let active = false;
    let lineTimer: NodeJS.Timeout | undefined;
    const revision = createHash('sha256').update(source).digest('hex');
    return this.request(
      'run',
      { source, document, stream: true },
      (value, identifier) => {
        if (
          typeof value === 'object' &&
          value !== null &&
          'error' in value &&
          typeof value.error === 'string'
        )
          throw new Error(value.error);
        if (
          typeof value !== 'object' ||
          value === null ||
          !('complete' in value) ||
          value.complete !== true ||
          !('revision' in value) ||
          value.revision !== revision ||
          last !== sources.length ||
          active
        )
          throw new Error('Invalid streaming completion.');
        return decodeExecution(
          {
            protocol: 1,
            id: identifier,
            lines,
            backend: (value as { backend?: unknown }).backend,
          },
          identifier,
        );
      },
      (value, identifier) => {
        if (typeof value !== 'object' || value === null || !('event' in value))
          return false;
        if (
          'protocol' in value &&
          value.protocol === 1 &&
          value.event === 'line-start' &&
          'line' in value &&
          typeof value.line === 'number' &&
          value.line === last + 1 &&
          value.line <= sources.length &&
          !active
        ) {
          active = true;
          if (this.lineTimeout > 0)
            lineTimer = setTimeout(
              () =>
                this.fail(new Error('Python worker line deadline expired.')),
              this.lineTimeout,
            );
          return true;
        }
        if (
          !('protocol' in value) ||
          value.protocol !== 1 ||
          value.event !== 'line' ||
          !active ||
          !('line' in value) ||
          typeof value.line !== 'number' ||
          value.line !== last + 1 ||
          value.line > sources.length ||
          !('result' in value)
        )
          throw new Error('Invalid streaming line.');
        if (lineTimer) clearTimeout(lineTimer);
        lineTimer = undefined;
        active = false;
        last = value.line as number;
        let result: ExecutionLine | undefined;
        if (value.result !== null) {
          result = decodeExecution(
            { protocol: 1, id: identifier, lines: [value.result] },
            identifier,
          ).lines[0];
          if (
            !result ||
            result.line !== last ||
            result.source !== sources[last - 1]?.replace(/\r$/, '')
          )
            throw new Error('Invalid streamed source.');
          lines.push(result);
        }
        progress(last, result);
        return true;
      },
    ).finally(() => {
      if (lineTimer) clearTimeout(lineTimer);
    });
  }

  private request<T>(
    method: 'analyze' | 'run',
    payload: Record<string, unknown>,
    decode: (value: unknown, identifier: number) => T,
    onMessage?: (value: unknown, identifier: number) => boolean,
  ): Promise<T> {
    if (this.disposed)
      return Promise.reject(new Error('Language service is closed.'));
    if (this.pending.size >= MAX_PENDING_REQUESTS)
      return Promise.reject(new Error('Too many Python worker requests.'));
    const identifier = ++this.sequence;
    const request =
      JSON.stringify({
        protocol: 1,
        id: identifier,
        method,
        ...payload,
      }) + '\n';
    if (Buffer.byteLength(request) > MAX_REQUEST_BYTES)
      return Promise.reject(
        new Error('Python worker request exceeds the size limit.'),
      );
    this.start();
    return new Promise<T>((resolve, reject) => {
      const timer = setTimeout(
        () => this.fail(new Error('Python worker deadline expired.')),
        this.timeout,
      );
      this.pending.set(identifier, {
        onMessage,
        bytes: 0,
        resolve: (value) => {
          try {
            resolve(decode(value, identifier));
          } catch (error) {
            reject(
              error instanceof Error
                ? error
                : new Error('Invalid Python worker response.'),
            );
          }
        },
        reject,
        timer,
      });
      const child = this.child!;
      child.stdin.write(request, (error) => {
        if (error && this.child === child)
          this.fail(new Error('Cannot send a Python worker request.'));
      });
    });
  }

  private start(): void {
    if (this.child) return;
    const child = spawn(this.python, ['-I', this.launcher], {
      cwd: dirname(this.launcher),
      stdio: 'pipe',
      windowsHide: true,
    });
    this.child = child;
    for (const stream of [child.stdin, child.stdout, child.stderr])
      stream.on('error', () => {
        if (this.child === child)
          this.fail(new Error('Python worker pipe failed.'));
      });
    child.stdout.on('data', (chunk: Buffer) => {
      if (this.child !== child) return;
      this.buffer = Buffer.concat([this.buffer, chunk]);
      if (this.buffer.length > MAX_RESPONSE_BYTES) {
        this.fail(new Error('Python worker output limit exceeded.'));
        return;
      }
      let newline: number;
      while ((newline = this.buffer.indexOf(10)) >= 0) {
        const line = this.buffer.subarray(0, newline).toString('utf8');
        this.buffer = this.buffer.subarray(newline + 1);
        try {
          const response: unknown = JSON.parse(line);
          const identifier =
            typeof response === 'object' &&
            response !== null &&
            'id' in response
              ? (response as { id: unknown }).id
              : undefined;
          if (typeof identifier !== 'number')
            throw new Error('Invalid Python worker request identifier.');
          const request = this.pending.get(identifier);
          if (!request) continue;
          request.bytes += Buffer.byteLength(line) + 1;
          if (request.bytes > MAX_RESPONSE_BYTES)
            throw new Error('Python worker output limit exceeded.');
          if (request.onMessage?.(response, identifier)) continue;
          this.pending.delete(identifier);
          clearTimeout(request.timer);
          request.resolve(response);
        } catch {
          this.fail(new Error('Invalid Python worker protocol response.'));
          return;
        }
      }
    });
    let stderrBytes = 0;
    let stderr = '';
    child.stderr.on('data', (chunk: Buffer) => {
      stderrBytes += chunk.length;
      stderr += chunk.toString('utf8');
      if (stderrBytes > 65536 && this.child === child)
        this.fail(new Error('Python worker error output exceeded its limit.'));
    });
    child.on('error', () => {
      if (this.child === child)
        this.fail(
          new Error(
            'Cannot start the selected Python. Check lemma.pythonPath or install Python 3.11+.',
          ),
        );
    });
    child.on('close', () => {
      if (this.child === child)
        this.fail(
          new Error(
            stderr.match(/LEMMA_STARTUP_ERROR: ([^\r\n]+)/)?.[1] ??
              'Python worker exited unexpectedly. Check the Lemma Math output.',
          ),
        );
    });
  }

  private fail(error: Error): void {
    const child = this.child;
    this.child = undefined;
    this.buffer = Buffer.alloc(0);
    if (child && child.exitCode === null) child.kill('SIGKILL');
    for (const request of this.pending.values()) {
      clearTimeout(request.timer);
      request.reject(error);
    }
    this.pending.clear();
  }

  dispose(): void {
    this.disposed = true;
    this.fail(new Error('Python worker closed.'));
  }
}
