# github_client.py

from github import Github
import os


class GitHubClient:
    """Small, fault-tolerant wrapper around the GitHub API."""

    def __init__(self, token=None):
        self.github = Github(token)

    def get_latest_release(self, owner, repo_name):
        try:
            repo = self.github.get_repo(f"{owner}/{repo_name}")
            return repo.get_latest_release()
        except Exception as exc:
            # The polling loop must continue when one repository is invalid or
            # GitHub is temporarily unavailable.
            import logging

            logging.getLogger(__name__).exception(
                "Error getting latest release for %s/%s", owner, repo_name
            )
            return None

    def get_latest_release_asset_counts(self, owner, repo_name):
        """Return the latest release tag and its asset download counts."""
        try:
            repo = self.github.get_repo(f"{owner}/{repo_name}")
            release = repo.get_latest_release()
            return {
                "tag": release.tag_name,
                "assets": [
                    {
                        "id": asset.id,
                        "name": asset.name,
                        "download_count": asset.download_count,
                    }
                    for asset in release.get_assets()
                ],
            }
        except Exception:
            import logging

            logging.getLogger(__name__).exception(
                "Error getting latest release asset counts for %s/%s",
                owner,
                repo_name,
            )
            return None
