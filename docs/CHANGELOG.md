# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added

* Optional latest-release asset download monitoring with configurable notification channels and persisted per-asset baselines.
* Documented download monitoring options, scheduling, baseline behavior, and the `config.json` schema.
* Restart the bot automatically after a successful `update` pull.

### Changed

* Changed the default release asset download-count polling interval from six hours to one hour.
* Added midnight log rotation with 14 daily archives retained to prevent `bot.log` from growing indefinitely.
* Prevented duplicate background log entries when the launcher redirects stdout to `bot.log`.
* Standardized deployment on Ubuntu with repository-local virtual environments and location-independent start/stop/update scripts.
* Removed Windows launchers and eliminated the unsafe fallback that could silently run the bot with system Python.
* Persist the last announced release tag in each repository configuration record so release notifications are not repeated after a restart.
* Updated the README, architecture guide, and contribution guide to match the current slash-command workflow, startup DM behavior, config schema, and embed handling.
* Documented the current polling behavior, including the small randomized delay before each release check.
* Clarified that release notifications are delivered as Discord embeds and that release notes are truncated to fit Discord limits.

## [0.1.0] - 2026-06-11

### Added

* Initial project setup.
* Discord slash commands for adding, removing, listing, and showing help for monitored repositories.
* Periodic GitHub release polling with Discord embed notifications.
* Local JSON configuration example and environment variable template.
* Start and stop helper scripts for Ubuntu/Linux.
* Project documentation, contribution guide, license, and agent guide.
