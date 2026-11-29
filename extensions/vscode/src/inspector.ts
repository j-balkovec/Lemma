import * as vscode from 'vscode';
import type { ExecutionLine } from './model';

export interface InspectorState {
  document: string;
  status: 'idle' | 'running' | 'ready' | 'stale' | 'error';
  message: string;
  lines: ExecutionLine[];
}

export class InspectorViewProvider
  implements vscode.WebviewViewProvider, vscode.Disposable
{
  static readonly viewId = 'lemma.inspector';

  private readonly extensionUri: vscode.Uri;
  private readonly onRun: () => void;
  private readonly onRevealLine: (line: number) => void;
  private view: vscode.WebviewView | undefined;
  private state: InspectorState = {
    document: '',
    status: 'idle',
    message: 'Open a Lemma file and run it to inspect its values.',
    lines: [],
  };
  private viewSubscriptions: vscode.Disposable[] = [];

  constructor(
    extensionUri: vscode.Uri,
    onRun: () => void,
    onRevealLine: (line: number) => void,
  ) {
    this.extensionUri = extensionUri;
    this.onRun = onRun;
    this.onRevealLine = onRevealLine;
  }

  get isVisible(): boolean {
    return this.view?.visible ?? false;
  }

  resolveWebviewView(view: vscode.WebviewView): void {
    this.disposeViewSubscriptions();
    this.view = view;
    view.webview.options = {
      enableScripts: true,
      localResourceRoots: [
        vscode.Uri.joinPath(this.extensionUri, 'dist', 'webview'),
      ],
    };
    view.webview.html = this.html(view.webview);
    this.viewSubscriptions = [
      view.onDidDispose(() => {
        this.disposeViewSubscriptions();
        this.view = undefined;
      }),
      view.onDidChangeVisibility(() => this.sendState()),
      view.webview.onDidReceiveMessage((message: unknown) => {
        if (
          typeof message !== 'object' ||
          message === null ||
          !('type' in message)
        )
          return;
        if (message.type === 'ready') this.sendState();
        else if (message.type === 'run') this.onRun();
        else if (
          message.type === 'revealLine' &&
          'line' in message &&
          Number.isSafeInteger(message.line) &&
          typeof message.line === 'number' &&
          message.line > 0
        )
          this.onRevealLine(message.line);
      }),
    ];
    this.sendState();
  }

  update(state: InspectorState): void {
    this.state = state;
    this.sendState();
  }

  dispose(): void {
    this.disposeViewSubscriptions();
    this.view = undefined;
  }

  private sendState(): void {
    if (this.view?.visible)
      void this.view.webview.postMessage({ type: 'state', state: this.state });
  }

  private html(webview: vscode.Webview): string {
    const root = vscode.Uri.joinPath(this.extensionUri, 'dist', 'webview');
    const stylesheet = webview.asWebviewUri(
      vscode.Uri.joinPath(root, 'inspector.css'),
    );
    const katexStylesheet = webview.asWebviewUri(
      vscode.Uri.joinPath(root, 'katex.min.css'),
    );
    const katexScript = webview.asWebviewUri(
      vscode.Uri.joinPath(root, 'katex.min.js'),
    );
    const script = webview.asWebviewUri(
      vscode.Uri.joinPath(root, 'inspector.js'),
    );
    return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src ${webview.cspSource}; style-src ${webview.cspSource} 'unsafe-inline'; font-src ${webview.cspSource};">
  <link rel="stylesheet" href="${stylesheet}">
  <link rel="stylesheet" href="${katexStylesheet}">
  <title>Lemma Inspector</title>
</head>
<body>
  <main id="app"></main>
  <script defer src="${katexScript}"></script>
  <script type="module" src="${script}"></script>
</body>
</html>`;
  }

  private disposeViewSubscriptions(): void {
    for (const subscription of this.viewSubscriptions) subscription.dispose();
    this.viewSubscriptions = [];
  }
}
