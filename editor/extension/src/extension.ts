// OMNITRON · PACT — VS Code extension.
//
// Four commands. All shell out to the local `omnitron` CLI via execFile
// (argv form, no shell) or hit the server at 127.0.0.1:7777 over HTTP.
// The extension is deliberately thin: all the interesting behavior lives
// in the Python harness.

import * as vscode from "vscode";
import * as childProcess from "node:child_process";
import { promisify } from "node:util";

const OMNI_URL = "http://127.0.0.1:7777";

// execFile uses argv form (no shell interpolation).
const pexec = promisify(childProcess.execFile);

async function runOmnitron(args: string[], cwd: string): Promise<string> {
  const { stdout } = await pexec("python3", ["-m", "omnitron.cli", ...args], {
    cwd,
    env: { ...process.env, PYTHONPATH: cwd },
  });
  return stdout;
}

async function post(path: string, body: unknown): Promise<any> {
  const r = await fetch(OMNI_URL + path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  return r.json();
}

export function activate(ctx: vscode.ExtensionContext) {
  const omnitronRoot =
    vscode.workspace.getConfiguration("omnitron").get<string>("root") ||
    process.env.OMNITRON_ROOT ||
    "/Users/amh/ONW/OMNITRON";

  ctx.subscriptions.push(
    vscode.commands.registerCommand("omnitron.encode", async () => {
      const doc = vscode.window.activeTextEditor?.document;
      if (!doc) return;
      try {
        await runOmnitron(["encode", doc.fileName], omnitronRoot);
        vscode.window.showInformationMessage(
          `Encoded to ${doc.fileName}.evol`
        );
      } catch (e: any) {
        vscode.window.showErrorMessage(`encode failed: ${e.message}`);
      }
    }),

    vscode.commands.registerCommand("omnitron.decode", async () => {
      const doc = vscode.window.activeTextEditor?.document;
      if (!doc) return;
      try {
        const out = await runOmnitron(["decode", doc.fileName], omnitronRoot);
        const target = await vscode.workspace.openTextDocument({
          content: out,
          language: "plaintext",
        });
        vscode.window.showTextDocument(target);
      } catch (e: any) {
        vscode.window.showErrorMessage(`decode failed: ${e.message}`);
      }
    }),

    vscode.commands.registerCommand("omnitron.ask", async () => {
      const ed = vscode.window.activeTextEditor;
      if (!ed) return;
      const text = ed.document.getText(ed.selection) || "";
      if (!text.trim()) {
        vscode.window.showWarningMessage("Select some text first.");
        return;
      }
      try {
        await post("/prompt", { prompt: text });
        vscode.window.showInformationMessage(
          "LOVE + EVOL running. Open the helix viz to watch."
        );
      } catch {
        vscode.window.showErrorMessage(
          `Is the OMNITRON server running? (omnitron serve)`
        );
      }
    }),

    vscode.commands.registerCommand("omnitron.openViz", async () => {
      const file = vscode.Uri.file(`${omnitronRoot}/visual/index.html`);
      vscode.env.openExternal(file);
    })
  );

  const status = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Right,
    100
  );
  status.text = "$(dna) OMNITRON";
  status.tooltip = "OMNITRON harness — click to open the helix visualizer";
  status.command = "omnitron.openViz";
  status.show();
  ctx.subscriptions.push(status);

  type ThermalSnapshot = { joules: number; tokens: number; wall_seconds: number };
  const poll = setInterval(async () => {
    try {
      const r = await fetch(OMNI_URL + "/thermal");
      const j = (await r.json()) as ThermalSnapshot;
      const pJ = (j.joules * 1e12).toFixed(2);
      status.text = `$(dna) OMNITRON · ${j.tokens}T · ${pJ}pJ`;
    } catch {
      status.text = "$(dna) OMNITRON · offline";
    }
  }, 1000);
  ctx.subscriptions.push({ dispose: () => clearInterval(poll) });
}

export function deactivate() {}
