# Architecture Documentation

This document describes the high-level architecture, component designs, data flows, and error-handling strategies of the **GitHub Updates Bot**.

---

## 1. System Overview

The GitHub Updates Bot is a lightweight, asynchronous Python application designed to act as a bridge between the GitHub REST API and the Discord Gateway API. 

The bot operates on a hybrid event-driven and polling model:
*   **Event-Driven**: Captures Discord Gateway events for admin prefix commands (`!add`, `!remove`, `!list`).
*   **Periodic Polling**: Employs a background loop to regularly poll GitHub for repository updates, comparing results against an in-memory cache of previously seen releases to decide when to broadcast alerts.

---

## 2. Component Design

The application consists of three primary architectural components:

```
+-----------------------------------------------------------+
|                        Application                        |
|                                                           |
|  +------------------+             +--------------------+  |
|  |  bot.py          | ----------> |  github_client.py  |  |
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

### A. Discord Command Handler (`bot.py`)
*   **Technology**: `discord.py` (Asynchronous wrapper around the Discord Gateway).
*   **Responsibility**: Coordinates connection handshakes, processes guild messages matching command prefixes, and handles formatted rich text formatting (`discord.Embed`).
*   **Scheduler Thread**: Utilizes `discord.ext.tasks` to trigger background release audits on an asynchronous sleep interval (default: 1 hour).

### B. GitHub REST client (`github_client.py`)
*   **Technology**: `PyGithub` (Object-oriented wrapper around the GitHub REST API v3).
*   **Responsibility**: Instantiates the REST connection using a GitHub Personal Access Token (PAT) and queries target repositories for the single latest release.

### C. Persistent Configuration Store (`config.json`)
*   **Technology**: Flat JSON File.
*   **Responsibility**: Serves as the database. It stores an array of configuration records mapping repositories to Discord Channel Snowflakes. 

---

## 3. Data Flows

### A. Command Mapping Flow (Adding a Repository)
When a server moderator adds a repository to be tracked:

```
[User] --( !add python/cpython #general )--> [Discord Gateway]
                                                     |
                                                     v
                                             [bot.py (Command)]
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

### B. Update Polling Loop Flow (Hourly Routine)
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
         |         [Check tag_name against cache]
         |                       |
         +-----------------------+---> [Is tag_name new/different?]
                                                   |
                                                   +---> YES: [Construct Discord Embed]
                                                   |     [Post to configured Channel ID]
                                                   |     [Update local release cache]
                                                   |
                                                   +---> NO:  [Skip repository / No-op]
```

---

## 4. Resilience & Error Mitigation

To ensure high availability and prevent bot crashes, several safety mechanisms are built into the data pipelines:

### A. API Failure Tolerance
*   **GitHub Downtime/404**: `github_client.py` wraps network-bound transactions in `try-except` blocks. If a repository is renamed, deleted, or GitHub experiences downtime, the client logs the failure to standard error output and returns `None`, allowing the background scheduler loop to continue audit passes for other repositories.
*   **Discord Channel Permissions**: If a target channel has been archived, deleted, or the bot’s text permissions were revoked, the message-sending routine catches exceptions gracefully rather than crashing the background thread.

### B. Payload Validation
*   Input checking validates command arguments. Users attempting to register invalid formats (e.g., `pythoncpython` instead of `python/cpython`) are notified immediately with helpful instructions, preventing corrupted entries from entering the database `config.json`.

---

## 5. Future Scalability Roadmaps

When transitioning this prototype into a production service supporting hundreds of guilds and repositories, the following upgrades are recommended:

1.  **Stateful Database**: Replace the file-based `config.json` with an ACID-compliant database (such as SQLite or PostgreSQL) combined with an ORM (like SQLAlchemy) to eliminate risk of race conditions during concurrent admin command execution.
2.  **Slash Commands**: Refactor bot prefix parsing (`!add`) to modern Application Commands (Slash Commands) to improve user discoverability, security, and native permission control interfaces.
3.  **Webhook Integration**: For high-scale operations, replace polling with GitHub Webhooks (requires hosting a public web service/receiver). This changes the update mechanism from a pull-based model to a real-time push-based model, reducing GitHub API footprint to near zero.
