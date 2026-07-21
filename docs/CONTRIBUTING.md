# Contributing

We welcome contributions to the GitHub Releases Discord Bot! Please follow these guidelines to ensure a smooth development process.

## Local Setup

1.  Create and activate a virtual environment.
2.  Install dependencies with `pip install -r requirements.txt`.
3.  Copy `.env.example` to `.env` and fill in local credentials.
4.  Keep `.env` and runtime `config.json` files out of commits.
5.  Use `config.json.example` only as a reference for the runtime schema, not as a committed working file.

## Coding Standards

* Follow the PEP 8 style guide for Python code.
* Use clear and concise variable and function names.
* Add comments only where they clarify non-obvious behavior.
* Keep Discord command names, README examples, and architecture docs in sync.
* Document configuration-schema or command-behavior changes in the README and architecture guide.
* Preserve backward compatibility for existing `config.json` entries when changing the schema.
* Keep release-note text within Discord embed limits when updating notification formatting.
* Do not commit secrets, bot tokens, personal access tokens, logs, virtual environments, or generated Python caches.

## Manual Checks

Before opening a pull request, run through the relevant local checks:

```bash
python -m compileall github_releases_discord_bot.py github_client.py
```

For an authenticated manual smoke test, run `python github_releases_discord_bot.py` and stop the bot after confirming it starts, syncs commands, sends the owner startup DM, and creates or updates `config.json` as expected. Do not run that step in automated checks without valid credentials.

## Pull Requests

1.  Fork the repository.
2.  Create a new branch for your feature or bug fix.
3.  Commit your changes and push them to your fork.
4.  Open a pull request with a clear description of your changes and any manual testing performed.
