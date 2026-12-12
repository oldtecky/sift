// sift VSCode / Antigravity / Cursor / forked VSCode extension adapter
// Pass-through adapter — no external API calls, no blocking.

'use strict';

const vscode = require('vscode');

/** Command identifier registered by the sift extension. */
const HELLO_COMMAND_ID = 'sift.helloWorld';

/**
 * Activate the sift VSCode extension.
 *
 * @param {vscode.ExtensionContext} context - Extension lifecycle context.
 * @returns {void}
 */
function activate(context) {
  console.log('[sift] activated');

  // Register a lightweight status command so the extension has a visible presence.
  const disposable = vscode.commands.registerCommand(HELLO_COMMAND_ID, () => {
    vscode.window.showInformationMessage('SIFT extension is active');
  });

  context.subscriptions.push(disposable);
}

/**
 * Deactivate the sift VSCode extension.
 *
 * @returns {void}
 */
function deactivate() {}

module.exports = {
  activate,
  deactivate,
};
