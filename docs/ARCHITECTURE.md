# Architecture Documentation

This document describes the high-level architecture, component designs, data flows, and error-handling strategies of the **GitHub Releases Discord Bot**.

---

## 1. System Overview

The GitHub Releases Discord Bot is a lightweight, asynchronous Python application designed to act as a bridge between the GitHub REST API and the Discord Gateway API.

The bot operates on a hybrid event-driven and polling model:

* **Event-driven commands**: Registers Discord application commands (`/gh_add`, `/gh_remove`, `/gh_list`, and `/gh_help`) for repository administration.
* **Periodic polling**: Runs a background loop to poll GitHub for the latest release of each configured repository, comparing results against the persisted `last_release_tag` before broadcasting alerts. Repositories with download monitoring enabled also poll assets in their latest release hourly by default.

---

## 2. Component Design

The application consists of three primary architectural components:

```
+-----------------------------------------------------------+
|                        Application                        |
|                                                           |
|  +------------------+             +--------------------+  |
|  |  github_releases_discord_bot.py | -----> |  github_client.py  |  |
|  |  (Discord.py     |             |  (PyGithub Client) |  |
|  |   Core & Task)   |             +--------------------+  |
|  +------------------+                       |             |
|        |                                    |             |
|        v (Reads/Writes)                     v             |
|  +------------------+             +--------------------+  |
|  |  config.json     |             |  GitHub API        |  |
|  |  (Local Storage) |             |  (External REST)   |  |
|  +------------------+             +--------------------+  |
+-----------------------------------------------------------+
```

### A. Discord Command Handler (`github_releases_discord_bot.py`)
* **Technology**: `discord.py` asynchronous wrapper around the Discord Gateway.
* **Responsibility**: Coordinates connection handshakes, synchronizes slash commands, manages startup owner DMs, and formats release notifications with `discord.Embed`.
* **Scheduler**: Uses `discord.ext.tasks` to trigger release checks on an asynchronous interval configured by `UPDATE_INTERVAL_MINUTES` (default: 15 minutes), with a small randomized delay before each pass. Enabled download monitoring checks asset counts at the interval configured by `DOWNLOAD_CHECK_INTERVAL_HOURS` (default: 1 hour) on the same scheduler.

### B. GitHub REST client (`github_client.py`)
* **Technology**: `PyGithub`, an object-oriented wrapper around the GitHub REST API v3.
* **Responsibility**: Instantiates the REST connection using a GitHub Personal Access Token and queries target repositories for the single latest release and its asset counts.

### C. Persistent Configuration Store (`config.json`)
* **Technology**: Flat JSON file.
* **Responsibility**: Serves as the local runtime data store. It stores configuration records that map repositories to Discord channel snowflake IDs and retain the last announced release tag across restarts.

Each repository record has this shape:

```json
{
    "owner": "string",
    "name": "string",
    "channel_id": 123456789012345678,
    "last_release_tag": "string (optional)",
    "monitor_downloads": "boolean (optional; defaults to false for legacy records)",
    "download_channel_id": "integer (optional; defaults to channel_id)",
    "download_last_checked_at": "ISO 8601 timestamp (optional; runtime state)",
    "download_retry_after": "ISO 8601 timestamp (optional; runtime retry state)",
    "download_backoff_minutes": "integer (optional; runtime retry state)",
    "download_counts": {
        "tag": "latest release tag",
        "assets": {
            "asset ID": {"name": "asset name", "count": 0}
        }
    }
}
```

`last_release_tag` is optional for backward compatibility with existing configuration files. It is added when the first release check discovers a release.

New `/gh_add` registrations enable `monitor_downloads` by default and can select a separate `download_channel`. Legacy entries remain release-only unless this option is enabled. Download baselines are keyed by latest release tag and asset ID, so asset replacements start silently. A new release also starts with a silent baseline; decreases reset the baseline without generating a message. GitHub API failures use a persisted retry delay that grows to a six-hour maximum.

Release checks run every 15 minutes by default, while download counts are checked
hourly by default. `UPDATE_INTERVAL_MINUTES` and
`DOWNLOAD_CHECK_INTERVAL_HOURS` configure these intervals independently; both
checks run through the same scheduler.

The current write path uses a temporary file and `os.replace(...)` so configuration updates are written atomically on platforms that support it.

### D. Ubuntu Runtime and Process Management

The canonical GCP deployment path is `~/github-releases-discord-bot`. The bot is
run with the repository-local `.venv/bin/python`, which keeps its dependencies
isolated from other Python bots on the same VM. The virtual environment is
ignored by Git and must be created independently on each host.

`start_bot.sh`, `stop_bot.sh`, and `update` are the supported Ubuntu
management scripts. They resolve all paths relative to the repository, so they
can be called from any working directory. The start script records the bot PID
in `bot.pid` and appends output to `bot.log`. It manages only the PID recorded
by this repository and will not search for or terminate unrelated Python
processes. The update script requires a clean working tree, performs a
fast-forward-only update from `origin/master`, and restarts the bot with
`start_bot.sh` after a successful update.

The start script requires `.venv/bin/python` unless the operator explicitly
sets `PYTHON_BIN` to an executable Python interpreter. This prevents an
accidental launch with the VM's system Python and makes the runtime dependency
set unambiguous.

---

## 3. Data Flows

### A. Command Mapping Flow (Adding a Repository)
When a server moderator adds a repository to be tracked:

```
[User] --( /gh_add python/cpython #general )--> [Discord Gateway]
                                                     |
                                                     v
                                      [github_releases_discord_bot.py (Command)]
                                                     |
                                                     +---> [Parse Arguments & Resolve Channel]
                                                     |
                                                     +---> [Append Record to In-Memory Config]
                                                     |
                                                     v
                                             [config.json (Write)]
                                                     |
                                                     v
[User] <----( "Added python/cpython..." )------------+
```

### B. Update Polling Loop Flow (Periodic Routine)
The background loop wakes up periodically and executes the following sequence:

```
[Scheduler Wakes Up]
         |
         v
[For Repo in config.json]
         |
         +-----> [Fetch Latest Release via github_client.py]
         |                       |
         |                       v
         |            (GitHub API REST Call)
         |                       |
         |         [Check tag_name against persisted last_release_tag]
         |                       |
        +-----------------------+---> [Is tag_name new/different?]
                                                   |
                                                   +---> YES: [Construct Discord Embed]
                                                   |     [Post to configured Channel ID]
                                                   |     [Persist last_release_tag]
                                                   |
                                                   +---> NO:  [Skip repository / No-op]

[When download check is due and enabled]
         |
         +-----> [Fetch assets for latest release]
         |        [Compare counts by asset ID with config.json]
         |        [Post increases to download channel]
         |        [Persist latest-release baseline]
```

---

## 4. Resilience & Error Mitigation

To ensure high availability and prevent bot crashes, several safety mechanisms are built into the data pipelines:

### A. API Failure Tolerance
* **GitHub downtime or missing repositories**: `github_client.py` wraps network-bound transactions in `try-except` blocks. If a repository is renamed, deleted, or GitHub experiences downtime, the client logs the failure and returns `None`, allowing the background scheduler loop to continue audit passes for other repositories.
* **Oversized release notes**: Release bodies are truncated before being placed in a Discord embed description, keeping messages within Discord's embed limits.
* **Discord channel lookup**: If a configured channel cannot be resolved, the release notification is skipped for that pass.

### B. Payload Validation
* Input checking validates command arguments. Users attempting to register invalid formats, such as `pythoncpython` instead of `python/cpython`, are notified immediately with helpful instructions, preventing corrupted entries from entering `config.json`.

---

## 6. Implementation Notes

* The bot loads `.env` values from the repository root when present, allowing local development without an additional dependency.
* Runtime deployment targets Ubuntu/GCP using `~/github-releases-discord-bot` and a bot-specific `.venv`.
* Logging uses a midnight-rotating `bot.log` with 14 daily archives retained. Console logging is enabled only for interactive foreground runs so background launcher output is not duplicated.
* Application commands are synchronized on the Discord `on_ready` event before the release polling loop starts.
* `github_client.py` returns only the latest release object, which avoids unnecessary deep traversal of release history.
* Release embeds use the release title or tag as the title, the release URL as the link, and the author login in the footer when available.

---

## 5. Future Scalability Roadmaps

When transitioning this prototype into a production service supporting hundreds of guilds and repositories, the following upgrades are recommended:

1.  **Stateful Database**: Replace the file-based `config.json` with an ACID-compliant database (such as SQLite or PostgreSQL) combined with an ORM (like SQLAlchemy) to eliminate risk of race conditions during concurrent admin command execution.
2.  **Permission Controls**: Add owner-only or role-based checks to repository administration commands.
3.  **Webhook Integration**: For high-scale operations, replace polling with GitHub Webhooks, which require hosting a public web service or receiver. This changes the update mechanism from pull-based polling to real-time push delivery, reducing GitHub API usage to near zero.
