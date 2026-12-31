#!/bin/bash
# Type a message into another Claude Code pane and press Enter, then verify it left the input box.
# Usage: scripts/tell_session.sh SESSION_ID "message"
S=$1; MSG=$2; IT=~/.config/iterm2/it2
$IT session send "$MSG" --session "$S"; sleep 1
$IT session send $'\r' --session "$S"; sleep 3
# Claude Code's input box is the line after the prompt glyph; empty means submitted (or queued while busy)
BOX=$($IT session read --session "$S" | grep -A2 '^❯' | tail -n +1 | tr -d '[:space:]❯─')
if [ -n "$BOX" ] && echo "$BOX" | grep -qF "$(echo "${MSG:0:20}" | tr -d '[:space:]')"; then
  $IT session send $'\r' --session "$S"; sleep 3
  BOX=$($IT session read --session "$S" | grep -A2 '^❯' | tr -d '[:space:]❯─')
  echo "$BOX" | grep -qF "$(echo "${MSG:0:20}" | tr -d '[:space:]')" && { echo "NOT SENT"; exit 1; }
fi
echo "sent"
