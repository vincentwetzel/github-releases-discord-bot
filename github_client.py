# github_client.py

from github import Github
import os

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
g = Github(GITHUB_TOKEN)

def get_latest_release(owner, repo_name):
    try:
        repo = g.get_repo(f"{owner}/{repo_name}")
        latest_release = repo.get_latest_release()
        return latest_release
    except Exception as e:
        print(f"Error getting latest release for {owner}/{repo_name}: {e}")
        return None
