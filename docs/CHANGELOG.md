# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Changed

* Persist the last announced release tag in each repository configuration record so release notifications are not repeated after a restart.
* Updated setup, architecture, and contribution documentation to match the slash-command workflow and current configuration schema.

## [0.1.0] - 2026-06-11

### Added

* Initial project setup.
* Discord slash commands for adding, removing, listing, and showing help for monitored repositories.
* Periodic GitHub release polling with Discord embed notifications.
* Local JSON configuration example and environment variable template.
* Start and stop helper scripts for Windows and Unix-like shells.
* Project documentation, contribution guide, license, and agent guide.
