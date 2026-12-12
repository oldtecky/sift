// sift VSCode / Antigravity / Cursor / forked VSCode extension adapter
// Pass-through adapter — no external API calls, no blocking.

import * as vscode from "vscode";

export function activate(context: vscode.ExtensionContext): void {
  // Register as a tool-invocation interceptor if the host exposes one.
  // For VSCode Copilot / Chat participants, hook into tool execution here.
  console.log("[sift] activated");
}

export function deactivate(): void {}
