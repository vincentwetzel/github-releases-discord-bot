#!/bin/bash

echo "Starting GitHub Releases Discord Bot in the background..."

# Always run from the directory containing this script so relative paths work
# regardless of the caller's current directory.
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

# Stop any bot process left over from a previous start.  This covers both the
# tracked PID and instances started without (or before) bot.pid was created.
if [ -f "bot.pid" ]; then
    PID=$(cat bot.pid)
    if ps -p $PID > /dev/null 2>&1; then
        echo "Stopping existing bot with PID $PID..."
        kill "$PID" 2>/dev/null || true
    fi
    rm -f bot.pid
fi

BOT_PIDS=$(pgrep -f '[g]ithub_releases_discord_bot\.py' 2>/dev/null || true)
if [ -n "$BOT_PIDS" ]; then
    echo "Stopping existing bot instance(s)..."
    kill $BOT_PIDS 2>/dev/null || true
    sleep 1
    REMAINING_PIDS=$(pgrep -f '[g]ithub_releases_discord_bot\.py' 2>/dev/null || true)
    [ -z "$REMAINING_PIDS" ] || kill -9 $REMAINING_PIDS 2>/dev/null || true
fi

# Prefer this repository's virtual environment. An explicitly configured
# PYTHON_BIN still takes precedence, followed by the system Python executable.
if [ -z "${PYTHON_BIN:-}" ] && [ -x "$SCRIPT_DIR/.venv/bin/python3" ]; then
    PYTHON_BIN="$SCRIPT_DIR/.venv/bin/python3"
else
    PYTHON_BIN="${PYTHON_BIN:-python3}"
fi

# Run the bot in the background using nohup, outputting logs to bot.log
nohup "$PYTHON_BIN" -u github_releases_discord_bot.py > bot.log 2>&1 &

# Save the Process ID (PID) so the stop script knows what to kill
echo $! > bot.pid
echo "Bot started with PID $(cat bot.pid). Output is being logged to bot.log."
