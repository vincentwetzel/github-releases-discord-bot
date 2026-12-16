# GitHub Releases Discord Bot

A Discord bot that monitors GitHub repositories for new releases and posts them to designated channels.

## Features

* **Multi-repository monitoring**: Watch multiple GitHub repositories at the same time.
* **Targeted delivery**: Send each repository's release updates to a specific Discord text channel.
* **Rich embeds**: Post release title, notes, author, and release link in Discord embeds.
* **Persistent configuration**: Store repository mappings and the last announced release tag in a local `config.json` file.
* **Release download monitoring**: Optionally report new downloads for assets in each repository's latest release.
* **Owner notifications**: DM the configured owner when the bot starts successfully.

---

## Setup Guide

Follow these steps to set up and run the bot on your own server.

### 1. Prerequisites

Ensure you have the following installed on your system:

* [Python 3.8+](https://www.python.org/downloads/)
* [Git](https://git-scm.com/)

### 2. Clone the Repository

Clone this repository to your local machine:

```bash
git clone https://github.com/vincentwetzel/github-releases-discord-bot.git ~/github-releases-discord-bot
cd ~/github-releases-discord-bot
```

### 3. Create a Virtual Environment and Install Dependencies

It is highly recommended to use a virtual environment to manage dependencies:

```bash
# Create a private virtual environment for this bot
python3 -m venv .venv
source .venv/bin/activate

# Install required dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

---

## Authentication & Credentials Setup

The bot requires authentication credentials from both Discord and GitHub. Follow these steps to generate them and configure your bot.

### 1. Get a Discord Bot Token
1. Go to the [Discord Developer Portal](https://discord.com/developers/applications).
2. Click **New Application** in the top right, name your bot, and save.
3. In the left sidebar, navigate to the **Bot** tab.
4. Under the **Token** section, click **Reset Token** and copy the generated token. Keep this token safe and secure!
5. Scroll down to the **Privileged Gateway Intents** section.
6. Enable the **Message Content Intent** toggle. Click **Save Changes**.
7. To invite the bot to your server:
   * Go to **OAuth2** > **URL Generator** in the sidebar.
   * Under **Scopes**, select `bot` and `applications.commands`.
   * Under **Bot Permissions**, select `Send Messages`, `Embed Links`, and `Read Message History`.
   * Copy the generated URL, open it in your browser, and authorize the bot to join your server.

### 2. Get a GitHub Personal Access Token (PAT)
To avoid severe API rate limits, the bot requires a GitHub Personal Access Token:
1. Log in to your GitHub account and navigate to [GitHub Personal Access Tokens](https://github.com/settings/tokens).
2. Click **Generate new token** (either Fine-Grained or Classic).
3. If using **Fine-Grained Tokens**:
   * Set the name and expiration.
   * Under **Repository access**, select **Public Repositories (read-only)** or **All repositories** depending on your needs.
   * Under **Permissions** > **Repository permissions**, grant **Read-only** access to **Contents**.
4. If using **Classic Tokens**:
   * No specific scopes are required to view public repository release notes. Leave all scope boxes unchecked for maximum security.
5. Click **Generate token** and copy the resulting string.

### 3. Configure Environment Variables
Copy the example environment file to create your active configuration:

```bash
cp .env.example .env
```

Then fill in the values in `.env`:

```env
DISCORD_BOT_TOKEN=your_copied_discord_bot_token_here
GITHUB_TOKEN=your_copied_github_pat_here
OWNER_DISCORD_ID=your_discord_user_id_here
UPDATE_INTERVAL_MINUTES=15
DOWNLOAD_CHECK_INTERVAL_HOURS=1
```

`config.json` is created and updated by the bot at runtime. Use `config.json.example` as a reference if you need to seed it manually. Each repository entry can also store `last_release_tag` so the bot avoids repeat announcements after a restart.

`UPDATE_INTERVAL_MINUTES` controls new-release checks (15 minutes by default).
`DOWNLOAD_CHECK_INTERVAL_HOURS` controls release asset download-count checks
(1 hour by default). Download checks run on the same scheduler, so a count
increase may be reported up to one scheduler interval after the hourly check
becomes due.

---

## Running the Bot

Once configuration is complete, start the bot using the Ubuntu helper script:

```bash
chmod +x start_bot.sh stop_bot.sh
./start_bot.sh
```

Upon a successful connection, you will see a console message:

`Logged in as GitHub Releases Discord Bot#1234`

You can also use the included helper scripts:

```bash
./stop_bot.sh
```

The scripts always resolve paths relative to the repository. `start_bot.sh` uses
`.venv/bin/python` and fails clearly if that environment has not been created.
Set `PYTHON_BIN=/absolute/path/to/python` only when you intentionally use a
virtual environment outside this repository. Runtime files are `bot.pid`,
`bot.log`, and `config.json` in this directory.

Logs rotate at local midnight. The current log remains `bot.log`; archived
logs use date suffixes such as `bot.log.2026-08-29`, with the 14 most recent
daily archives retained.

The supported management scripts are `start_bot.sh`, `stop_bot.sh`, and
`update`. The update script requires a clean working tree, performs a
fast-forward-only update from `origin/master`, then restarts the bot with
`start_bot.sh`.

Each bot should have its own virtual environment. A repository-local `.venv`
is a practical choice on a single VM because dependencies remain isolated and
the environment is ignored by Git. It is not committed or shared with other
bots.

To update the clone and verify the interpreter and running process on GCP:

```bash
./update
./.venv/bin/python -c 'import sys; print(sys.executable); print(sys.version)'
cat bot.pid
ps -fp "$(cat bot.pid)"
```

---

## Usage & Commands

Once the bot is online in your server, configure monitored repositories using Discord slash commands. The bot syncs its application commands on startup.

*Note: Ensure the bot can view the target channel and send messages with embeds there. Commands must be run in a server where the bot is installed.*

### `/gh_add <repo_full_name> <channel> [monitor_downloads] [download_channel]`

Monitor a new GitHub repository and link it to a specific Discord channel.

* **Example**: `/gh_add python/cpython #general`
* **Note**: The repository name must use `owner/name` format.
* `monitor_downloads` defaults to `true`. The first check silently records the current counts, then reports increases for assets in the latest release hourly by default. Set it to `false` to disable download updates.
* `download_channel` optionally selects a separate channel for download updates; otherwise the release channel is used.

For an existing repository entry, set `monitor_downloads` and, if desired,
`download_channel_id` in `config.json`. Omit `download_channel_id` to use that
entry's `channel_id`.

### `/gh_remove <repo_full_name>`

Stop monitoring a GitHub repository.

* **Example**: `/gh_remove python/cpython`
* **Note**: The repository name must use `owner/name` format.

### `/gh_list`

List all currently monitored GitHub repositories and their corresponding Discord target channels.

* **Example**: `/gh_list`

### `/gh_help`

Show the available bot commands.

---

## Behavior Notes

* Release notifications are delivered as Discord embeds.
* Release notes are truncated to fit Discord's embed description limit.
* The background checker uses the configured `UPDATE_INTERVAL_MINUTES` value and adds a small random delay before each pass.
* If a repository cannot be resolved or a release cannot be fetched, the bot skips that repository and continues checking the rest.
* Download monitoring tracks aggregate per-asset GitHub download counts, not people or confirmed installs. It follows only the latest release; a new/replaced asset or release establishes a silent baseline, and count decreases do not generate updates.
