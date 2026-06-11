# bot.py

import os
import json
import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv
from github_client import get_latest_release

load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

config = {"repositories": []}
last_checked_releases = {}

def load_config():
    global config
    if os.path.exists("config.json"):
        with open("config.json", "r") as f:
            config = json.load(f)

def save_config():
    with open("config.json", "w") as f:
        json.dump(config, f, indent=4)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    load_config()
    check_for_updates.start()

@bot.command()
async def add(ctx, repo_full_name: str, channel: discord.TextChannel):
    try:
        owner, repo_name = repo_full_name.split("/")
        repo_info = {"owner": owner, "name": repo_name, "channel_id": channel.id}
        config["repositories"].append(repo_info)
        save_config()
        await ctx.send(f"Added {repo_full_name} to be monitored in {channel.mention}")
    except ValueError:
        await ctx.send("Invalid repository format. Please use `owner/repo_name`.")

@bot.command()
async def remove(ctx, repo_full_name: str):
    try:
        owner, repo_name = repo_full_name.split("/")
        initial_len = len(config["repositories"])
        config["repositories"] = [
            repo for repo in config["repositories"]
            if not (repo["owner"] == owner and repo["name"] == repo_name)
        ]
        if len(config["repositories"]) < initial_len:
            save_config()
            await ctx.send(f"Removed {repo_full_name} from monitoring.")
        else:
            await ctx.send(f"{repo_full_name} not found in monitoring list.")
    except ValueError:
        await ctx.send("Invalid repository format. Please use `owner/repo_name`.")

@bot.command()
async def list(ctx):
    if not config["repositories"]:
        await ctx.send("No repositories are being monitored.")
        return

    message = "Currently monitoring the following repositories:\n"
    for repo in config["repositories"]:
        channel = bot.get_channel(repo["channel_id"])
        channel_mention = channel.mention if channel else "#unknown-channel"
        message += f"- {repo['owner']}/{repo['name']} in {channel_mention}\n"
    await ctx.send(message)

@tasks.loop(hours=1)
async def check_for_updates():
    print("Checking for new releases...")
    for repo_info in config["repositories"]:
        repo_full_name = f"{repo_info['owner']}/{repo_info['name']}"
        latest_release = get_latest_release(repo_info["owner"], repo_info["name"])

        if latest_release:
            if repo_full_name not in last_checked_releases or last_checked_releases[repo_full_name] != latest_release.tag_name:
                last_checked_releases[repo_full_name] = latest_release.tag_name
                channel = bot.get_channel(repo_info["channel_id"])
                if channel:
                    embed = discord.Embed(
                        title=f"New Release: {latest_release.title}",
                        description=latest_release.body,
                        url=latest_release.html_url
                    )
                    embed.set_author(name=repo_full_name)
                    await channel.send(embed=embed)

@check_for_updates.before_loop
async def before_check_for_updates():
    await bot.wait_until_ready()

bot.run(DISCORD_TOKEN)
