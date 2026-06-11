# Agents Guide

This document serves as an architectural index and development guide for AI agents, sub-agents, and automated developer systems interacting with this repository.

---

## System Architecture

The repository is built around a lightweight event-driven design integrating the Discord Gateway API with the GitHub REST API.

```
+-------------+         (Periodically)         +---------------+
|  Discord    | <============================> |  GitHub API   |
|  Gateway    |       [github_client.py]       |  (PyGithub)   |
+-------------+                                +---------------+
       ^
       | (!add, !remove, !list)
       v
+-------------+
|   bot.py    | <---> [config.json]
+-------------+
```

### Module Breakdown

1.  **`bot.py`**
    *   **Entry Point**: Runs the primary `discord.ext.commands.Bot` instance.
    *   **State Management**: Loads and saves runtime configurations to `config.json`.
    *   **Discord Gateway Events**: Listens for connection initialization (`on_ready`).
    *   **Gateway Commands**: Implements administrative command interfaces: `!add`, `!remove`, and `!list`.
    *   **Scheduled Tasks**: Executes a periodic scheduler thread (`discord.ext.tasks.loop`) to fetch, check, and report on GitHub release status differences.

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
                    "channel_id": "integer (Discord Guild Text Channel Snowflakes ID)"
                }
            ]
        }
        ```

---

## Agent Instructions & Workflows

When implementing updates or maintaining this codebase, observe the following rules and design principles:

### 1. Maintain Intent Security
*   **Gateway Intents**: The bot relies on `discord.Intents.default()` and explicitly enables `intents.message_content = True` to parse the commands. Any command prefix or syntax modifications must remain aligned with these gateway intents.
*   **Authentication**: Never write secrets directly to source files. Always use `os.getenv()` with a fallback to avoid crashing when running tests or parsing configurations.

### 2. Configuration Management
*   Keep the configuration serialization thread-safe and crash-resilient. When writing modifications to `config.json`, utilize atomic-safe techniques if appropriate or ensure clean error traps so a write failure doesn't corrupt the configuration.
*   Maintain schema backward compatibility. If adding configuration features (e.g., custom check intervals per repo), set default values for legacy schema entries.

### 3. API Optimization
*   Avoid redundant GitHub API calls. The background checker runs periodically.
*   Avoid deep-indexing releases when checking. We only need the latest release object (`repo.get_latest_release()`).

### 4. Code Formatting and Standards
*   Rigorously adhere to **PEP 8** standards.
*   Use standard visual feedback on Discord (`discord.Embed`) to represent releases neatly. Ensure markdown truncation for exceptionally long release notes (`latest_release.body` can be up to 65,535 characters, but Discord embeds only support 4,096 characters in the description field. Ensure string slicing is handled safely if limits are exceeded).
