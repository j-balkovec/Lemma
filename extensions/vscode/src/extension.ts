import * as vscode from 'vscode';
import { createHash } from 'node:crypto';
import { basename, join } from 'node:path';
import { Infoview, type InspectorState } from './infoview';
import { LanguageWorkerClient, probePython } from './workerClient';
import { discoverPython, workspaceTrustError } from './pythonDiscovery';
import {
  parsePin,
  pinEdit,
  pinMismatches,
  quickFixes,
  resultHints,
} from './assist';
import {
  callContexts,
  helpEntries,
  inComment,
  isDeclarationContext,
  signatureRanges,
  timedOutLines,
  utf16Column,
  visibleSymbols,
  wordAt,
  type Analysis,
  type CatalogEntry,
  type ExecutionLine,
  type ExecutionSnapshot,
  type SourceDocument,
  type SourceSymbol,
} from './model';

interface Snapshot {
  documents: SourceDocument[];
  versions: Map<string, number>;
  key: string;
}

interface ActiveRun {
  uri: string;
  revision: string;
  client: LanguageWorkerClient;
  sourceLines: string[];
  progress: Map<number, ExecutionLine | undefined>;
  received: boolean;
  refresh?: NodeJS.Timeout;
}

class LanguageHost implements vscode.Disposable {
  private readonly diagnostics =
    vscode.languages.createDiagnosticCollection('lemma');
  private readonly runDiagnostics =
    vscode.languages.createDiagnosticCollection('lemma-run');
  private readonly pinDiagnostics =
    vscode.languages.createDiagnosticCollection('lemma-pins');
  private readonly hintsChanged = new vscode.EventEmitter<void>();
  private readonly output = vscode.window.createOutputChannel('Lemma Math');
  private readonly status = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Right,
    50,
  );
  private readonly clients = new Map<string, LanguageWorkerClient>();
  private readonly cache = new Map<string, Promise<Analysis>>();
  private readonly interpreters = new Map<string, Promise<string>>();
  private readonly timers = new Map<string, NodeJS.Timeout>();
  private readonly reported = new Set<string>();
  private readonly subscriptions: vscode.Disposable[] = [];
  private readonly root: string;
  private readonly infoview: Infoview;
  private lastLemmaEditor: vscode.TextEditor | undefined;
  private lastActiveLemmaDocument: vscode.TextDocument | undefined;
  private activeRun: ActiveRun | undefined;
  private runGeneration = 0;
  private executionWorker:
    { key: string; client: LanguageWorkerClient } | undefined;
  private pendingRun: { uri: string; timer: NodeJS.Timeout } | undefined;
  private lastRun:
    | {
        uri: string;
        revision: string;
        status: 'ready' | 'error';
        message: string;
        lines: ExecutionLine[];
        sourceLines: string[];
      }
    | undefined;

  constructor(context: vscode.ExtensionContext) {
    this.root = context.extensionPath;
    const activeDocument = vscode.window.activeTextEditor?.document;
    if (activeDocument?.languageId === 'lemma')
      this.lastActiveLemmaDocument = activeDocument;
    this.infoview = new Infoview(
      context.extensionUri,
      (line) => void this.revealInfoviewLine(line),
    );
    if (vscode.window.activeTextEditor?.document.languageId === 'lemma')
      this.lastLemmaEditor = vscode.window.activeTextEditor;
    this.status.text = '$(symbol-operator) Lemma';
    this.status.command = 'lemma.runFile';
    this.status.tooltip =
      'Lemma: source-order IntelliSense and explicit program execution';
    this.subscriptions.push(
      this.diagnostics,
      this.runDiagnostics,
      this.pinDiagnostics,
      this.hintsChanged,
      this.output,
      this.status,
      this.infoview,
    );
    const selector: vscode.DocumentSelector = { language: 'lemma' };
    this.subscriptions.push(
      vscode.languages.registerCompletionItemProvider(
        selector,
        {
          provideCompletionItems: (document, position, token) =>
            this.completions(document, position, token),
        },
        '(',
        ',',
      ),
      vscode.languages.registerHoverProvider(selector, {
        provideHover: (document, position) => this.hover(document, position),
      }),
      vscode.languages.registerSignatureHelpProvider(
        selector,
        {
          provideSignatureHelp: (document, position) =>
            this.signature(document, position),
        },
        '(',
        ',',
      ),
      vscode.languages.registerDefinitionProvider(selector, {
        provideDefinition: (document, position) =>
          this.definition(document, position),
      }),
      vscode.languages.registerDocumentSymbolProvider(selector, {
        provideDocumentSymbols: (document) => this.documentSymbols(document),
      }),
      vscode.languages.registerCodeActionsProvider(
        selector,
        {
          provideCodeActions: (document, _range, context) =>
            this.codeActions(document, context),
        },
        { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] },
      ),
      vscode.languages.registerInlayHintsProvider(selector, {
        onDidChangeInlayHints: this.hintsChanged.event,
        provideInlayHints: (document, range) =>
          this.inlayHints(document, range),
      }),
      vscode.workspace.onDidOpenTextDocument((document) =>
        this.schedule(document),
      ),
      vscode.workspace.onDidChangeTextDocument((event) => {
        if (event.document.languageId === 'lemma') {
          this.cache.clear();
          if (event.contentChanges.length) {
            this.runDiagnostics.delete(event.document.uri);
            this.pinDiagnostics.delete(event.document.uri);
            this.hintsChanged.fire();
          }
          if (
            event.contentChanges.length &&
            this.autoRunMode(event.document) === 'onType'
          )
            this.scheduleRun(event.document);
          this.updateInspector();
          this.scheduleAll();
        }
      }),
      vscode.workspace.onDidSaveTextDocument((document) => {
        if (
          document.languageId === 'lemma' &&
          this.autoRunMode(document) === 'onSave' &&
          vscode.workspace.isTrusted
        )
          void this.runDocument(document, false);
      }),
      vscode.workspace.onDidCloseTextDocument((document) => {
        const key = document.uri.toString();
        const timer = this.timers.get(key);
        if (timer) clearTimeout(timer);
        this.timers.delete(key);
        this.diagnostics.delete(document.uri);
        this.runDiagnostics.delete(document.uri);
        this.pinDiagnostics.delete(document.uri);
        if (this.pendingRun?.uri === key) this.clearPendingRun();
        if (this.activeRun?.uri === key) this.cancelRun();
        this.cache.clear();
      }),
      vscode.workspace.onDidChangeConfiguration((event) => {
        if (event.affectsConfiguration('lemma')) this.restart();
      }),
      vscode.workspace.onDidGrantWorkspaceTrust(() => this.restart()),
      vscode.window.onDidChangeTextEditorSelection((event) => {
        if (event.textEditor === this.lastLemmaEditor) this.updateInspector();
      }),
      vscode.window.onDidChangeActiveTextEditor((editor) => {
        if (editor?.document.languageId === 'lemma') {
          this.lastLemmaEditor = editor;
          this.infoview.open();
        }
        if (editor)
          this.lastActiveLemmaDocument =
            editor.document.languageId === 'lemma'
              ? editor.document
              : undefined;
        this.updateStatus();
        this.updateInspector();
      }),
      vscode.commands.registerCommand('lemma.openInfoview', () => {
        this.infoview.open(true);
        this.updateInspector();
      }),
      vscode.commands.registerCommand('lemma.runFile', () =>
        this.runActiveDocument(),
      ),
      vscode.commands.registerCommand('lemma.configurePython', () =>
        this.configurePython(),
      ),
      vscode.commands.registerCommand('lemma.restartLanguageService', () =>
        this.restart(),
      ),
      vscode.commands.registerCommand('lemma.updatePins', () =>
        this.updatePins(),
      ),
    );
    this.scheduleAll();
    if (this.lastLemmaEditor) this.infoview.open();
    this.updateStatus();
    this.updateInspector();
  }

  private updateStatus(): void {
    const document = vscode.window.activeTextEditor?.document;
    if (document?.languageId !== 'lemma') {
      this.status.hide();
      return;
    }
    const uri = document.uri.toString();
    if (this.activeRun?.uri === uri || this.pendingRun?.uri === uri)
      this.status.text = '$(sync~spin) Lemma: running';
    else if (
      this.lastRun?.uri === uri &&
      this.lastRun.message === 'Run timed out'
    )
      this.status.text = '$(warning) Lemma: timed out';
    else if (this.lastRun?.uri === uri && this.lastRun.status === 'ready') {
      const errors = this.lastRun.lines.filter(
        (line) => line.kind === 'error',
      ).length;
      this.status.text = errors
        ? `$(error) Lemma: ${errors} errors`
        : '$(check) Lemma: ok';
    } else this.status.text = '$(play) Lemma: run';
    this.status.tooltip = 'Run the current Lemma file';
    this.status.show();
  }

  private updateInspector(): void {
    this.updateStatus();
    const document = this.activeLemmaDocument();
    if (!document) {
      this.updateViews({
        document: '',
        status: 'idle',
        message: 'Open a Lemma file and run it to inspect its values.',
        lines: [],
      });
      return;
    }

    const uri = document.uri.toString();
    const label = basename(document.uri.fsPath) || 'Untitled Lemma';
    const revision = this.revision(document.getText());
    if (this.activeRun?.uri === uri || this.pendingRun?.uri === uri) {
      const run = this.activeRun?.uri === uri ? this.activeRun : undefined;
      const previous = this.lastRun?.uri === uri ? this.lastRun.lines : [];
      const merged = new Map(previous.map((line) => [line.line, line]));
      if (run)
        for (const [line, result] of run.progress) {
          if (result) merged.set(line, result);
          else merged.delete(line);
        }
      this.updateViews({
        document: label,
        status: 'running',
        message: 'Updating… Previous results may be stale.',
        lines: [...merged.values()].sort((a, b) => a.line - b.line),
      });
      return;
    }

    if (this.lastRun?.uri === uri) {
      const stale = revision !== this.lastRun.revision;
      this.updateViews({
        document: label,
        status: stale ? 'stale' : this.lastRun.status,
        message: stale
          ? 'Source changed since the latest run. Run again to refresh these values.'
          : this.lastRun.message,
        lines: this.lastRun.lines,
      });
      return;
    }

    this.updateViews({
      document: label,
      status: 'idle',
      message: vscode.workspace.isTrusted
        ? 'Ready to run. Use Run File to inspect this buffer.'
        : 'Trust this workspace to run Lemma programs.',
      lines: [],
    });
  }

  private updateViews(state: InspectorState): void {
    const editor = this.lastLemmaEditor;
    if (!editor || editor.document.isClosed || !state.document) return;
    if (
      this.activeLemmaDocument()?.uri.toString() !==
      editor.document.uri.toString()
    )
      return;
    this.infoview.update(state, editor.selection.active.line + 1);
  }

  private async revealInfoviewLine(line: number): Promise<void> {
    const editor = this.lastLemmaEditor;
    if (!editor || editor.document.isClosed || line > editor.document.lineCount)
      return;
    const shown = await vscode.window.showTextDocument(
      editor.document,
      editor.viewColumn,
    );
    const position = new vscode.Position(line - 1, 0);
    shown.selection = new vscode.Selection(position, position);
    shown.revealRange(
      new vscode.Range(position, position),
      vscode.TextEditorRevealType.InCenterIfOutsideViewport,
    );
  }

  private revision(source: string): string {
    return createHash('sha256').update(source).digest('hex');
  }

  private activeLemmaDocument(): vscode.TextDocument | undefined {
    const active = vscode.window.activeTextEditor?.document;
    if (active) return active.languageId === 'lemma' ? active : undefined;
    return this.lastActiveLemmaDocument?.isClosed
      ? undefined
      : this.lastActiveLemmaDocument;
  }

  private autoRunMode(document: vscode.TextDocument): string {
    return vscode.workspace
      .getConfiguration('lemma', document.uri)
      .get<string>('autoRun', 'onType');
  }

  private clearPendingRun(): void {
    if (this.pendingRun) clearTimeout(this.pendingRun.timer);
    this.pendingRun = undefined;
  }

  private cancelRun(): void {
    this.runGeneration += 1;
    const run = this.activeRun;
    this.activeRun = undefined;
    if (run?.refresh) clearTimeout(run.refresh);
    if (run && !run.received) {
      run.client.dispose();
      if (this.executionWorker?.client === run.client)
        this.executionWorker = undefined;
    }
  }

  private scheduleRun(document: vscode.TextDocument): void {
    if (!vscode.workspace.isTrusted) return;
    this.clearPendingRun();
    this.cancelRun();
    this.runDiagnostics.delete(document.uri);
    const delay = vscode.workspace
      .getConfiguration('lemma', document.uri)
      .get<number>('autoRunDelay', 400);
    this.pendingRun = {
      uri: document.uri.toString(),
      timer: setTimeout(() => {
        this.pendingRun = undefined;
        if (
          !document.isClosed &&
          vscode.workspace.isTrusted &&
          this.autoRunMode(document) === 'onType'
        )
          void this.runDocument(document, false);
      }, delay),
    };
  }

  private async runActiveDocument(): Promise<ExecutionSnapshot | undefined> {
    const document = this.activeLemmaDocument();
    if (!document) {
      const message = 'Open a .lemma file before running Lemma.';
      this.updateViews({
        document: '',
        status: 'error',
        message,
        lines: [],
      });
      void vscode.window.showWarningMessage(message);
      return undefined;
    }
    return this.runDocument(document, true);
  }

  private async runDocument(
    document: vscode.TextDocument,
    manual: boolean,
  ): Promise<ExecutionSnapshot | undefined> {
    const trustError = workspaceTrustError(vscode.workspace.isTrusted);
    if (trustError) {
      const message = trustError;
      this.updateViews({
        document: basename(document.uri.fsPath) || 'Untitled Lemma',
        status: 'error',
        message,
        lines: [],
      });
      if (manual)
        void vscode.window
          .showWarningMessage(message, 'Manage Workspace Trust')
          .then((choice) => {
            if (choice)
              void vscode.commands.executeCommand('workbench.trust.manage');
          });
      return undefined;
    }
    this.clearPendingRun();
    this.cancelRun();
    const generation = this.runGeneration;

    const uri = document.uri.toString();
    this.runDiagnostics.delete(document.uri);
    const source = document.getText();
    const revision = this.revision(source);
    const version = document.version;
    const label = basename(document.uri.fsPath) || 'Untitled Lemma';
    const timeout = vscode.workspace
      .getConfiguration('lemma', document.uri)
      .get<number>('executionTimeout', 15000);
    const lineTimeout = vscode.workspace
      .getConfiguration('lemma', document.uri)
      .get<number>('lineTimeout', 0);
    let python: string;
    try {
      python = await this.python(document.uri);
      if (
        !vscode.workspace.isTrusted ||
        document.isClosed ||
        document.version !== version ||
        generation !== this.runGeneration
      )
        return undefined;
    } catch (error) {
      if (
        generation !== this.runGeneration ||
        document.isClosed ||
        document.version !== version ||
        !vscode.workspace.isTrusted
      )
        return undefined;
      const message =
        error instanceof Error ? error.message : 'Python discovery failed.';
      this.lastRun = {
        uri,
        revision,
        status: 'error',
        message: `Run failed: ${message}`,
        lines: [],
        sourceLines: source.split('\n'),
      };
      this.output.appendLine(`Run failed for ${label}: ${message}`);
      this.updateInspector();
      if (manual)
        void vscode.window.showErrorMessage(
          `Lemma run failed: ${message}`,
          'Configure Python',
        );
      return undefined;
    }
    const key = JSON.stringify([python, timeout, lineTimeout]);
    if (this.executionWorker?.key !== key) {
      this.executionWorker?.client.dispose();
      this.executionWorker = {
        key,
        client: new LanguageWorkerClient(
          python,
          join(this.root, 'python/lemma_tooling/launch.py'),
          timeout,
          lineTimeout,
        ),
      };
    }
    const client = this.executionWorker.client;
    const run: ActiveRun = {
      uri,
      revision,
      client,
      sourceLines: source.split('\n'),
      progress: new Map(),
      received: false,
    };
    this.activeRun = run;
    this.updateInspector();
    try {
      const result = await client.runStreaming(source, uri, (line, value) => {
        if (
          this.activeRun !== run ||
          document.isClosed ||
          document.version !== version ||
          !vscode.workspace.isTrusted
        )
          return;
        run.progress.set(line, value);
        if (!run.refresh)
          run.refresh = setTimeout(() => {
            delete run.refresh;
            if (this.activeRun === run) this.updateInspector();
          }, 50);
      });
      run.received = true;
      if (
        this.activeRun !== run ||
        document.isClosed ||
        document.version !== version ||
        !vscode.workspace.isTrusted
      )
        return undefined;
      const analysis = await this.analyze(document, this.snapshot(document));
      if (
        this.activeRun !== run ||
        document.isClosed ||
        document.version !== version ||
        !vscode.workspace.isTrusted
      )
        return undefined;
      const parseRanges = analysis.diagnostics
        .filter((item) => item.uri === uri)
        .map((item) => {
          const start = this.position(document, item.line, item.column);
          const end = this.position(
            document,
            item.end_line ?? item.line,
            item.end_column ?? item.column + 1,
          );
          return new vscode.Range(start, end.isBefore(start) ? start : end);
        });
      const diagnostics = result.lines.flatMap((line) => {
        if (line.kind !== 'error') return [];
        const start = this.position(
          document,
          line.error.line,
          line.error.column,
        );
        const end = this.position(
          document,
          line.error.end_line ?? line.error.line,
          line.error.end_column ?? line.error.column + 1,
        );
        const range = new vscode.Range(
          start,
          end.isBefore(start) ? start : end,
        );
        if (parseRanges.some((existing) => existing.isEqual(range))) return [];
        const diagnostic = new vscode.Diagnostic(
          range,
          `${line.error.message}\n${line.error.suggestion}`,
          vscode.DiagnosticSeverity.Error,
        );
        diagnostic.source = 'lemma-run';
        return [diagnostic];
      });
      this.runDiagnostics.set(document.uri, diagnostics);
      this.pinDiagnostics.set(
        document.uri,
        this.pinsEnabled(document)
          ? pinMismatches(run.sourceLines, result.lines).map((pin) => {
              const diagnostic = new vscode.Diagnostic(
                new vscode.Range(
                  pin.line - 1,
                  pin.comment,
                  pin.line - 1,
                  Math.max(pin.end, pin.start),
                ),
                `Pinned result differs.\nExpected: ${pin.expected || '(empty)'}\nActual: ${pin.actual}`,
                vscode.DiagnosticSeverity.Warning,
              );
              diagnostic.source = 'lemma-pin';
              diagnostic.code = 'pin';
              return diagnostic;
            })
          : [],
      );
      const errors = result.lines.filter(
        (line) => line.kind === 'error',
      ).length;
      this.lastRun = {
        uri,
        revision,
        status: 'ready',
        message: `Run complete: ${result.lines.length} result(s), ${errors} error(s).${result.backend ? ` SymPy ${result.backend.version} (${result.backend.source}).` : ''}`,
        lines: result.lines,
        sourceLines: run.sourceLines,
      };
      this.hintsChanged.fire();
      return result;
    } catch (error) {
      if (
        this.activeRun !== run ||
        document.isClosed ||
        document.version !== version ||
        !vscode.workspace.isTrusted
      )
        return undefined;
      const message =
        error instanceof Error ? error.message : 'Program execution failed.';
      this.lastRun = {
        uri,
        revision,
        status: 'error',
        message: message.includes('deadline expired')
          ? 'Run timed out'
          : `Run failed: ${message}`,
        lines: message.includes('deadline expired')
          ? timedOutLines(run.sourceLines, run.progress)
          : [],
        sourceLines: run.sourceLines,
      };
      this.hintsChanged.fire();
      this.output.appendLine(`Run failed for ${label}: ${message}`);
      if (manual)
        void vscode.window
          .showErrorMessage(
            `Lemma run failed: ${message}`,
            'Configure Python',
            'Show Output',
          )
          .then((choice) => {
            if (choice === 'Configure Python') void this.configurePython();
            if (choice === 'Show Output') this.output.show();
          });
      return undefined;
    } finally {
      if (run.refresh) clearTimeout(run.refresh);
      if (this.activeRun === run) {
        this.activeRun = undefined;
        this.updateInspector();
      }
    }
  }

  private snapshot(document: vscode.TextDocument): Snapshot {
    const sources = [document];
    return {
      documents: sources.map((item) => ({
        uri: item.uri.toString(),
        text: item.getText(),
      })),
      versions: new Map(
        sources.map((item) => [item.uri.toString(), item.version]),
      ),
      key: JSON.stringify(
        sources.map((item) => [item.uri.toString(), item.version]),
      ),
    };
  }

  private python(resource?: vscode.Uri): Promise<string> {
    const configured = vscode.workspace
      .getConfiguration('lemma', resource)
      .get<string>('pythonPath', '')
      .trim();
    const workspaces = (vscode.workspace.workspaceFolders ?? []).map(
      (folder) => folder.uri.fsPath,
    );
    const key = JSON.stringify([configured, workspaces]);
    let result = this.interpreters.get(key);
    if (!result) {
      result = discoverPython(configured, workspaces);
      this.interpreters.set(key, result);
      void result.catch(() => this.interpreters.delete(key));
    }
    return result;
  }

  private async analyze(
    document: vscode.TextDocument,
    snapshot: Snapshot,
  ): Promise<Analysis> {
    if (!vscode.workspace.isTrusted) return { symbols: [], diagnostics: [] };
    let result = this.cache.get(snapshot.key);
    if (!result) {
      const timeout = vscode.workspace
        .getConfiguration('lemma', document.uri)
        .get<number>('analysisTimeout', 5000);
      result = this.python(document.uri)
        .then((python) =>
          this.worker(python, timeout).analyze(snapshot.documents),
        )
        .catch((error: unknown) => {
          const message =
            error instanceof Error ? error.message : 'Source analysis failed.';
          if (!this.reported.has(message)) {
            this.output.appendLine(message);
            this.reported.add(message);
          }
          this.status.tooltip = `${message}\nUse Lemma: Configure Python Interpreter. Builtin help remains available.`;
          return { symbols: [], diagnostics: [] };
        });
      if (this.cache.size >= 64) {
        const oldest = this.cache.keys().next().value;
        if (oldest) this.cache.delete(oldest);
      }
      this.cache.set(snapshot.key, result);
    }
    return result;
  }

  private worker(python: string, timeout: number): LanguageWorkerClient {
    const key = JSON.stringify([python, timeout]);
    let client = this.clients.get(key);
    if (client) return client;
    if (this.clients.size >= 4) {
      const oldest = this.clients.keys().next().value;
      if (oldest) {
        this.clients.get(oldest)?.dispose();
        this.clients.delete(oldest);
      }
    }
    client = new LanguageWorkerClient(
      python,
      join(this.root, 'python/lemma_tooling/launch.py'),
      timeout,
    );
    this.clients.set(key, client);
    return client;
  }

  private scheduleAll(): void {
    for (const document of vscode.workspace.textDocuments)
      this.schedule(document);
  }
  private schedule(document: vscode.TextDocument): void {
    if (document.languageId !== 'lemma') return;
    const key = document.uri.toString();
    const previous = this.timers.get(key);
    if (previous) clearTimeout(previous);
    const delay = vscode.workspace
      .getConfiguration('lemma', document.uri)
      .get<number>('analysisDelay', 200);
    this.timers.set(
      key,
      setTimeout(() => {
        this.timers.delete(key);
        void this.refresh(document);
      }, delay),
    );
  }

  private position(
    document: vscode.TextDocument,
    line: number,
    column: number,
  ): vscode.Position {
    const row = Math.max(0, Math.min(document.lineCount - 1, line - 1));
    return new vscode.Position(
      row,
      Math.min(
        document.lineAt(row).text.length,
        utf16Column(document.lineAt(row).text, column),
      ),
    );
  }

  private async refresh(document: vscode.TextDocument): Promise<void> {
    if (document.isClosed) return;
    const snapshot = this.snapshot(document);
    const analysis = await this.analyze(document, snapshot);
    if (
      document.isClosed ||
      [...snapshot.versions].some(
        ([uri, version]) =>
          !vscode.workspace.textDocuments.some(
            (item) => item.uri.toString() === uri && item.version === version,
          ),
      )
    )
      return;
    this.diagnostics.set(
      document.uri,
      analysis.diagnostics
        .filter((item) => item.uri === document.uri.toString())
        .map((item) => {
          const start = this.position(document, item.line, item.column);
          const end = this.position(
            document,
            item.end_line ?? item.line,
            item.end_column ?? item.column + 1,
          );
          const diagnostic = new vscode.Diagnostic(
            new vscode.Range(start, end.isBefore(start) ? start : end),
            `${item.message}\n${item.suggestion}`,
            vscode.DiagnosticSeverity.Error,
          );
          diagnostic.source = 'Lemma';
          return diagnostic;
        }),
    );
  }

  private async context(
    document: vscode.TextDocument,
    position: vscode.Position,
  ): Promise<{ symbols: SourceSymbol[]; entries: CatalogEntry[] }> {
    const snapshot = this.snapshot(document);
    const analysis = await this.analyze(document, snapshot);
    const symbols = visibleSymbols(
      analysis,
      snapshot.documents,
      document.uri.toString(),
      position.line,
      position.character,
    );
    return {
      symbols,
      entries: helpEntries(
        symbols,
        isDeclarationContext(
          document.getText().slice(0, document.offsetAt(position)),
        ),
      ),
    };
  }

  private markdown(entry: CatalogEntry): vscode.MarkdownString {
    const markdown = new vscode.MarkdownString();
    markdown.appendCodeblock(entry.signature, 'lemma');
    markdown.appendText(entry.description);
    markdown.isTrusted = false;
    return markdown;
  }

  private async completions(
    document: vscode.TextDocument,
    position: vscode.Position,
    token: vscode.CancellationToken,
  ): Promise<vscode.CompletionItem[]> {
    const line = document.lineAt(position.line).text;
    if (inComment(line, position.character)) return [];
    const context = await this.context(document, position);
    if (token.isCancellationRequested) return [];
    const word = wordAt(line, position.character);
    return context.entries.map((entry) => {
      const kind =
        entry.kind === 'function' || entry.kind === 'declaration'
          ? vscode.CompletionItemKind.Function
          : entry.kind === 'variable'
            ? vscode.CompletionItemKind.Variable
            : entry.kind === 'constant'
              ? vscode.CompletionItemKind.Constant
              : vscode.CompletionItemKind.Keyword;
      const item = new vscode.CompletionItem(entry.name, kind);
      item.detail = entry.signature;
      item.documentation = this.markdown(entry);
      item.insertText = new vscode.SnippetString(entry.snippet);
      item.range = new vscode.Range(
        position.line,
        word?.start ?? position.character,
        position.line,
        word?.end ?? position.character,
      );
      return item;
    });
  }

  private async hover(
    document: vscode.TextDocument,
    position: vscode.Position,
  ): Promise<vscode.Hover | undefined> {
    const word = wordAt(
      document.lineAt(position.line).text,
      position.character,
    );
    if (!word) return undefined;
    const context = await this.context(document, position);
    const entry = context.entries.find((item) => item.name === word.word);
    return entry
      ? new vscode.Hover(
          this.markdown(entry),
          new vscode.Range(position.line, word.start, position.line, word.end),
        )
      : undefined;
  }

  private async signature(
    document: vscode.TextDocument,
    position: vscode.Position,
  ): Promise<vscode.SignatureHelp | undefined> {
    if (inComment(document.lineAt(position.line).text, position.character))
      return undefined;
    const call = callContexts(
      document.getText().slice(0, document.offsetAt(position)),
    ).at(-1);
    if (!call) return undefined;
    const context = await this.context(document, position);
    const entry = context.entries.find(
      (item) => item.name === call.name && item.parameters.length,
    );
    if (!entry) return undefined;
    const label =
      call.displayName === entry.name
        ? entry.signature
        : `${call.displayName}(${entry.parameters.join(', ')})`;
    const info = new vscode.SignatureInformation(label, this.markdown(entry));
    const ranges = signatureRanges(label);
    info.parameters = entry.parameters.map(
      (name, index) =>
        new vscode.ParameterInformation(
          ranges[Math.min(index, ranges.length - 1)] ?? name,
          name,
        ),
    );
    const help = new vscode.SignatureHelp();
    help.signatures = [info];
    help.activeSignature = 0;
    help.activeParameter = Math.min(
      call.parameter,
      entry.parameters.length - 1,
    );
    return help;
  }

  private async definition(
    document: vscode.TextDocument,
    position: vscode.Position,
  ): Promise<vscode.Location | undefined> {
    const word = wordAt(
      document.lineAt(position.line).text,
      position.character,
    );
    if (!word) return undefined;
    const context = await this.context(document, position);
    const symbol = context.symbols.find((item) => item.name === word.word);
    if (!symbol) return undefined;
    const target = await vscode.workspace.openTextDocument(
      vscode.Uri.parse(symbol.uri),
    );
    return new vscode.Location(
      target.uri,
      new vscode.Range(
        this.position(target, symbol.line, symbol.column),
        this.position(target, symbol.line, symbol.endColumn),
      ),
    );
  }

  private async documentSymbols(
    document: vscode.TextDocument,
  ): Promise<vscode.DocumentSymbol[]> {
    const snapshot = this.snapshot(document);
    const analysis = await this.analyze(document, snapshot);
    return analysis.symbols
      .filter((item) => item.uri === document.uri.toString())
      .map(
        (item) =>
          new vscode.DocumentSymbol(
            item.name,
            item.kind === 'function'
              ? `(${item.parameters.join(', ')})`
              : 'value',
            item.kind === 'function'
              ? vscode.SymbolKind.Function
              : vscode.SymbolKind.Variable,
            new vscode.Range(
              this.position(document, item.line, 1),
              this.position(document, item.line, item.endLineColumn),
            ),
            new vscode.Range(
              this.position(document, item.line, item.column),
              this.position(document, item.line, item.endColumn),
            ),
          ),
      );
  }

  private pinsEnabled(document: vscode.TextDocument): boolean {
    return vscode.workspace
      .getConfiguration('lemma', document.uri)
      .get<boolean>('checkPins', true);
  }

  private codeActions(
    document: vscode.TextDocument,
    context: vscode.CodeActionContext,
  ): vscode.CodeAction[] {
    return context.diagnostics.flatMap((diagnostic) => {
      const row = diagnostic.range.start.line;
      const line = document.lineAt(row).text;
      if (diagnostic.source === 'lemma-pin') {
        const pin = parsePin(line);
        const actual = diagnostic.message
          .split('\n')
          .find((part) => part.startsWith('Actual: '))
          ?.slice('Actual: '.length);
        if (!pin || actual === undefined) return [];
        const edit = pinEdit(line, pin, actual);
        const action = new vscode.CodeAction(
          'Update pin to the current result',
          vscode.CodeActionKind.QuickFix,
        );
        action.diagnostics = [diagnostic];
        action.isPreferred = true;
        action.edit = new vscode.WorkspaceEdit();
        action.edit.replace(
          document.uri,
          new vscode.Range(row, edit.start, row, edit.end),
          edit.text,
        );
        return [action];
      }
      if (diagnostic.source !== 'Lemma' && diagnostic.source !== 'lemma-run')
        return [];
      if (diagnostic.range.end.line !== row) return [];
      return quickFixes(
        diagnostic.message,
        line,
        diagnostic.range.start.character,
        diagnostic.range.end.character,
      ).map((fix) => {
        const action = new vscode.CodeAction(
          fix.title,
          vscode.CodeActionKind.QuickFix,
        );
        action.diagnostics = [diagnostic];
        action.isPreferred = fix.preferred ?? false;
        action.edit = new vscode.WorkspaceEdit();
        for (const edit of fix.edits)
          action.edit.replace(
            document.uri,
            new vscode.Range(row, edit.start, row, edit.end),
            edit.text,
          );
        return action;
      });
    });
  }

  private inlayHints(
    document: vscode.TextDocument,
    range: vscode.Range,
  ): vscode.InlayHint[] {
    const run = this.lastRun;
    if (
      !run ||
      run.uri !== document.uri.toString() ||
      !vscode.workspace
        .getConfiguration('lemma', document.uri)
        .get<boolean>('inlineResults', true)
    )
      return [];
    const current = document.getText().split('\n');
    return resultHints(run.sourceLines, run.lines, current)
      .filter(
        (hint) =>
          hint.line - 1 >= range.start.line && hint.line - 1 <= range.end.line,
      )
      .map((hint) => {
        const text = document.lineAt(hint.line - 1).text;
        const item = new vscode.InlayHint(
          new vscode.Position(hint.line - 1, text.length),
          hint.label,
        );
        item.paddingLeft = true;
        item.tooltip = hint.tooltip;
        return item;
      });
  }

  private async updatePins(): Promise<number> {
    const document = this.activeLemmaDocument();
    const run = this.lastRun;
    if (!document || run?.uri !== document.uri.toString()) {
      void vscode.window.showWarningMessage(
        'Run the Lemma file before updating its pins.',
      );
      return 0;
    }
    if (run.revision !== this.revision(document.getText())) {
      void vscode.window.showWarningMessage(
        'The file changed since the latest run. Run it again before updating pins.',
      );
      return 0;
    }
    const mismatches = pinMismatches(run.sourceLines, run.lines);
    if (!mismatches.length) return 0;
    const edit = new vscode.WorkspaceEdit();
    for (const pin of mismatches) {
      const line = document.lineAt(pin.line - 1).text;
      const change = pinEdit(line, pin, pin.actual);
      edit.replace(
        document.uri,
        new vscode.Range(pin.line - 1, change.start, pin.line - 1, change.end),
        change.text,
      );
    }
    await vscode.workspace.applyEdit(edit);
    return mismatches.length;
  }

  private restart(): void {
    this.clearPendingRun();
    this.cancelRun();
    this.executionWorker?.client.dispose();
    this.executionWorker = undefined;
    for (const client of this.clients.values()) client.dispose();
    this.clients.clear();
    this.cache.clear();
    this.interpreters.clear();
    this.reported.clear();
    this.lastRun = undefined;
    this.pinDiagnostics.clear();
    this.hintsChanged.fire();
    this.scheduleAll();
    this.updateInspector();
  }

  private async configurePython(): Promise<void> {
    if (!vscode.workspace.isTrusted) {
      void vscode.window.showWarningMessage(
        'Trust this workspace before configuring a Python host.',
      );
      return;
    }
    const selection = await vscode.window.showOpenDialog({
      title: 'Select a Python 3.11+ interpreter',
      canSelectMany: false,
      canSelectFiles: true,
      canSelectFolders: false,
    });
    const selected = selection?.[0];
    if (!selected) return;
    try {
      const versions = await vscode.window.withProgress(
        {
          location: vscode.ProgressLocation.Notification,
          title: 'Checking Python for Lemma',
        },
        () => probePython(selected.fsPath),
      );
      if (!vscode.workspace.isTrusted) return;
      await vscode.workspace
        .getConfiguration('lemma')
        .update(
          'pythonPath',
          selected.fsPath,
          vscode.workspace.workspaceFolders?.length
            ? vscode.ConfigurationTarget.Workspace
            : vscode.ConfigurationTarget.Global,
        );
      void vscode.window.showInformationMessage(
        `Lemma Python configured: ${selected.fsPath} (Python ${versions.python}). The SymPy source appears after a run.`,
      );
    } catch (error) {
      const message =
        error instanceof Error ? error.message : 'Python check failed.';
      void vscode.window.showErrorMessage(
        `${message} Select the Python executable (for example .venv/bin/python or .venv\\Scripts\\python.exe), with Python 3.11+ installed. The previous setting was kept.`,
      );
    }
  }

  dispose(): void {
    this.clearPendingRun();
    this.cancelRun();
    this.executionWorker?.client.dispose();
    this.executionWorker = undefined;
    for (const timer of this.timers.values()) clearTimeout(timer);
    for (const client of this.clients.values()) client.dispose();
    for (const subscription of this.subscriptions) subscription.dispose();
  }
}

export function activate(context: vscode.ExtensionContext): void {
  context.subscriptions.push(new LanguageHost(context));
}
