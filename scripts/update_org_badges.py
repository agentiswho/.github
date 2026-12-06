#!/usr/bin/env python3
"""Generate GitHub profile badges from paginated public repository data."""

import argparse
import html
import json
from pathlib import Path


BADGES = {
    "repositories": ("Public repos", "#0969da"),
    "stars": ("Total stars", "#996800"),
    "forks": ("Total forks", "#8250df"),
}


def badge(label: str, value: str, color: str) -> str:
    left = max(50, len(label) * 7 + 12)
    right = max(25, len(value) * 7 + 12)
    total = left + right
    label, value = html.escape(label), html.escape(value)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="20" viewBox="0 0 {total} 20" role="img" aria-label="{label}: {value}">
  <title>{label}: {value}</title>
  <rect width="{left}" height="20" fill="#555"/>
  <rect x="{left}" width="{right}" height="20" fill="{color}"/>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11">
    <text x="{left / 2}" y="14">{label}</text>
    <text x="{left + right / 2}" y="14">{value}</text>
  </g>
</svg>\n'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_file", nargs="?", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("profile/assets"))
    parser.add_argument("--initialize", action="store_true", help="Create pending badges before the first successful refresh.")
    args = parser.parse_args()

    if args.initialize:
        values = {key: "pending" for key in BADGES}
    else:
        if args.json_file is None:
            parser.error("json_file is required unless --initialize is used")
        pages = json.loads(args.json_file.read_text(encoding="utf-8"))
        if not isinstance(pages, list) or not all(isinstance(page, list) for page in pages):
            raise ValueError("Expected an array of paginated repository arrays from gh api --slurp")
        repos = {}
        for page in pages:
            for repo in page:
                if not isinstance(repo, dict) or type(repo.get("id")) is not int:
                    raise ValueError("Invalid repository in API response")
                if repo.get("private") is not False:
                    raise ValueError("Expected only public repositories")
                for field in ("stargazers_count", "forks_count"):
                    if type(repo.get(field)) is not int or repo[field] < 0:
                        raise ValueError(f"Invalid {field} in API response")
                repos[repo["id"]] = repo
        values = {
            "repositories": f"{len(repos):,}",
            "stars": f"{sum(repo['stargazers_count'] for repo in repos.values()):,}",
            "forks": f"{sum(repo['forks_count'] for repo in repos.values()):,}",
        }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for key, (label, color) in BADGES.items():
        (args.output_dir / f"{key}.svg").write_text(badge(label, values[key], color), encoding="utf-8")


if __name__ == "__main__":
    main()
