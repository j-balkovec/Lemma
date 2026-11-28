import * as vscode from 'vscode';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { AnalysisClient } from './analysisClient';
import hostInfo from './generated/host.json';
import {
  callContexts,
  helpEntries,
  inComment,
  isDeclarationContext,
  legacyPlotOutput,
  notebookCells,
  signatureRanges,
  utf16Column,
  visibleSymbols,
  wordAt,
  type Analysis,
  type CatalogEntry,
  type SourceDocument,
  type SourceSymbol,
} from './model';

interface Snapshot {
  documents: SourceDocument[];
  versions: Map<string, number>;
  key: string;
}

class LanguageHost implements vscode.Disposable {
  private readonly diagnostics =
    vscode.languages.createDiagnosticCollection('lemma');
  private readonly output = vscode.window.createOutputChannel('Lemma Math');
  private readonly status = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Right,
    50,
  );
  private readonly clients = new Map<string, AnalysisClient>();
  private readonly cache = new Map<string, Promise<Analysis>>();
  private readonly timers = new Map<string, NodeJS.Timeout>();
  private readonly reported = new Set<string>();
  private readonly warnedNotebooks = new Set<string>();
  private readonly subscriptions: vscode.Disposable[] = [];
  private readonly root: string;

  constructor(root: string) {
    this.root = root;
    this.status.text = '$(symbol-operator) Lemma';
    this.status.command = 'lemma.configurePython';
    this.status.tooltip =
      'Lemma: source-order IntelliSense and parse-only diagnostics';
    this.subscriptions.push(this.diagnostics, this.output, this.status);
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
      vscode.workspace.onDidOpenTextDocument((document) =>
        this.schedule(document),
      ),
      vscode.workspace.onDidChangeTextDocument((event) => {
        if (event.document.languageId === 'lemma') {
          this.cache.clear();
          this.scheduleAll();
        }
      }),
      vscode.workspace.onDidCloseTextDocument((document) => {
        const key = document.uri.toString();
        const timer = this.timers.get(key);
        if (timer) clearTimeout(timer);
        this.timers.delete(key);
        this.diagnostics.delete(document.uri);
        this.cache.clear();
      }),
      vscode.workspace.onDidChangeConfiguration((event) => {
        if (event.affectsConfiguration('lemma')) this.restart();
      }),
      vscode.workspace.onDidGrantWorkspaceTrust(() => this.restart()),
      vscode.workspace.onDidOpenNotebookDocument((document) =>
        this.checkNotebook(document),
      ),
      vscode.workspace.onDidChangeNotebookDocument((event) =>
        this.checkNotebook(event.notebook),
      ),
      vscode.window.onDidChangeActiveTextEditor(() => this.updateStatus()),
      vscode.commands.registerCommand('lemma.configurePython', () =>
        this.configurePython(),
      ),
      vscode.commands.registerCommand('lemma.restartLanguageService', () =>
        this.restart(),
      ),
      vscode.commands.registerCommand('lemma.installKernel', () =>
        this.installKernel(),
      ),
      vscode.commands.registerCommand('lemma.newNotebook', () =>
        this.openNotebook(''),
      ),
      vscode.commands.registerCommand('lemma.openAsNotebook', () =>
        this.openNotebook(
          vscode.window.activeTextEditor?.document.getText() ?? '',
        ),
      ),
    );
    this.scheduleAll();
    this.updateStatus();
    for (const notebook of vscode.workspace.notebookDocuments)
      this.checkNotebook(notebook);
  }

  private checkNotebook(notebook: vscode.NotebookDocument): void {
    const key = notebook.uri.toString();
    if (
      this.warnedNotebooks.has(key) ||
      !notebook
        .getCells()
        .some(
          (cell) =>
            cell.document.languageId === 'lemma' &&
            cell.outputs.some((output) =>
              legacyPlotOutput(output.items.map((item) => item.mime)),
            ),
        )
    )
      return;
    this.warnedNotebooks.add(key);
    void vscode.window
      .showWarningMessage(
        `These plot outputs came from an older Lemma kernel. Select ${hostInfo.displayName}, then rerun the cells. Installing an update does not replace a running kernel.`,
        'Select current kernel',
      )
      .then(async (selection) => {
        if (
          selection &&
          vscode.window.activeNotebookEditor?.notebook === notebook
        )
          await vscode.commands.executeCommand('notebook.selectKernel');
      })
      .then(undefined, () =>
        this.output.appendLine(
          'Open the notebook kernel picker and select the current Lemma Math host.',
        ),
      );
  }

  private updateStatus(): void {
    if (vscode.window.activeTextEditor?.document.languageId === 'lemma')
      this.status.show();
    else this.status.hide();
  }
  private snapshot(document: vscode.TextDocument): Snapshot {
    let sources = [document];
    for (const notebook of vscode.workspace.notebookDocuments) {
      const index = notebook
        .getCells()
        .findIndex(
          (cell) => cell.document.uri.toString() === document.uri.toString(),
        );
      if (index >= 0) {
        sources = notebook
          .getCells()
          .slice(0, index + 1)
          .filter(
            (cell) =>
              cell.kind === vscode.NotebookCellKind.Code &&
              cell.document.languageId === 'lemma',
          )
          .map((cell) => cell.document);
        break;
      }
    }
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

  private python(resource?: vscode.Uri): string {
    const configured = vscode.workspace
      .getConfiguration('lemma', resource)
      .get<string>('pythonPath', '')
      .trim();
    if (configured) return configured;
    const preferred = resource
      ? vscode.workspace.getWorkspaceFolder(resource)
      : undefined;
    const folders = [
      ...(preferred ? [preferred] : []),
      ...(vscode.workspace.workspaceFolders ?? []).filter(
        (item) => item !== preferred,
      ),
    ];
    for (const folder of folders)
      for (const environment of ['kernel/.venv', '.venv']) {
        const candidate = join(
          folder.uri.fsPath,
          environment,
          process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
        );
        if (existsSync(candidate)) return candidate;
      }
    return process.platform === 'win32' ? 'python' : 'python3';
  }

  private async analyze(
    document: vscode.TextDocument,
    snapshot: Snapshot,
  ): Promise<Analysis> {
    if (!vscode.workspace.isTrusted) return { symbols: [], diagnostics: [] };
    let result = this.cache.get(snapshot.key);
    if (!result) {
      const python = this.python(document.uri);
      const timeout = vscode.workspace
        .getConfiguration('lemma', document.uri)
        .get<number>('analysisTimeout', 5000);
      const clientKey = JSON.stringify([python, timeout]);
      let client = this.clients.get(clientKey);
      if (!client) {
        if (this.clients.size >= 4) {
          const oldest = this.clients.keys().next().value;
          if (oldest) {
            this.clients.get(oldest)?.dispose();
            this.clients.delete(oldest);
          }
        }
        client = new AnalysisClient(
          python,
          join(this.root, 'python/lemma_tooling/launch.py'),
          timeout,
        );
        this.clients.set(clientKey, client);
      }
      result = client.analyze(snapshot.documents).catch((error: unknown) => {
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

  private restart(): void {
    for (const client of this.clients.values()) client.dispose();
    this.clients.clear();
    this.cache.clear();
    this.reported.clear();
    this.scheduleAll();
  }

  private async configurePython(): Promise<void> {
    if (!vscode.workspace.isTrusted) {
      void vscode.window.showWarningMessage(
        'Trust this workspace before configuring a Python host.',
      );
      return;
    }
    const selection = await vscode.window.showOpenDialog({
      title:
        'Select the Python interpreter containing SymPy and optional notebook dependencies',
      canSelectMany: false,
      canSelectFiles: true,
      canSelectFolders: false,
    });
    if (selection?.[0])
      await vscode.workspace
        .getConfiguration('lemma')
        .update(
          'pythonPath',
          selection[0].fsPath,
          vscode.workspace.workspaceFolders?.length
            ? vscode.ConfigurationTarget.Workspace
            : vscode.ConfigurationTarget.Global,
        );
  }

  private async installKernel(): Promise<void> {
    if (!vscode.workspace.isTrusted) {
      void vscode.window.showWarningMessage(
        'Trust this workspace before installing its notebook kernel.',
      );
      return;
    }
    try {
      const { stdout, stderr } = await promisify(execFile)(
        this.python(vscode.window.activeTextEditor?.document.uri),
        ['-I', join(this.root, 'python/lemma_jupyter/install.py'), '--user'],
        { timeout: 15000, maxBuffer: 1024 * 1024, windowsHide: true },
      );
      this.output.appendLine(stdout + stderr);
      const selection = await vscode.window.showInformationMessage(
        `${hostInfo.displayName} registered. Select this version in the notebook kernel picker; existing kernels keep their loaded code until switched or restarted.`,
        'Select kernel',
      );
      if (selection && vscode.window.activeNotebookEditor)
        await vscode.commands.executeCommand('notebook.selectKernel');
    } catch (error) {
      this.output.appendLine(
        error instanceof Error
          ? error.message
          : 'Notebook kernel setup failed.',
      );
      void vscode.window.showErrorMessage(
        'Notebook setup failed. Select a Python environment with ipykernel, SymPy and optional Matplotlib; see the Lemma Math Output channel and setup guide.',
      );
    }
  }

  private async openNotebook(source: string): Promise<void> {
    try {
      const data = new vscode.NotebookData(
        notebookCells(source).map(
          (code) =>
            new vscode.NotebookCellData(
              vscode.NotebookCellKind.Code,
              code,
              'lemma',
            ),
        ),
      );
      data.metadata = {
        nbformat: 4,
        nbformat_minor: 5,
        metadata: {
          kernelspec: {
            name: 'lemma',
            display_name: hostInfo.displayName,
            language: 'lemma',
          },
          language_info: {
            name: 'lemma',
            version: '0.6.0',
            file_extension: '.lemma',
            mimetype: 'text/x-lemma',
          },
        },
      };
      const document = await vscode.workspace.openNotebookDocument(
        'jupyter-notebook',
        data,
      );
      await vscode.window.showNotebookDocument(document);
    } catch {
      void vscode.window.showErrorMessage(
        'The Jupyter notebook frontend could not open the document. Check that the Microsoft Jupyter extension is enabled.',
      );
    }
  }

  dispose(): void {
    for (const timer of this.timers.values()) clearTimeout(timer);
    for (const client of this.clients.values()) client.dispose();
    for (const subscription of this.subscriptions) subscription.dispose();
  }
}

export function activate(context: vscode.ExtensionContext): void {
  context.subscriptions.push(new LanguageHost(context.extensionPath));
}
