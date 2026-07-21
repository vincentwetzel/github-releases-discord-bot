# github_updates_bot.py

import os
import sys
import socket
import asyncio
import random
import json
import discord
from discord.ext import commands, tasks
from discord import app_commands
from dotenv import load_dotenv
from github_client import get_latest_release

def enforce_single_instance():
    global _lock_socket
    _lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        _lock_socket.bind(('127.0.0.1', 38294))
    except OSError:
        print("Error: Another instance of the bot is already running. Exiting.")
        sys.exit(1)

enforce_single_instance()

load_dotenv()
DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
OWNER_DISCORD_ID = os.getenv("OWNER_DISCORD_ID")
UPDATE_INTERVAL_MINUTES = int(os.getenv("UPDATE_INTERVAL_MINUTES", 15))

if not OWNER_DISCORD_ID:
    print("Error: OWNER_DISCORD_ID is not set in the environment.")
    sys.exit(1)

intents = discord.Intents.default()
intents.message_content = True

class GitHubUpdatesBot(commands.Bot):
    async def close(self):
        try:
            owner = await self.fetch_user(self.owner_id)
            await owner.send("GitHub Updates Bot is shutting down.")
        except Exception as e:
            print(f"Failed to send shutdown DM: {e}")
        await super().close()

bot = GitHubUpdatesBot(command_prefix="gh!", intents=intents)
bot.owner_id = int(OWNER_DISCORD_ID)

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
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s)")
    except Exception as e:
        print(f"Failed to sync commands: {e}")

    if not check_for_updates.is_running():
        check_for_updates.start()

    if not getattr(bot, 'startup_dm_sent', False):
        try:
            owner = await bot.fetch_user(bot.owner_id)
            await owner.send("GitHub Updates Bot has started and is now online.")
            bot.startup_dm_sent = True
        except Exception as e:
            print(f"Failed to send startup DM: {e}")

@bot.tree.command(name="gh_add", description="Monitor a new GitHub repository and link it to a specific Discord channel.")
@app_commands.describe(repo_full_name="The repository in owner/repo_name format", channel="The Discord channel to send updates to")
async def add(interaction: discord.Interaction, repo_full_name: str, channel: discord.TextChannel):
    try:
        owner, repo_name = repo_full_name.split("/")
        repo_info = {"owner": owner, "name": repo_name, "channel_id": channel.id}
        config["repositories"].append(repo_info)
        save_config()
        await interaction.response.send_message(f"Added {repo_full_name} to be monitored in {channel.mention}")
    except ValueError:
        await interaction.response.send_message("Invalid repository format. Please use `owner/repo_name`.", ephemeral=True)

@bot.tree.command(name="gh_remove", description="Stop monitoring a GitHub repository.")
@app_commands.describe(repo_full_name="The repository in owner/repo_name format")
async def remove(interaction: discord.Interaction, repo_full_name: str):
    try:
        owner, repo_name = repo_full_name.split("/")
        initial_len = len(config["repositories"])
        config["repositories"] = [
            repo for repo in config["repositories"]
            if not (repo["owner"] == owner and repo["name"] == repo_name)
        ]
        if len(config["repositories"]) < initial_len:
            save_config()
            await interaction.response.send_message(f"Removed {repo_full_name} from monitoring.")
        else:
            await interaction.response.send_message(f"{repo_full_name} not found in monitoring list.", ephemeral=True)
    except ValueError:
        await interaction.response.send_message("Invalid repository format. Please use `owner/repo_name`.", ephemeral=True)

@bot.tree.command(name="gh_list", description="List all currently monitored GitHub repositories.")
async def list_repos(interaction: discord.Interaction):
    if not config["repositories"]:
        await interaction.response.send_message("No repositories are being monitored.")
        return

    message = "Currently monitoring the following repositories:\n"
    for repo in config["repositories"]:
        channel = bot.get_channel(repo["channel_id"])
        channel_mention = channel.mention if channel else "#unknown-channel"
        message += f"- {repo['owner']}/{repo['name']} in {channel_mention}\n"
    await interaction.response.send_message(message)

@bot.tree.command(name="gh_help", description="Show this help message.")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="GitHub Updates Bot Commands",
        description="Here is the list of available commands:",
        color=discord.Color.blue()
    )
    embed.add_field(name="/gh_add <repo_full_name> <channel>", value="Monitor a new GitHub repository and link it to a specific Discord channel.", inline=False)
    embed.add_field(name="/gh_remove <repo_full_name>", value="Stop monitoring a GitHub repository.", inline=False)
    embed.add_field(name="/gh_list", value="List all currently monitored GitHub repositories and their corresponding Discord target channels.", inline=False)
    embed.add_field(name="/gh_help", value="Show this help message.", inline=False)
    await interaction.response.send_message(embed=embed)

@tasks.loop(minutes=UPDATE_INTERVAL_MINUTES)
async def check_for_updates():
    # Add random jitter (0 to 60 seconds) to avoid mathematically perfect intervals
    jitter_seconds = random.uniform(0, 60)
    await asyncio.sleep(jitter_seconds)

    print("Checking for new releases...")
    for repo_info in config["repositories"]:
        repo_full_name = f"{repo_info['owner']}/{repo_info['name']}"
        latest_release = get_latest_release(repo_info["owner"], repo_info["name"])

        if latest_release:
            if repo_full_name not in last_checked_releases or last_checked_releases[repo_full_name] != latest_release.tag_name:
                last_checked_releases[repo_full_name] = latest_release.tag_name
                channel = bot.get_channel(repo_info["channel_id"])
                if channel:
                    release_body = latest_release.body or "*No release notes provided.*"
                    if len(release_body) > 4096:
                        release_body = release_body[:4093] + "..."

                    embed = discord.Embed(
                        title=f"New Release: {latest_release.title}",
                        description=release_body,
                        url=latest_release.html_url
                    )
                    embed.set_author(name=repo_full_name)
                    await channel.send(embed=embed)

@check_for_updates.before_loop
async def before_check_for_updates():
    await bot.wait_until_ready()

bot.run(DISCORD_BOT_TOKEN)
