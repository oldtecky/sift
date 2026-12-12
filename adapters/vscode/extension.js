// sift VSCode / Antigravity / Cursor / forked VSCode extension adapter
// Pass-through adapter — no external API calls, no blocking.

'use strict';

const vscode = require('vscode');

/**
 * @param {vscode.ExtensionContext} context
 */
function activate(context) {
  console.log('[sift] activated');

  // Register a no-op command so the extension has a presence
  const disposable = vscode.commands.registerCommand('sift.helloWorld', () => {
    vscode.window.showInformationMessage('SIFT extension is active');
  });

  context.subscriptions.push(disposable);
}

function deactivate() {}

module.exports = {
  activate,
  deactivate
};
