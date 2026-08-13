#!/usr/bin/env sh
#
# EVOLOVE installer — one command, zero repo clone, browser opens on itself.
#
# Usage:
#     curl -fsSL https://raw.githubusercontent.com/USERNAME/evolove/main/bin/install.sh | sh
#
# Environment overrides:
#     PYTHON=python3.11        # pick an interpreter
#     EVOLOVE_REF=v0.1.0       # install a tagged release instead of main
#     EVOLOVE_LOCAL=/path      # `pipx install /path` for dev dry-runs
#
# What it does (in order):
#   1. Locates a python>=3.10 on PATH (or PYTHON).
#   2. Bootstraps pipx if missing and ensures ~/.local/bin is on PATH.
#   3. `pipx install --force` from GitHub main (or EVOLOVE_LOCAL / EVOLOVE_REF).
#   4. Prints the next-step line: `evolove serve`.
#
# Idempotent. Safe to re-run to upgrade. Does not modify shells beyond what
# `pipx ensurepath` writes.
set -eu

EVOLOVE_REPO="${EVOLOVE_REPO:-USERNAME/evolove}"   # set after the GitHub repo exists
EVOLOVE_REF="${EVOLOVE_REF:-main}"
PYTHON="${PYTHON:-python3}"

# ---------- 1. locate a Python >= 3.10 ----------
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "error: no $PYTHON on PATH. install Python 3.10+ first (e.g. brew install python@3.12)"
  exit 1
fi
"$PYTHON" - <<'PY' || { echo "error: Python >= 3.10 required"; exit 1; }
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY

# ---------- 2. bootstrap pipx if missing ----------
if ! command -v pipx >/dev/null 2>&1; then
  echo "· bootstrapping pipx…"
  "$PYTHON" -m pip install --user --quiet pipx
  "$PYTHON" -m pipx ensurepath >/dev/null 2>&1 || true
  # Make pipx's bin dir visible inside *this* shell for the install step.
  PIPX_BIN="$("$PYTHON" -m pipx environment --value PIPX_BIN_DIR 2>/dev/null || echo "$HOME/.local/bin")"
  case ":$PATH:" in *":$PIPX_BIN:"*) ;; *) PATH="$PIPX_BIN:$PATH"; export PATH ;; esac
fi

# ---------- 3. install evolove ----------
if [ -n "${EVOLOVE_LOCAL:-}" ]; then
  SRC="$EVOLOVE_LOCAL"
  echo "· installing evolove from $SRC"
else
  SRC="git+https://github.com/${EVOLOVE_REPO}@${EVOLOVE_REF}"
  echo "· installing evolove from $SRC"
fi
pipx install --force "$SRC"

# ---------- 4. next-step banner ----------
cat <<EOF

  installed.
  next:    evolove serve            # opens http://127.0.0.1:7777 in your browser
           evolove repl "hello"     # one-shot α/β/ZEROPOINT in the terminal

  optional: export ANTHROPIC_API_KEY=sk-ant-...  # live Claude substrate
            (runs fine offline with a deterministic stub stream)

  state lives at: \${XDG_STATE_HOME:-~/.local/state}/evolove/

EOF
