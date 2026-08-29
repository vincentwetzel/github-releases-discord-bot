#!/usr/bin/env bash

set -u

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
BOT_SCRIPT="$SCRIPT_DIR/github_releases_discord_bot.py"
PID_FILE="$SCRIPT_DIR/bot.pid"
LOG_FILE="$SCRIPT_DIR/bot.log"

if [ -n "${PYTHON_BIN:-}" ]; then
    : "Using explicitly configured PYTHON_BIN=$PYTHON_BIN"
else
    PYTHON_BIN="$SCRIPT_DIR/.venv/bin/python"
fi

if [ ! -x "$PYTHON_BIN" ]; then
    echo "Python interpreter not found: $PYTHON_BIN" >&2
    echo "Create the bot's virtual environment with:" >&2
    echo "  python3 -m venv '$SCRIPT_DIR/.venv'" >&2
    echo "  '$SCRIPT_DIR/.venv/bin/python' -m pip install -r '$SCRIPT_DIR/requirements.txt'" >&2
    exit 1
fi

# Restart only the process recorded by this repository. Never kill every
# Python process matching a filename; that could stop another bot on the VM.
if [ -f "$PID_FILE" ]; then
    PID="$(cat "$PID_FILE")"
    ARGS="$(ps -p "$PID" -o args= 2>/dev/null || true)"
    if [ -n "$ARGS" ] && [[ "$ARGS" == *"$BOT_SCRIPT"* ]]; then
        echo "Stopping existing bot with PID $PID..."
        kill "$PID" 2>/dev/null || true
        for _ in 1 2 3 4 5; do
            kill -0 "$PID" 2>/dev/null || break
            sleep 1
        done
    fi
    rm -f "$PID_FILE"
fi

nohup "$PYTHON_BIN" -u "$BOT_SCRIPT" >> "$LOG_FILE" 2>&1 &
PID=$!
echo "$PID" > "$PID_FILE"

echo "Bot started with PID $PID"
echo "Python: $PYTHON_BIN"
echo "Log: $LOG_FILE"
