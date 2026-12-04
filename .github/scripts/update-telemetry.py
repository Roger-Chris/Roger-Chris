"""Refresh the profile README with public GitHub activity."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from activity_cards import render_activity

OWNER = "Roger-Chris"
README = Path(__file__).resolve().parents[2] / "README.md"
START = "<!-- telemetry:start -->"
END = "<!-- telemetry:end -->"


def public_api(path, **params):
    query = urlencode(params)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{OWNER}-profile-telemetry"}
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(f"https://api.github.com/{path}?{query}", headers=headers)
    with urlopen(request, timeout=20) as result:
        return json.load(result)


def public_search_count(path, query):
    for page_size in (1, 2, 3):
        result = public_api(f"search/{path}", q=query, per_page=page_size)
        if not result["incomplete_results"]:
            return result["total_count"]
    raise RuntimeError(f"GitHub returned incomplete {path} search results")


def telemetry():
    repositories = []
    page = 1
    while True:
        batch = public_api(f"users/{OWNER}/repos", type="owner", per_page=100, page=page)
        repositories.extend(repo for repo in batch if not repo["private"])
        if len(batch) < 100:
            break
        page += 1

    languages = Counter(
        repo["language"] for repo in repositories
        if repo["language"] and not repo["fork"] and repo["name"].lower() != OWNER.lower()
    )
    leading_languages = sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:5]
    commits = public_search_count("commits", f"author:{OWNER} is:public")
    pull_requests = public_search_count("issues", f"author:{OWNER} is:pr is:public")
    first_day = (datetime.now(timezone.utc).date() - timedelta(days=59)).isoformat()
    recent_commits = public_search_count("commits", f"author:{OWNER} is:public author-date:>={first_day}")
    recent_pull_requests = public_search_count("issues", f"author:{OWNER} is:pr is:public created:>={first_day}")
    cards = render_activity(
        (("Repositories", len(repositories)), ("Indexed commits", commits), ("Pull requests", pull_requests)),
        leading_languages,
        (("Indexed commits", recent_commits), ("Pull requests opened", recent_pull_requests)),
    )
    return (
        f"{cards}\n\n"
        "_Refreshed weekly from public GitHub data. Commit search indexes public default branches. "
        "Language counts use each non-fork repository’s primary language._"
    )


def main():
    original = README.read_text(encoding="utf-8-sig")
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("Expected one telemetry block in README.md")
    before, _ = original.split(START, 1)
    _, after = original.split(END, 1)
    if original.index(START) > original.index(END):
        raise ValueError("Telemetry markers are out of order")

    updated = f"{before}{START}\n\n{telemetry()}\n\n{END}{after}"
    if updated != original or README.read_bytes().startswith(b"\xef\xbb\xbf"):
        README.write_text(updated, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
