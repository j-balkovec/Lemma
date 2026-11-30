import {
  execFile,
  spawn,
  type ChildProcessWithoutNullStreams,
} from 'node:child_process';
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

/** Check the same isolated Python environment used by the language worker. */
export function probePython(
  python: string,
): Promise<{ python: string; sympy: string }> {
  const probe = [
    'import json, re, sys',
    'if sys.version_info < (3, 11): sys.exit(10)',
    'try:',
    ' import sympy',
    'except ImportError:',
    ' sys.exit(11)',
    "version = re.fullmatch(r'(\\d+)\\.(\\d+)(?:\\.\\d+)?', sympy.__version__)",
    'if not version or not ((1, 14) <= tuple(map(int, version.groups())) < (2, 0)): sys.exit(12)',
    "print(json.dumps({'python': sys.version.split()[0], 'sympy': sympy.__version__}))",
  ].join('\n');
  return new Promise((resolve, reject) => {
    execFile(
      python,
      ['-I', '-c', probe],
      { timeout: 10000, maxBuffer: 65536, windowsHide: true },
      (error, stdout) => {
        if (error) {
          const message =
            error.code === 10
              ? 'Python 3.11 or newer is required.'
              : error.code === 11
                ? 'SymPy is not installed in this Python environment.'
                : error.code === 12
                  ? 'SymPy 1.14 or newer, below version 2, is required.'
                  : error.killed
                    ? 'The Python check timed out.'
                    : 'Could not run the selected file as Python.';
          reject(new Error(message));
          return;
        }
        try {
          const result: unknown = JSON.parse(stdout);
          if (
            typeof result !== 'object' ||
            result === null ||
            !('python' in result) ||
            typeof result.python !== 'string' ||
            !('sympy' in result) ||
            typeof result.sympy !== 'string'
          )
            throw new Error('Invalid response');
          resolve({ python: result.python, sympy: result.sympy });
        } catch {
          reject(
            new Error('The selected Python returned an invalid response.'),
          );
        }
      },
    );
  });
}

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
          last !== sources.length
        )
          throw new Error('Invalid streaming completion.');
        return decodeExecution(
          { protocol: 1, id: identifier, lines },
          identifier,
        );
      },
      (value, identifier) => {
        if (typeof value !== 'object' || value === null || !('event' in value))
          return false;
        if (
          !('protocol' in value) ||
          value.protocol !== 1 ||
          value.event !== 'line' ||
          !('line' in value) ||
          typeof value.line !== 'number' ||
          value.line !== last + 1 ||
          value.line > sources.length ||
          !('result' in value)
        )
          throw new Error('Invalid streaming line.');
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
    );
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
