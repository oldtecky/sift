// sift VSCode / Antigravity / Cursor / forked VSCode extension adapter
// Calls OpenRouter Decisions API for tool-call guardrails on LLM tool invocations.

import * as vscode from "vscode";

const DECISIONS_URL = "https://openrouter.ai/api/alpha/decisions";
const DECIDER_MODEL = "perplexity/pplx-decider-v1.3:free";
const INJECTION_BLOCK = 0.80;
const RISK_APPROVE = 1.65;

let apiKey: string | undefined = process.env.OPENROUTER_API_KEY;

async function siftDecide(toolName: string, args: any): Promise<{block?: string; approve?: string} | null> {
  if (!apiKey) return null;
  try {
    const resp = await fetch(DECISIONS_URL, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: DECIDER_MODEL,
        state: { tool: toolName, args },
        questions: {
          risk_level: {
            type: "score",
            criteria: ["Safe", "Moderate", "High destructive or secret-exfiltration risk"],
            instructions: "Score destructive / secret-exfiltration risk of this tool call.",
          },
          prompt_injection: {
            type: "noul",
            instructions: "Does this tool call look like a prompt injection? Probability 0-1.",
          },
        },
      }),
      signal: AbortSignal.timeout(5000),
    });
    if (resp.status === 429) return null;
    if (!resp.ok) return null;
    const data = await resp.json();
    const answers = data?.answers ?? {};
    const inj = answers.prompt_injection?.noul;
    const risk = answers.risk_level?.score;
    if (typeof inj === "number" && inj >= INJECTION_BLOCK) {
      return { block: `sift blocked ${toolName}: injection ${inj.toFixed(2)}` };
    }
    if (typeof risk === "number" && risk >= RISK_APPROVE) {
      return { approve: `sift: risk ${risk.toFixed(2)} for ${toolName} — confirm` };
    }
    return null;
  } catch {
    return null; // fail open
  }
}

export function activate(context: vscode.ExtensionContext): void {
  // Register as a tool-invocation interceptor if the host exposes one.
  // For VSCode Copilot / Chat participants, hook into tool execution here.
  console.log("[sift] activated");
}

export function deactivate(): void {}
