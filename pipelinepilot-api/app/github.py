import httpx

from app.config import settings


def make_client() -> httpx.Client:
    if not settings.github_token:
        raise RuntimeError("GITHUB_TOKEN is not set in .env")
    return httpx.Client(
        base_url="https://api.github.com",
        headers={
            "Authorization": f"Bearer {settings.github_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        timeout=30,
        follow_redirects=True,
    )
