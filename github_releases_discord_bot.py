# github_releases_discord_bot.py

import asyncio
import json
import os
import random
import logging
from datetime import datetime, timedelta, timezone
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
DOWNLOAD_CHECK_INTERVAL_HOURS = int(os.getenv("DOWNLOAD_CHECK_INTERVAL_HOURS", "1"))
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
            if repo.get("monitor_downloads", False):
                await check_latest_release_downloads(repo)
    except Exception:
        logger.exception("Release check failed; the polling task will continue.")


def utc_now():
    return datetime.now(timezone.utc)


async def check_latest_release_downloads(repo):
    now = utc_now()
    retry_at = repo.get("download_retry_after")
    if retry_at:
        try:
            if now < datetime.fromisoformat(retry_at):
                return
        except ValueError:
            logger.warning("Invalid download retry timestamp; retrying immediately")

    last_check = repo.get("download_last_checked_at")
    if last_check:
        try:
            if now - datetime.fromisoformat(last_check) < timedelta(
                hours=DOWNLOAD_CHECK_INTERVAL_HOURS
            ):
                return
        except ValueError:
            logger.warning("Invalid download check timestamp; checking immediately")

    result = github_client.get_latest_release_asset_counts(repo["owner"], repo["name"])
    if result is None:
        backoff_minutes = repo.get("download_backoff_minutes", 15)
        repo["download_backoff_minutes"] = min(backoff_minutes * 2, 360)
        repo["download_retry_after"] = (now + timedelta(minutes=backoff_minutes)).isoformat()
        save_config(config)
        return

    current_tag = result["tag"]
    previous = repo.get("download_counts", {})
    previous_assets = previous.get("assets", {}) if previous.get("tag") == current_tag else {}
    current_assets = {}
    increases = []

    for asset in result["assets"]:
        asset_id = str(asset["id"])
        count = asset["download_count"]
        old = previous_assets.get(asset_id)
        if old is not None and count > old.get("count", 0):
            increases.append((asset["name"], count - old["count"]))
        current_assets[asset_id] = {"name": asset["name"], "count": count}

    if increases:
        channel_id = repo.get("download_channel_id", repo["channel_id"])
        channel = bot.get_channel(channel_id)
        if not channel:
            logger.warning("Download channel %s is unavailable", channel_id)
            return
        lines = "\n".join(
            f"**{name}**: +{count:,} downloads" for name, count in increases
        )
        try:
            await channel.send(
                f"GitHub downloads for **{repo['owner']}/{repo['name']}** "
                f"release **{current_tag}**:\n{lines}"
            )
        except Exception:
            logger.exception("Failed to send download update; keeping prior baseline")
            return

    repo["download_counts"] = {"tag": current_tag, "assets": current_assets}
    repo["download_last_checked_at"] = now.isoformat()
    repo.pop("download_retry_after", None)
    repo.pop("download_backoff_minutes", None)
    save_config(config)


@check_releases.error
async def check_releases_error(error):
    logger.error(
        "Release polling task stopped unexpectedly: %s",
        error,
        exc_info=(type(error), error, error.__traceback__),
    )


@bot.tree.command(name="gh_add", description="Monitor a GitHub repository for releases")
async def gh_add(
    interaction: discord.Interaction,
    repo_full_name: str,
    channel: discord.TextChannel,
    monitor_downloads: bool = True,
    download_channel: discord.TextChannel = None,
):
    try:
        owner, name = repo_full_name.split("/")
    except ValueError:
        await interaction.response.send_message("Invalid repository format. Use owner/name.", ephemeral=True)
        return

    if find_repo(owner, name):
        await interaction.response.send_message("Repository already being monitored.", ephemeral=True)
        return

    repo_config = {
        "owner": owner,
        "name": name,
        "channel_id": channel.id,
        "last_release_tag": None,
        "monitor_downloads": monitor_downloads,
    }
    if download_channel:
        repo_config["download_channel_id"] = download_channel.id
    config["repositories"].append(repo_config)
    save_config(config)
    status = "with download monitoring" if monitor_downloads else ""
    await interaction.response.send_message(
        f"Now monitoring {repo_full_name} in {channel.mention} {status}.".strip()
    )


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
        "Commands: /gh_add <owner/name> <channel> [monitor_downloads=true] "
        "[download_channel], /gh_remove <owner/name>, /gh_list, /gh_help. "
        "Download monitoring checks only the latest release hourly by default.",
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
