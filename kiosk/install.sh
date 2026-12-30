#!/usr/bin/env bash
# Macht aus einem Rechner mit Linux Mint Xfce den Bahn-Rechner:
#   - Race Control läuft als Dienst und ist im Heimnetz erreichbar (Port 8000)
#   - beim Einschalten startet Race Control im Vollbild (Benutzer "bahn", ohne Passwort)
#   - auf den normalen Desktop geht es mit Strg+Alt+J und deinem Passwort
#
#   sudo ./kiosk/install.sh           einrichten; erneut ausführen ist erlaubt
#   sudo ./kiosk/install.sh --remove  Kiosk abschalten (Race Control und Daten bleiben)
#
# Anleitung: docs/IMAC-INSTALLATION.md
set -euo pipefail

APP_DIR=/opt/race-control
APP_USER=race-control
APP_HOME=/var/lib/race-control
KIOSK_USER=bahn
PORT=8000
NODE_DIR=/opt/race-control-node
LIGHTDM_CONF=/etc/lightdm/lightdm.conf.d/90-race-control.conf
FORCE_KIOSK=/etc/X11/Xsession.d/95race-control
POLICIES=/etc/firefox/policies/policies.json
VOICE=de_DE-thorsten-medium

step() { printf '\n==> %s\n' "$1"; }
warn() { printf 'Hinweis: %s\n' "$1" >&2; }
fail() { printf '\nAbbruch: %s\n' "$1" >&2; exit 1; }
as_app() { runuser -u "$APP_USER" -- env HOME="$APP_HOME" PATH="$NODE_DIR/bin:/usr/local/bin:/usr/bin:/bin" "$@"; }

TMP="$(mktemp -d)"
STOPPED=0
cleanup() {
  rm -rf "$TMP"
  # Mittendrin abgebrochen: den vorhandenen Dienst wieder starten.
  if [ "$STOPPED" -eq 1 ]; then systemctl start race-control || true; fi
}
trap cleanup EXIT

check_system() {
  [ "$(id -u)" -eq 0 ] || fail "Bitte mit sudo starten: sudo ./kiosk/install.sh"
  ADMIN="${SUDO_USER:-}"
  if [ -z "$ADMIN" ] || [ "$ADMIN" = root ]; then
    fail "Bitte als normaler Benutzer mit sudo starten, nicht direkt als root."
  fi
  [ "$ADMIN" != "$KIOSK_USER" ] || fail "Der Benutzer $KIOSK_USER ist für die Kinder. Starte das Skript mit deinem eigenen Konto."
  [ "$(passwd -S "$ADMIN" | awk '{print $2}')" = P ] || fail "Dein Konto $ADMIN hat kein Passwort. Setze zuerst eines mit: passwd"
  command -v apt-get >/dev/null || fail "Dieses Skript braucht Linux Mint, Ubuntu oder Debian."
  [ "$(uname -m)" = x86_64 ] || fail "Dieses Skript ist für Intel-Rechner (x86_64)."
  [ -d /etc/lightdm ] || fail "Der Anmeldebildschirm LightDM fehlt. Nimm Linux Mint Xfce."
}

remove_kiosk() {
  step "Kiosk abschalten"
  rm -f "$LIGHTDM_CONF" "$FORCE_KIOSK" /usr/share/xsessions/race-control.desktop
  if [ -f "$POLICIES" ] && grep -q '"http://127.0.0.1/\*"' "$POLICIES"; then
    rm -f "$POLICIES"
    if [ -f "$POLICIES.vor-race-control" ]; then mv "$POLICIES.vor-race-control" "$POLICIES"; fi
  fi
  if id "$KIOSK_USER" >/dev/null 2>&1; then gpasswd -d "$KIOSK_USER" nopasswdlogin >/dev/null 2>&1 || true; fi
  echo "Fertig. Nach dem Neustart kommt der normale Anmeldebildschirm."
  echo "Race Control läuft weiter als Dienst: http://127.0.0.1:$PORT"
}

find_source() {
  local here
  here="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
  REPO_URL="$(runuser -u "$ADMIN" -- git -C "$here" remote get-url origin 2>/dev/null)" ||
    fail "Starte das Skript aus dem mit git geklonten Ordner, siehe Anleitung."
  BRANCH="$(runuser -u "$ADMIN" -- git -C "$here" symbolic-ref --short HEAD 2>/dev/null)" ||
    fail "Der Ordner steht auf keinem Zweig. Führe zuerst aus: git switch main"
}

# Alle Fragen am Anfang, danach läuft es allein durch.
ask() {
  local again
  PIN=""
  EL_KEY=""
  OR_KEY=""
  if [ -f "$APP_DIR/.env" ] && grep -q '^RACE_PIN=.' "$APP_DIR/.env"; then
    echo "Die vorhandene Rennleiter-PIN und die Schlüssel bleiben. Mit Enter überspringen."
  fi
  while true; do
    read -rsp "Rennleiter-PIN (4 bis 12 Ziffern): " PIN; echo
    if [ -z "$PIN" ] && [ -f "$APP_DIR/.env" ] && grep -q '^RACE_PIN=.' "$APP_DIR/.env"; then break; fi
    if ! [[ "$PIN" =~ ^[0-9]{4,12}$ ]]; then echo "Bitte nur Ziffern, 4 bis 12 Stück."; continue; fi
    read -rsp "PIN noch einmal: " again; echo
    if [ "$PIN" = "$again" ]; then break; fi
    echo "Die beiden Eingaben sind verschieden."
  done
  read -rsp "ElevenLabs-Schlüssel (leer lassen für die kostenlose Piper-Stimme): " EL_KEY; echo
  read -rsp "OpenRouter-Schlüssel für KI-Kommentare (leer lassen, wenn du keinen hast): " OR_KEY; echo
}

install_packages() {
  step "Pakete installieren"
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y git curl ca-certificates xz-utils openbox x11-xserver-utils pulseaudio-utils firefox avahi-daemon
  # Für dich zum Surfen: Firefox zeigt auf diesem Rechner nur noch Race Control.
  if ! command -v chromium >/dev/null && ! command -v chromium-browser >/dev/null; then
    DEBIAN_FRONTEND=noninteractive apt-get install -y chromium ||
      warn "Chromium ließ sich nicht installieren. Zum Surfen brauchst du einen zweiten Browser."
  fi
}

# Node und uv von den Herstellern, jeweils mit geprüfter Prüfsumme.
install_tools() {
  step "Node 22 und uv installieren"
  local base=https://nodejs.org/dist/latest-v22.x file
  curl -fsSL "$base/SHASUMS256.txt" -o "$TMP/SHASUMS256.txt"
  file="$(awk '$2 ~ /^node-v22[0-9.]*-linux-x64\.tar\.xz$/ {print $2}' "$TMP/SHASUMS256.txt")"
  [ -n "$file" ] || fail "Node 22 wurde auf nodejs.org nicht gefunden."
  curl -fL "$base/$file" -o "$TMP/$file"
  (cd "$TMP" && awk -v f="$file" '$2 == f' SHASUMS256.txt | sha256sum -c --quiet -) || fail "Die Prüfsumme von Node stimmt nicht."
  rm -rf "$NODE_DIR"
  mkdir -p "$NODE_DIR"
  tar -xJf "$TMP/$file" -C "$NODE_DIR" --strip-components=1 --no-same-owner

  file=uv-x86_64-unknown-linux-gnu.tar.gz
  base=https://github.com/astral-sh/uv/releases/latest/download
  curl -fsSL "$base/$file.sha256" -o "$TMP/$file.sha256"
  curl -fL "$base/$file" -o "$TMP/$file"
  (cd "$TMP" && printf '%s  %s\n' "$(awk '{print $1; exit}' "$file.sha256")" "$file" | sha256sum -c --quiet -) ||
    fail "Die Prüfsumme von uv stimmt nicht."
  tar -xzf "$TMP/$file" -C "$TMP" --no-same-owner
  install -m 755 "$TMP/uv-x86_64-unknown-linux-gnu/uv" /usr/local/bin/uv
}

create_users() {
  step "Benutzer anlegen"
  if ! id "$APP_USER" >/dev/null 2>&1; then
    useradd --system --user-group --create-home --home-dir "$APP_HOME" --shell /usr/sbin/nologin "$APP_USER"
  fi
  chmod 750 "$APP_HOME"
  # dialout: USB-Adapter zur Control Unit; bluetooth: AppConnect
  local g
  for g in dialout bluetooth; do
    if getent group "$g" >/dev/null; then usermod -aG "$g" "$APP_USER"; fi
  done
  if ! id "$KIOSK_USER" >/dev/null 2>&1; then
    useradd --create-home --user-group --comment "Carrerabahn" --shell /bin/bash "$KIOSK_USER"
  fi
  if id -nG "$KIOSK_USER" | tr ' ' '\n' | grep -qxE 'sudo|adm|root'; then
    fail "Der Benutzer $KIOSK_USER hat Admin-Rechte. Entferne sie zuerst."
  fi
  passwd -l "$KIOSK_USER" >/dev/null # kein Passwort: keine Anmeldung per SSH oder Textkonsole
  getent group nopasswdlogin >/dev/null || groupadd --system nopasswdlogin
  usermod -aG nopasswdlogin "$KIOSK_USER" # am Anmeldebildschirm ohne Passwort
}

set_env() { # NAME WERT: Zeile in .env ersetzen oder anhängen
  local file="$APP_DIR/.env" new="$TMP/env"
  { grep -v "^$1=" "$file" || true; printf '%s=%s\n' "$1" "$2"; } >"$new"
  cat "$new" >"$file"
  rm -f "$new"
}

install_app() {
  step "Race Control holen (Zweig $BRANCH) und bauen, das dauert einige Minuten"
  if systemctl is-active --quiet race-control; then systemctl stop race-control; STOPPED=1; fi
  if [ -d "$APP_DIR/.git" ]; then
    as_app git -C "$APP_DIR" fetch origin "+refs/heads/$BRANCH:refs/remotes/origin/$BRANCH"
    as_app git -C "$APP_DIR" checkout -B "$BRANCH" "origin/$BRANCH"
    as_app git -C "$APP_DIR" config "branch.$BRANCH.remote" origin
    as_app git -C "$APP_DIR" config "branch.$BRANCH.merge" "refs/heads/$BRANCH"
  else
    install -d -o "$APP_USER" -g "$APP_USER" -m 750 "$APP_DIR"
    as_app git clone --branch "$BRANCH" "$REPO_URL" "$APP_DIR"
  fi
  (cd "$APP_DIR" && as_app ./update.sh --no-start)
  # shellcheck disable=SC2016
  as_app sh -c 'cd "$1/backend" && [ -f "data/piper/$2.onnx" ] || { mkdir -p data/piper && .venv/bin/python -m piper.download_voices --data-dir data/piper "$2"; }' \
    sh "$APP_DIR" "$VOICE" || warn "Die Piper-Stimme ließ sich nicht laden, ohne ElevenLabs-Schlüssel bleibt es still."

  if [ ! -f "$APP_DIR/.env" ]; then
    install -o "$APP_USER" -g "$APP_USER" -m 600 "$APP_DIR/.env.example" "$APP_DIR/.env"
    set_env COMMENTARY_LANG de
  fi
  chown "$APP_USER:$APP_USER" "$APP_DIR/.env"
  chmod 600 "$APP_DIR/.env"
  if [ -n "$PIN" ]; then set_env RACE_PIN "$PIN"; fi
  if [ -n "$EL_KEY" ]; then set_env ELEVENLABS_API_KEY "$EL_KEY"; fi
  if [ -n "$OR_KEY" ]; then set_env OPENROUTER_API_KEY "$OR_KEY"; fi
  # Namen und Adressen, unter denen andere Geräte die App öffnen.
  local host ip hosts
  host="$(hostname | cut -d. -f1 | tr '[:upper:]' '[:lower:]')"
  hosts="127.0.0.1,localhost,$host,$host.local"
  for ip in $(hostname -I); do
    case "$ip" in *:*) ;; *) hosts="$hosts,$ip" ;; esac
  done
  set_env ALLOWED_HOSTS "$hosts"
}

install_service() {
  step "Dienst einrichten"
  cat >/etc/systemd/system/race-control.service <<UNIT
[Unit]
Description=Race Control
After=network.target bluetooth.service

[Service]
User=$APP_USER
WorkingDirectory=$APP_DIR/backend
ExecStart=$APP_DIR/backend/.venv/bin/python -m app --host 0.0.0.0 --port $PORT
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=full
ProtectHome=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT

  cat >/usr/local/sbin/race-control-update <<UPDATE
#!/bin/sh
# Neuesten Stand von GitHub holen, bauen und Race Control neu starten.
[ "\$(id -u)" -eq 0 ] || { echo "Bitte mit sudo starten: sudo race-control-update" >&2; exit 1; }
cd "$APP_DIR" || exit 1
systemctl stop race-control
runuser -u $APP_USER -- env HOME="$APP_HOME" PATH="$NODE_DIR/bin:/usr/local/bin:/usr/bin:/bin" ./update.sh --no-start
result=\$?
systemctl start race-control
[ \$result -eq 0 ] && echo "Race Control läuft wieder. Seite im Browser neu laden." || echo "Das Update hat nicht geklappt, Meldung siehe oben." >&2
exit \$result
UPDATE
  chmod 755 /usr/local/sbin/race-control-update
  systemctl daemon-reload
  systemctl enable race-control
  systemctl restart race-control
  STOPPED=0

  if command -v ufw >/dev/null && ufw status | grep -q '^Status: active'; then
    local net
    for net in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16; do
      ufw allow from "$net" to any port "$PORT" proto tcp comment "Race Control" >/dev/null
    done
  fi
}

install_kiosk() {
  step "Vollbild-Start einrichten"
  mkdir -p /etc/race-control /usr/share/xsessions "$(dirname "$LIGHTDM_CONF")" "$(dirname "$FORCE_KIOSK")" "$(dirname "$POLICIES")"

  # Nur Desktop-Kürzel und Lautstärketasten, kein Menü, keine Fensterrahmen.
  cat >/etc/race-control/openbox.xml <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<openbox_config xmlns="http://openbox.org/3.4/rc">
  <focus><focusNew>yes</focusNew></focus>
  <keyboard>
    <keybind key="C-A-j">
      <action name="Execute"><command>dm-tool switch-to-greeter</command></action>
    </keybind>
    <keybind key="XF86AudioRaiseVolume">
      <action name="Execute"><command>pactl set-sink-volume @DEFAULT_SINK@ +5%</command></action>
    </keybind>
    <keybind key="XF86AudioLowerVolume">
      <action name="Execute"><command>pactl set-sink-volume @DEFAULT_SINK@ -5%</command></action>
    </keybind>
    <keybind key="XF86AudioMute">
      <action name="Execute"><command>pactl set-sink-mute @DEFAULT_SINK@ toggle</command></action>
    </keybind>
  </keyboard>
  <mouse>
    <context name="Client">
      <mousebind button="Left" action="Press"><action name="Focus"/><action name="Raise"/></mousebind>
    </context>
  </mouse>
  <applications>
    <application type="normal"><decor>no</decor><maximized>yes</maximized></application>
  </applications>
</openbox_config>
XML

  cat >/usr/local/bin/race-control-kiosk <<KIOSK
#!/bin/sh
# Sitzung des Benutzers $KIOSK_USER: nur Race Control im Vollbild.
xset s off -dpms
xsetroot -solid '#0b0d10'
openbox --config-file /etc/race-control/openbox.xml &
until curl -sf -o /dev/null http://127.0.0.1:$PORT/; do sleep 1; done
while true; do
  firefox --kiosk http://127.0.0.1:$PORT/
  sleep 1
done
KIOSK
  chmod 755 /usr/local/bin/race-control-kiosk

  cat >/usr/share/xsessions/race-control.desktop <<'DESKTOP'
[Desktop Entry]
Name=Race Control
Comment=Race Control im Vollbild
Exec=/usr/local/bin/race-control-kiosk
Type=Application
DESKTOP

  # Auch wenn am Anmeldebildschirm eine andere Sitzung gewählt wird, bekommt
  # der Kinder-Benutzer nur den Kiosk.
  cat >"$FORCE_KIOSK" <<FORCE
if [ "\$(id -un)" = "$KIOSK_USER" ]; then
  exec /usr/local/bin/race-control-kiosk
fi
FORCE

  if [ -f /etc/lightdm/lightdm.conf ] && grep -q '^[[:space:]]*autologin-' /etc/lightdm/lightdm.conf; then
    # Diese Datei hat Vorrang vor unserer: eine dort eingestellte Anmeldung abschalten.
    [ -e /etc/lightdm/lightdm.conf.vor-race-control ] || cp /etc/lightdm/lightdm.conf /etc/lightdm/lightdm.conf.vor-race-control
    sed -i 's/^[[:space:]]*autologin-/#&/' /etc/lightdm/lightdm.conf
  fi
  cat >"$LIGHTDM_CONF" <<CONF
[Seat:*]
autologin-user=$KIOSK_USER
autologin-user-timeout=0
autologin-session=race-control
CONF

  if [ -f "$POLICIES" ] && ! grep -q '"http://127.0.0.1/\*"' "$POLICIES"; then
    [ -e "$POLICIES.vor-race-control" ] || cp "$POLICIES" "$POLICIES.vor-race-control"
  fi
  cat >"$POLICIES" <<'JSON'
{
  "policies": {
    "WebsiteFilter": { "Block": ["<all_urls>"], "Exceptions": ["http://127.0.0.1/*"] },
    "Permissions": { "Autoplay": { "Allow": ["http://127.0.0.1:8000"], "Default": "allow-audio-video" } },
    "BlockAboutAddons": true,
    "BlockAboutConfig": true,
    "BlockAboutProfiles": true,
    "BlockAboutSupport": true,
    "DisableAppUpdate": true,
    "DisableDeveloperTools": true,
    "DisableFirefoxAccounts": true,
    "DisableFirefoxStudies": true,
    "DisablePocket": true,
    "DisableProfileImport": true,
    "DisableTelemetry": true,
    "DontCheckDefaultBrowser": true,
    "InstallAddonsPermission": { "Default": false },
    "NoDefaultBookmarks": true,
    "OfferToSaveLogins": false,
    "OverrideFirstRunPage": "",
    "OverridePostUpdatePage": "",
    "PasswordManagerEnabled": false
  }
}
JSON
}

check_result() {
  step "Prüfen"
  local i
  for i in $(seq 1 30); do
    if curl -sf -o /dev/null "http://127.0.0.1:$PORT/"; then break; fi
    if [ "$i" -eq 30 ]; then fail "Race Control antwortet nicht. Ursache ansehen mit: journalctl -u race-control -n 50"; fi
    sleep 1
  done
  curl -sf "http://127.0.0.1:$PORT/api/pin" | grep -q '"enabled": *true' || fail "Die Rennleiter-PIN ist nicht aktiv. Prüfe RACE_PIN in $APP_DIR/.env"
  echo "Race Control läuft, die Rennleiter-PIN ist aktiv."
  echo "Im Heimnetz erreichbar unter:"
  sed -n 's/^ALLOWED_HOSTS=//p' "$APP_DIR/.env" | tr ',' '\n' | grep -vxE '127\.0\.0\.1|localhost' | sed "s|.*|  http://&:$PORT|"
  echo
  echo "Jetzt neu starten: sudo reboot"
  echo "Danach startet Race Control im Vollbild. Auf deinen Desktop: Strg+Alt+J"
}

check_system
case "${1:-}" in
  --remove) remove_kiosk; exit ;;
  "") ;;
  *) fail "Unbekannte Option: $1" ;;
esac
command -v git >/dev/null || fail "git fehlt. Installieren mit: sudo apt install git"
find_source
ask
install_packages
install_tools
create_users
install_app
install_service
install_kiosk
check_result
