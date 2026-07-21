#!/bin/bash

echo "Starting GitHub Updates Bot in the background..."

if [ -f "bot.pid" ]; then
    PID=$(cat bot.pid)
    if ps -p $PID > /dev/null 2>&1; then
        echo "Error: Bot is already running with PID $PID. Please run stop_bot.sh first."
        exit 1
    else
        echo "Found stale bot.pid, cleaning it up..."
        rm bot.pid
    fi
fi

if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
fi

# Run the bot in the background using nohup, outputting logs to bot.log
nohup python github_updates_bot.py > bot.log 2>&1 &

# Save the Process ID (PID) so the stop script knows what to kill
echo $! > bot.pid
echo "Bot started with PID $(cat bot.pid). Output is being logged to bot.log."
