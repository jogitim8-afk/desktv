#!/usr/bin/env bash
# Desk TV agent setup for Linux: virtualenv and a systemd user service that
# starts at login.   Usage: ./install_linux.sh
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"

python3 -m venv "$here/.venv"
"$here/.venv/bin/python" -m pip install --quiet --no-cache-dir -r "$here/requirements.txt"

# The USB port belongs to the dialout group. Until you log in again after being
# added to it, only `sg` can grant it, so the service always goes through sg.
user="$(id -un)"
if ! id -nG "$user" | tr ' ' '\n' | grep -qx dialout; then
  echo "Note: run 'sudo usermod -aG dialout $user' so the agent can use USB."
fi

mkdir -p "$HOME/.config/systemd/user" "$HOME/.cache"
cat > "$HOME/.config/systemd/user/desktv.service" <<UNIT
[Unit]
Description=Desk TV agent
After=graphical-session.target

[Service]
WorkingDirectory=${here//%/%%}
ExecStart=/usr/bin/sg dialout -c "exec .venv/bin/python -u desktv_agent.py"
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
UNIT

systemctl --user daemon-reload
systemctl --user enable desktv.service >/dev/null
systemctl --user restart desktv.service
echo "Desk TV agent running. Log: $HOME/.cache/desktv.log"
