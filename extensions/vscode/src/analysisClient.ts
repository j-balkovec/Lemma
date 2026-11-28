import { spawn, type ChildProcessWithoutNullStreams } from 'node:child_process';
import { dirname } from 'node:path';
import { decodeAnalysis, type Analysis, type SourceDocument } from './model';

interface Pending {
  resolve: (value: Analysis) => void;
  reject: (error: Error) => void;
  timer: NodeJS.Timeout;
}

/** One owned parse-only process. Deadline/protocol failures kill only that child. */
export class AnalysisClient {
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
    if (this.disposed)
      return Promise.reject(new Error('Language service is closed.'));
    if (
      documents.length > 128 ||
      documents.reduce(
        (total, item) => total + Buffer.byteLength(item.text),
        0,
      ) >
        512 * 1024
    )
      return Promise.reject(
        new Error('Source snapshot exceeds the analysis limit.'),
      );
    if (this.pending.size >= 64)
      return Promise.reject(new Error('Too many source-analysis requests.'));
    const identifier = ++this.sequence;
    const request =
      JSON.stringify({
        protocol: 1,
        id: identifier,
        method: 'analyze',
        documents,
      }) + '\n';
    if (Buffer.byteLength(request) > 4 * 1024 * 1024)
      return Promise.reject(
        new Error('Analysis request exceeds the size limit.'),
      );
    this.start();
    return new Promise<Analysis>((resolve, reject) => {
      const timer = setTimeout(
        () => this.fail(new Error('Language-service deadline expired.')),
        this.timeout,
      );
      this.pending.set(identifier, { resolve, reject, timer });
      const child = this.child!;
      child.stdin.write(request, (error) => {
        if (error && this.child === child)
          this.fail(new Error('Cannot send a source-analysis request.'));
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
          this.fail(new Error('Language-service pipe failed.'));
      });
    child.stdout.on('data', (chunk: Buffer) => {
      if (this.child !== child) return;
      this.buffer = Buffer.concat([this.buffer, chunk]);
      if (this.buffer.length > 2 * 1024 * 1024) {
        this.fail(new Error('Language-service output limit exceeded.'));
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
            throw new Error('Invalid language-service request identifier.');
          const request = this.pending.get(identifier);
          if (!request) continue;
          this.pending.delete(identifier);
          clearTimeout(request.timer);
          try {
            request.resolve(decodeAnalysis(response, identifier));
          } catch (error) {
            request.reject(
              error instanceof Error
                ? error
                : new Error('Invalid analysis response.'),
            );
          }
        } catch {
          this.fail(new Error('Invalid language-service protocol response.'));
          return;
        }
      }
    });
    let stderrBytes = 0;
    child.stderr.on('data', (chunk: Buffer) => {
      stderrBytes += chunk.length;
      if (stderrBytes > 65536 && this.child === child)
        this.fail(
          new Error('Language-service error output exceeded its limit.'),
        );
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
            'Language service exited. Check the selected Python environment and SymPy installation.',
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
    this.fail(new Error('Language service closed.'));
  }
}
