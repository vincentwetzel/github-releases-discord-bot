#!/usr/bin/env bash

set -u

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
BOT_SCRIPT="$SCRIPT_DIR/github_releases_discord_bot.py"
PID_FILE="$SCRIPT_DIR/bot.pid"

if [ ! -f "$PID_FILE" ]; then
    echo "Bot is not running (no PID file)."
    exit 0
fi

PID="$(cat "$PID_FILE")"
ARGS="$(ps -p "$PID" -o args= 2>/dev/null || true)"
if [ -z "$ARGS" ]; then
    echo "Removing stale PID file for PID $PID."
    rm -f "$PID_FILE"
    exit 0
fi

if [[ "$ARGS" != *"$BOT_SCRIPT"* ]]; then
    echo "Refusing to stop PID $PID: it is not this bot." >&2
    exit 1
fi

kill "$PID" 2>/dev/null || true
for _ in 1 2 3 4 5; do
    kill -0 "$PID" 2>/dev/null || break
    sleep 1
done

if kill -0 "$PID" 2>/dev/null; then
    echo "Bot did not stop after 5 seconds; sending SIGKILL."
    kill -KILL "$PID" 2>/dev/null || true
fi

rm -f "$PID_FILE"
echo "Bot stopped."
