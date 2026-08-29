# github_releases_discord_bot.py

import asyncio
import json
import os
import random
import logging
from logging.handlers import TimedRotatingFileHandler
import sys
from pathlib import Path

import discord
from discord.ext import commands, tasks

from github_client import GitHubClient

# Load the local development environment without requiring another dependency.
env_file = Path(__file__).with_name(".env")
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        if separator and key.strip() and not key.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip('"\''))

log_handlers = [
    TimedRotatingFileHandler(
        Path(__file__).with_name("bot.log"),
        when="midnight",
        interval=1,
        backupCount=14,
        encoding="utf-8",
    )
]
if sys.stdout.isatty():
    log_handlers.append(logging.StreamHandler())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=log_handlers,
)
logger = logging.getLogger(__name__)

# Configuration
TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
OWNER_DISCORD_ID = int(os.getenv("OWNER_DISCORD_ID", "0"))
UPDATE_INTERVAL_MINUTES = int(os.getenv("UPDATE_INTERVAL_MINUTES", "15"))
CONFIG_FILE = Path(__file__).with_name("config.json")


# Initialize Discord bot with intents
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="/", intents=intents)


def load_config():
    if not CONFIG_FILE.exists():
        return {"repositories": []}
    with CONFIG_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_config(config):
    temporary_file = CONFIG_FILE.with_suffix(".json.tmp")
    with temporary_file.open("w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    os.replace(temporary_file, CONFIG_FILE)


config = load_config()
github_client = GitHubClient(GITHUB_TOKEN)


def find_repo(owner, name):
    for repo in config["repositories"]:
        if repo["owner"] == owner and repo["name"] == name:
            return repo
    return None


@bot.event
async def on_ready():
    logger.info("Logged in as %s", bot.user)
    try:
        synced = await bot.tree.sync()
        logger.info("Synced %d commands.", len(synced))
    except Exception as e:
        logger.exception("Failed to sync commands")

    if OWNER_DISCORD_ID:
        try:
            user = await bot.fetch_user(OWNER_DISCORD_ID)
            await user.send(f"Bot started successfully as {bot.user}.")
        except Exception as e:
            logger.exception("Failed to send startup DM")

    if not check_releases.is_running():
        check_releases.start()


@tasks.loop(minutes=UPDATE_INTERVAL_MINUTES)
async def check_releases():
    try:
        await asyncio.sleep(random.uniform(0, 5))
        for repo in config["repositories"]:
            latest_release = github_client.get_latest_release(repo["owner"], repo["name"])
            if latest_release and latest_release.tag_name != repo.get("last_release_tag"):
                channel = bot.get_channel(repo["channel_id"])
                if channel:
                    embed = discord.Embed(
                        title=latest_release.name or latest_release.tag_name,
                        url=latest_release.html_url,
                        description=(latest_release.body or "")[:4000],
                        color=discord.Color.blue(),
                    )
                    author = latest_release.author.login if latest_release.author else "GitHub"
                    embed.set_footer(text=f"Released by {author}")
                    await channel.send(embed=embed)
                    repo["last_release_tag"] = latest_release.tag_name
                    save_config(config)
    except Exception:
        logger.exception("Release check failed; the polling task will continue.")


@check_releases.error
async def check_releases_error(error):
    logger.error(
        "Release polling task stopped unexpectedly: %s",
        error,
        exc_info=(type(error), error, error.__traceback__),
    )


@bot.tree.command(name="gh_add", description="Monitor a GitHub repository for releases")
async def gh_add(interaction: discord.Interaction, repo_full_name: str, channel: discord.TextChannel):
    try:
        owner, name = repo_full_name.split("/")
    except ValueError:
        await interaction.response.send_message("Invalid repository format. Use owner/name.", ephemeral=True)
        return

    if find_repo(owner, name):
        await interaction.response.send_message("Repository already being monitored.", ephemeral=True)
        return

    config["repositories"].append(
        {"owner": owner, "name": name, "channel_id": channel.id, "last_release_tag": None}
    )
    save_config(config)
    await interaction.response.send_message(f"Now monitoring {repo_full_name} in {channel.mention}.")


@bot.tree.command(name="gh_remove", description="Stop monitoring a GitHub repository")
async def gh_remove(interaction: discord.Interaction, repo_full_name: str):
    try:
        owner, name = repo_full_name.split("/")
    except ValueError:
        await interaction.response.send_message("Invalid repository format. Use owner/name.", ephemeral=True)
        return

    repo = find_repo(owner, name)
    if not repo:
        await interaction.response.send_message("Repository not found.", ephemeral=True)
        return

    config["repositories"].remove(repo)
    save_config(config)
    await interaction.response.send_message(f"Stopped monitoring {repo_full_name}.")


@bot.tree.command(name="gh_list", description="List monitored GitHub repositories")
async def gh_list(interaction: discord.Interaction):
    if not config["repositories"]:
        await interaction.response.send_message("No repositories are being monitored.", ephemeral=True)
        return

    lines = []
    for repo in config["repositories"]:
        channel = bot.get_channel(repo["channel_id"])
        lines.append(
            f"{repo['owner']}/{repo['name']} -> {channel.mention if channel else repo['channel_id']}"
        )
    await interaction.response.send_message("\n".join(lines), ephemeral=True)


@bot.tree.command(name="gh_help", description="Show help for repository monitoring commands")
async def gh_help(interaction: discord.Interaction):
    await interaction.response.send_message(
        "Commands: /gh_add <owner/name> <channel>, /gh_remove <owner/name>, /gh_list, /gh_help",
        ephemeral=True,
    )


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("DISCORD_BOT_TOKEN is not configured")
    try:
        bot.run(TOKEN, log_handler=None)
    except Exception:
        logger.exception("Bot stopped unexpectedly")
        raise
