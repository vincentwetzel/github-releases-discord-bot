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
