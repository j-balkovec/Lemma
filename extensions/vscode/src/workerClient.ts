import { spawn, type ChildProcessWithoutNullStreams } from 'node:child_process';
import { dirname } from 'node:path';
import {
  decodeAnalysis,
  decodeExecution,
  type Analysis,
  type ExecutionSnapshot,
  type SourceDocument,
} from './model';

const MAX_SOURCE_BYTES = 512 * 1024;
const MAX_DOCUMENTS = 128;
const MAX_LINES = 10000;
const MAX_PENDING_REQUESTS = 64;
const MAX_REQUEST_BYTES = 4 * 1024 * 1024;
const MAX_RESPONSE_BYTES = 2 * 1024 * 1024;

interface Pending {
  resolve: (value: unknown) => void;
  reject: (error: Error) => void;
  timer: NodeJS.Timeout;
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
  constructor(python: string, launcher: string, timeout: number) {
    this.python = python;
    this.launcher = launcher;
    this.timeout = timeout;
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

  private request<T>(
    method: 'analyze' | 'run',
    payload: Record<string, unknown>,
    decode: (value: unknown, identifier: number) => T,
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
    child.stderr.on('data', (chunk: Buffer) => {
      stderrBytes += chunk.length;
      if (stderrBytes > 65536 && this.child === child)
        this.fail(new Error('Python worker error output exceeded its limit.'));
    });
    child.on('error', () => {
      if (this.child === child)
        this.fail(
          new Error(
            'Cannot start Python. Configure lemma.pythonPath with an environment containing SymPy.',
          ),
        );
    });
    child.on('exit', () => {
      if (this.child === child)
        this.fail(
          new Error(
            'Python worker exited. Check the selected Python environment and SymPy installation.',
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
