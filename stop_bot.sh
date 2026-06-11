#!/bin/bash

echo "Stopping GitHub Updates Bot..."

if [ -f "bot.pid" ]; then
    PID=$(cat bot.pid)
    kill $PID
    rm bot.pid
    echo "Bot stopped."
else
    echo "bot.pid not found. Is the bot running?"
fi