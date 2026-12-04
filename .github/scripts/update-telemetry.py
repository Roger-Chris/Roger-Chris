"""Refresh the profile README with public GitHub activity."""
from collections import Counter
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "Roger-Chris"
README = Path(__file__).resolve().parents[2] / "README.md"
START = "<!-- telemetry:start -->"
END = "<!-- telemetry:end -->"


def public_api(path, **params):
    query = urlencode(params)
    request = Request(f"https://api.github.com/{path}?{query}", headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-profile-telemetry",
    })
    # Anonymous requests keep these counts independent of the caller's repository access.
    with urlopen(request, timeout=20) as result:
        return json.load(result)


def public_search_count(path, query):
    result = public_api(f"search/{path}", q=query, per_page=1)
    if result["incomplete_results"]:
        raise RuntimeError(f"GitHub returned incomplete {path} search results")
    return result["total_count"]


def telemetry():
    repositories = []
    page = 1
    while True:
        batch = public_api(f"users/{OWNER}/repos", type="owner", per_page=100, page=page)
        repositories.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    languages = Counter(
        repo["language"] for repo in repositories
        if repo["language"] and not repo["fork"] and repo["name"].lower() != OWNER.lower()
    )
    leading_languages = " · ".join(
        f"{language} ({count})"
        for language, count in sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:5]
    ) or "No languages reported yet"
    commits = public_search_count("commits", f"author:{OWNER} is:public")
    pull_requests = public_search_count("issues", f"author:{OWNER} is:pr is:public")
    return (
        f"**{len(repositories)}** public repositories · **{commits:,}** indexed public commits "
        f"· **{pull_requests:,}** public pull requests\n\n"
        f"**Leading languages by repository** · {leading_languages}\n\n"
        "_Refreshed weekly from public GitHub data. Commit search indexes default branches. "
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
