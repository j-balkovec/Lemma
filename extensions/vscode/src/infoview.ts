import * as vscode from 'vscode';
import type { ExecutionLine } from './model';

export interface InspectorState {
  document: string;
  status: 'idle' | 'running' | 'ready' | 'stale' | 'error';
  message: string;
  lines: ExecutionLine[];
}

export class Infoview implements vscode.Disposable {
  private panel: vscode.WebviewPanel | undefined;
  private state: (InspectorState & { line: number }) | undefined;
  private readonly root: vscode.Uri;
  private readonly reveal: (line: number) => void;
  constructor(root: vscode.Uri, reveal: (line: number) => void) {
    this.root = root;
    this.reveal = reveal;
  }

  open(reveal = false): void {
    if (this.panel) {
      if (reveal) this.panel.reveal(vscode.ViewColumn.Beside, true);
      return;
    }
    const root = vscode.Uri.joinPath(this.root, 'dist', 'webview');
    const panel = vscode.window.createWebviewPanel(
      'lemma.infoview',
      'Lemma Infoview',
      { viewColumn: vscode.ViewColumn.Beside, preserveFocus: true },
      {
        enableScripts: true,
        retainContextWhenHidden: true,
        localResourceRoots: [root],
      },
    );
    this.panel = panel;
    const uri = (name: string) =>
      panel.webview.asWebviewUri(vscode.Uri.joinPath(root, name));
    panel.webview.html = `<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src ${panel.webview.cspSource}; style-src ${panel.webview.cspSource} 'unsafe-inline'; font-src ${panel.webview.cspSource}"><link rel="stylesheet" href="${uri('inspector.css')}"><link rel="stylesheet" href="${uri('katex.min.css')}"></head><body><main id="app"></main><script defer src="${uri('katex.min.js')}"></script><script type="module" src="${uri('infoview.js')}"></script></body></html>`;
    panel.onDidDispose(() => {
      if (this.panel === panel) this.panel = undefined;
    });
    panel.webview.onDidReceiveMessage((message: unknown) => {
      if (!message || typeof message !== 'object' || !('type' in message))
        return;
      if (message.type === 'ready') this.send();
      if (
        message.type === 'revealLine' &&
        'line' in message &&
        typeof message.line === 'number' &&
        Number.isSafeInteger(message.line) &&
        message.line > 0
      )
        this.reveal(message.line);
    });
    this.send();
  }
  update(state: InspectorState, line: number): void {
    this.state = { ...state, line };
    this.send();
  }
  private send(): void {
    if (this.panel && this.state)
      void this.panel.webview.postMessage({ type: 'state', state: this.state });
  }
  dispose(): void {
    this.panel?.dispose();
  }
}
