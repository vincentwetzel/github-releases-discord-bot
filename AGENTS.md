# Agents Guide

This document serves as an architectural index and development guide for AI agents, sub-agents, and automated developer systems interacting with this repository.

---
## Documentation

For more detailed information, please refer to the following documents:

- [**Architecture Guide**](docs/ARCHITECTURE.md): A deep dive into the system architecture, component design, data flows, and error handling.
- [**Contribution Guidelines**](docs/CONTRIBUTING.md): Instructions and best practices for contributing to this project.
- [**Changelog**](docs/CHANGELOG.md): A complete history of all project versions and their respective changes.

---

## System Architecture

The repository is built around a lightweight event-driven design integrating the Discord Gateway API with the GitHub REST API.

```
+-------------+         (Periodically)         +---------------+
|  Discord    | <============================> |  GitHub API   |
|  Gateway    |       [github_client.py]       |  (PyGithub)   |
+-------------+                                +---------------+
       ^
       | (/gh_add, /gh_remove, /gh_list, /gh_help)
       v
+-------------+
|   github_releases_discord_bot.py | <---> [config.json]
+-------------+
```

### Module Breakdown

1.  **`github_releases_discord_bot.py`**
    *   **Entry Point**: Runs the primary `discord.ext.commands.Bot` instance.
    *   **State Management**: Loads and saves repository settings, the last announced release tag, and (when enabled) latest-release asset download baselines to `config.json`.
    *   **Discord Gateway Events**: Listens for connection initialization (`on_ready`).
    *   **Gateway Commands**: Implements administrative command interfaces: `/gh_add`, `/gh_remove`, `/gh_list`, and `/gh_help`.
    *   **Scheduled Tasks**: Checks for new releases every 15 minutes by default and persists `last_release_tag` to avoid repeat announcements. Enabled download monitoring checks latest-release asset counts hourly by default; both intervals are configurable through environment variables.

2.  **`github_client.py`**
    *   **Wrapper Client**: Isolates interactions with the GitHub REST API using `PyGithub`.
    *   **Error Handling**: Catches connection failures, invalid repository names, or rate limit exceptions gracefully, returning `None`.

3.  **`config.json`**
    *   **Data Store**: Holds a JSON object describing mapped repositories.
    *   **Schema**:
        ```json
        {
            "repositories": [
                {
                    "owner": "string (GitHub user/organization)",
                    "name": "string (GitHub repository name)",
                    "channel_id": "integer (Discord Guild Text Channel Snowflakes ID)",
                    "last_release_tag": "string (optional; last announced release tag)",
                    "monitor_downloads": "boolean (optional; defaults to false for legacy entries)",
                    "download_channel_id": "integer (optional; defaults to channel_id)",
                    "download_counts": "object (optional; latest-release asset download baseline)"
                }
            ]
        }
        ```

---

## Agent Instructions & Workflows

When implementing updates or maintaining this codebase, observe the following rules and design principles:

### 1. Maintain Intent Security
*   **Gateway Intents**: The bot relies on `discord.Intents.default()` and explicitly enables `intents.message_content = True`. Any command syntax modifications must remain aligned with configured gateway intents and Discord application command behavior.
*   **Authentication**: Never write secrets directly to source files. Always use `os.getenv()` with a fallback where appropriate to avoid crashing during tests or configuration parsing.

### 2. Configuration Management
*   Keep the configuration serialization thread-safe and crash-resilient. When writing modifications to `config.json`, utilize atomic-safe techniques if appropriate or ensure clean error traps so a write failure doesn't corrupt the configuration.
*   Maintain schema backward compatibility. If adding configuration features (e.g., custom check intervals per repo), set default values for legacy schema entries.

### 3. API Optimization
*   Avoid redundant GitHub API calls. The background checker runs periodically.
*   Avoid deep-indexing releases when checking. We only need the latest release object (`repo.get_latest_release()`).

### 4. Ubuntu Deployment
*   The canonical deployment directory is `~/github-releases-discord-bot`.
*   This bot uses its repository-local `.venv`; do not silently fall back to the system Python interpreter.
*   Each bot deployed to the VM should have its own virtual environment.
*   Use `start_bot.sh`, `stop_bot.sh`, or `update` to manage this bot on GCP Ubuntu. All scripts resolve paths relative to their own location; `update` restarts the bot after a successful fast-forward pull.
*   `start_bot.sh` records the process in `bot.pid` and writes output to `bot.log`. It may use an explicitly configured absolute `PYTHON_BIN` when a deliberately external virtual environment is required.

### 5. Code Formatting and Standards
*   Rigorously adhere to **PEP 8** standards.
*   Use standard visual feedback on Discord (`discord.Embed`) to represent releases neatly. Ensure markdown truncation for exceptionally long release notes (`latest_release.body` can be up to 65,535 characters, but Discord embeds only support 4,096 characters in the description field. Ensure string slicing is handled safely if limits are exceeded).
