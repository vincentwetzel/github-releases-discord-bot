# GitHub Updates Bot

A Discord bot that monitors GitHub repositories for new releases and posts them to designated channels.

## Features

*   **Multi-Repo Monitoring**: Monitor multiple GitHub repositories simultaneously.
*   **Targeted Delivery**: Post release notes to specific Discord channels on a per-repository basis.
*   **Rich Embeds**: Release notes are displayed in clean, beautifully formatted Discord Embeds including release titles, release notes body, and a direct link to the release page.
*   **Persistent Configuration**: Tracks repository mappings dynamically using a local configuration file.

---

## Setup Guide

Follow these steps to set up and run the bot on your own server.

### 1. Prerequisites
Ensure you have the following installed on your system:
*   [Python 3.8+](https://www.python.org/downloads/)
*   [Git](https://git-scm.com/)

### 2. Clone the Repository
Clone this repository to your local machine:
```bash
git clone https://github.com/your-username/github-updates-bot.git
cd github-updates-bot
```

### 3. Create a Virtual Environment & Install Dependencies
It is highly recommended to use a virtual environment to manage dependencies:
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows (CMD/PowerShell):
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

# Install required dependencies
pip install -r requirements.txt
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
6. Enable the **Message Content Intent** toggle. This is required for the bot to read prefix commands (like `!add` and `!remove`). Click **Save Changes**.
7. To invite the bot to your server:
   * Go to the **OAuth2** -> **URL Generator** tab in the sidebar.
   * Under **Scopes**, check the box for `bot`.
   * Under **Bot Permissions**, check the boxes for:
     * `Send Messages`
     * `Embed Links`
     * `Read Message History`
   * Copy the URL generated at the bottom of the page, open it in your web browser, and authorize the bot to join your Discord server.

### 2. Get a GitHub Personal Access Token (PAT)
To avoid severe API rate limits, the bot requires a GitHub Personal Access Token:
1. Log in to your GitHub account and navigate to [GitHub Personal Access Tokens](https://github.com/settings/tokens).
2. Click **Generate new token** (either Fine-Grained or Classic).
3. If using **Fine-Grained Tokens**:
   * Set the name and expiration.
   * Under **Repository access**, select **Public Repositories (read-only)** or **All repositories** depending on your needs.
   * Under **Permissions**, grant read-only access to **Metadata**.
4. If using **Classic Tokens**:
   * No specific scopes are strictly required to view public repository release notes. You can leave all scope boxes unchecked for maximum security.
5. Click **Generate token** and copy the resulting string.

### 3. Configure Environment Variables
1. Copy the example environment file to create your active configuration:
   ```bash
   cp .env.example .env
   ```
2. Open the `.env` file in a text editor and fill in your copied tokens:
   ```env
   DISCORD_TOKEN=your_copied_discord_bot_token_here
   GITHUB_TOKEN=your_copied_github_pat_here
   ```

---

## Running the Bot

Once configuration is complete, start the bot using your Python interpreter:
```bash
python bot.py
```
Upon a successful connection, you will see a console message:
`Logged in as GitHub Updates Bot#1234`

---

## Usage & Commands

Once the bot is online in your server, you can configure the repositories you want to monitor directly using Discord text commands.

*Note: Ensure the bot has access to view and send messages in the target text channel.*

### `!add <owner>/<repo_name> #channel`
Monitor a new GitHub repository and link it to a specific Discord channel.
*   **Example**: `!add python/cpython #general`

### `!remove <owner>/<repo_name>`
Stop monitoring a GitHub repository.
*   **Example**: `!remove python/cpython`

### `!list`
List all currently monitored GitHub repositories and their corresponding Discord target channels.
*   **Example**: `!list`
