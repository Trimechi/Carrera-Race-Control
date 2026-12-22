#!/usr/bin/env bash
# Holt den neuesten Stand von GitHub, baut die Oberfläche neu und startet die App.
#   ./update.sh             aktualisieren und starten
#   ./update.sh --no-start  nur aktualisieren
# .env und backend/data (Rennen, Einstellungen, Stimmen) werden nicht angefasst.
set -euo pipefail

main() {
  cd "$(dirname "$(readlink -f "$0")")"

  step() { printf '\n==> %s\n' "$1"; }
  fail() { printf '\nAbbruch: %s\n' "$1" >&2; exit 1; }

  # Port belegt: Die App läuft noch (oder ein anderes Programm nutzt den Port).
  if (exec 3<>/dev/tcp/127.0.0.1/8000) 2>/dev/null; then
    fail "Auf Port 8000 läuft noch etwas. Beende die App zuerst mit Strg+C."
  fi

  # Vite braucht Node 22; nvm ist eine Shell-Funktion und muss erst geladen werden.
  local nvm="${NVM_DIR:-$HOME/.nvm}/nvm.sh"
  if [ -s "$nvm" ]; then
    set +eu
    . "$nvm" --no-use
    nvm use 22 >/dev/null
    set -eu
  fi
  local node_major
  node_major="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
  [ "$node_major" -ge 22 ] || fail "Node 22 fehlt (gefunden: $node_major). Installieren mit: nvm install 22"
  command -v uv >/dev/null || fail "uv wurde nicht gefunden."

  step "Neuesten Stand von GitHub holen"
  local before after
  before="$(git rev-parse HEAD)"
  git pull --ff-only || fail "git pull hat nicht geklappt, es wurde nichts geändert (Meldung siehe oben)."
  after="$(git rev-parse HEAD)"
  if [ "$before" = "$after" ]; then
    echo "Keine neuen Änderungen."
  else
    git --no-pager log --oneline "$before..$after"
  fi

  step "Oberfläche bauen"
  (cd frontend && npx -y pnpm@9 install --frozen-lockfile && npx -y pnpm@9 build)

  step "Python-Pakete abgleichen"
  cd backend
  uv sync --extra piper

  if [ "${1:-}" = "--no-start" ]; then
    step "Fertig. Starten mit: cd backend && uv run python -m app"
    return
  fi
  step "App startet: http://127.0.0.1:8000 (Browser mit Strg+F5 neu laden, beenden mit Strg+C)"
  exec uv run python -m app
}

# Als Funktion mit exit: git pull darf dieses Skript ersetzen, während es läuft.
main "$@"
exit
