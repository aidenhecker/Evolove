// EVOLOVE · PACT — VS Code extension.
//
// Four commands. All shell out to the local `evolove` CLI via execFile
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
  const { stdout } = await pexec("python3", ["-m", "evolove.cli", ...args], {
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
  const evoloveRoot =
    vscode.workspace.getConfiguration("evolove").get<string>("root") ||
    process.env.EVOLOVE_ROOT ||
    "/Users/amh/ONW/OMNITRON";

  ctx.subscriptions.push(
    vscode.commands.registerCommand("evolove.encode", async () => {
      const doc = vscode.window.activeTextEditor?.document;
      if (!doc) return;
      try {
        await runOmnitron(["encode", doc.fileName], evoloveRoot);
        vscode.window.showInformationMessage(
          `Encoded to ${doc.fileName}.evol`
        );
      } catch (e: any) {
        vscode.window.showErrorMessage(`encode failed: ${e.message}`);
      }
    }),

    vscode.commands.registerCommand("evolove.decode", async () => {
      const doc = vscode.window.activeTextEditor?.document;
      if (!doc) return;
      try {
        const out = await runOmnitron(["decode", doc.fileName], evoloveRoot);
        const target = await vscode.workspace.openTextDocument({
          content: out,
          language: "plaintext",
        });
        vscode.window.showTextDocument(target);
      } catch (e: any) {
        vscode.window.showErrorMessage(`decode failed: ${e.message}`);
      }
    }),

    vscode.commands.registerCommand("evolove.ask", async () => {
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
          `Is the EVOLOVE server running? (evolove serve)`
        );
      }
    }),

    vscode.commands.registerCommand("evolove.openViz", async () => {
      const file = vscode.Uri.file(`${evoloveRoot}/visual/index.html`);
      vscode.env.openExternal(file);
    })
  );

  const status = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Right,
    100
  );
  status.text = "$(dna) EVOLOVE";
  status.tooltip = "EVOLOVE harness — click to open the helix visualizer";
  status.command = "evolove.openViz";
  status.show();
  ctx.subscriptions.push(status);

  type ThermalSnapshot = { joules: number; tokens: number; wall_seconds: number };
  const poll = setInterval(async () => {
    try {
      const r = await fetch(OMNI_URL + "/thermal");
      const j = (await r.json()) as ThermalSnapshot;
      const pJ = (j.joules * 1e12).toFixed(2);
      status.text = `$(dna) EVOLOVE · ${j.tokens}T · ${pJ}pJ`;
    } catch {
      status.text = "$(dna) EVOLOVE · offline";
    }
  }, 1000);
  ctx.subscriptions.push({ dispose: () => clearInterval(poll) });
}

export function deactivate() {}
