#!/usr/bin/env python3
"""Generate dark_mode.svg and light_mode.svg for the GuacamoleGH profile README."""

from __future__ import annotations

import html
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USER = "GuacamoleGH"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
ROOT = Path(__file__).resolve().parent

# ------------------------- PROFILE DATA -------------------------
# These are based on the information and public repositories currently
# associated with GuacamoleGH. Change the values here whenever your setup
# or interests change. Statistics between braces are filled in automatically.
PROFILE = [
    ("title", "guacamole@github"),
    ("kv", "OS", "Windows 11 (Desktop) / Ubuntu Server 24.04.5 LTS"),
    ("kv", "Server", "Topton NAS · AMD Ryzen 9 7940HS ES / 7840HS ES"),
    ("kv", "Desktop", "Ryzen 5 7600 · Radeon RX 9060 XT 16 GB"),
    ("kv", "Uni", "Computer Engineering · Universidad de Málaga (UMA)"),
    ("kv", "IDE", "Visual Studio Code"),
    ("blank",),
    ("kv", "Languages.Programming", "C++, Java, Python, JS/TS, Kotlin, Rust, C#"),
    ("kv", "Languages.Web/Data", "HTML, CSS, SQL, JSON, YAML"),
    ("kv", "Languages.Real", "Spanish, English"),
    ("blank",),
    ("kv", "Interests.Software", "Self-hosting, Homelab, Linux, OSINT/GEOINT"),
    ("kv", "Interests.Hardware", "PC building, Gaming"),
    ("blank",),
    ("title", "Projects"),
    ("kv", "Atlas", "Personal media & gaming hub · Next.js · PostgreSQL"),
    ("kv", "Tachyon", "Android OBD-II automotive telemetry · Kotlin"),
    ("kv", "Tachyon Studio", "Desktop telemetry & video overlays · Tauri/Rust"),
    ("kv", "Mantenimiento Coche", "LubeLogger-based vehicle maintenance tracker"),
    ("kv", "Guacamole Hub", "Self-hosted services dashboard"),
    ("kv", "HyperX Battery Tray", "Windows tray battery indicator · Cloud III S · Rust"),
    ("kv", "StreamDeck Battery", "Stream Deck plugin · HyperX battery level"),
    ("blank",),
    ("title", "Contact"),
    ("kv", "Email", "josetxikifdez@gmail.com"),
    ("kv", "GitHub", "github.com/GuacamoleGH"),
    ("kv", "Website", "guacamolegh.es"),
    ("blank",),
    ("title", "GitHub Stats"),
    ("kv", "Public repos", "{repos} | Stars: {stars}"),
    ("kv", "Commits", "{commits} | Followers: {followers}"),
]

# Minimum text-column width in characters. The generated SVG expands further
# automatically when a profile value is longer than this.
COLS = 72
ART_FS = 8
ART_FS_MAX = 14

THEMES = {
    "dark_mode": {
        "bg": "#161b22", "title": "#c9d1d9", "key": "#ffa657",
        "dots": "#616e7f", "val": "#a5d6ff", "art": "#c9d1d9",
    },
    "light_mode": {
        "bg": "#f6f8fa", "title": "#24292f", "key": "#953800",
        "dots": "#8c959f", "val": "#0a3069", "art": "#24292f",
    },
}


def gql(query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run a GitHub GraphQL query and return its data object."""
    if not TOKEN:
        raise RuntimeError(
            "No GitHub token found. Set GH_TOKEN (recommended) or GITHUB_TOKEN."
        )

    payload = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "GuacamoleGH-profile-svg-generator",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API returned HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not connect to GitHub: {exc.reason}") from exc

    if result.get("errors"):
        messages = "; ".join(error.get("message", str(error)) for error in result["errors"])
        raise RuntimeError(f"GitHub GraphQL error: {messages}")
    if not result.get("data"):
        raise RuntimeError("GitHub returned an empty GraphQL response.")
    return result["data"]


def fetch_stats() -> dict[str, str]:
    """Fetch public repository count, stars, contribution commits and followers."""
    empty = {"repos": "N/A", "stars": "N/A", "commits": "N/A", "followers": "N/A"}

    try:
        query = """
        query($login: String!, $cursor: String) {
          user(login: $login) {
            createdAt
            followers { totalCount }
            repositories(
              first: 100,
              after: $cursor,
              ownerAffiliations: [OWNER],
              privacy: PUBLIC
            ) {
              totalCount
              nodes {
                isFork
                stargazers { totalCount }
              }
              pageInfo { endCursor hasNextPage }
            }
          }
        }
        """

        # Paginate all public repositories. The totalCount alone is not enough
        # to calculate stars, because stars must be summed over every page.
        cursor = None
        repos_total = 0
        stars_total = 0
        followers = 0
        first_page = True

        while True:
            user = gql(query, {"login": USER, "cursor": cursor}).get("user")
            if user is None:
                raise RuntimeError(f"GitHub user '{USER}' was not found.")

            repositories = user["repositories"]
            if first_page:
                repos_total = int(repositories["totalCount"])
                followers = int(user["followers"]["totalCount"])
                created_at = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
                first_page = False

            for repo in repositories["nodes"]:
                # Count stars on original repositories, not forks of projects
                # maintained by someone else.
                if not repo["isFork"]:
                    stars_total += int(repo["stargazers"]["totalCount"])

            page_info = repositories["pageInfo"]
            if not page_info["hasNextPage"]:
                break
            cursor = page_info["endCursor"]

        # Sum GitHub's commit-contribution counts from account creation to now.
        # restrictedContributionsCount is intentionally NOT added: it counts
        # all restricted contribution types, not just commits.
        now = datetime.now(timezone.utc)
        commits_total = 0
        contribution_query = """
        query($login: String!, $from: DateTime!, $to: DateTime!) {
          user(login: $login) {
            contributionsCollection(from: $from, to: $to) {
              totalCommitContributions
            }
          }
        }
        """

        for year in range(created_at.year, now.year + 1):
            start = max(created_at, datetime(year, 1, 1, tzinfo=timezone.utc))
            end = min(now, datetime(year + 1, 1, 1, tzinfo=timezone.utc))
            if start >= end:
                continue
            contribution_data = gql(
                contribution_query,
                {
                    "login": USER,
                    "from": start.isoformat(timespec="seconds").replace("+00:00", "Z"),
                    "to": end.isoformat(timespec="seconds").replace("+00:00", "Z"),
                },
            )["user"]["contributionsCollection"]
            commits_total += int(contribution_data["totalCommitContributions"])

        return {
            "repos": f"{repos_total:,}",
            "stars": f"{stars_total:,}",
            "commits": f"{commits_total:,}",
            "followers": f"{followers:,}",
        }

    except Exception as exc:
        print(f"Warning: could not retrieve GitHub statistics: {exc}")
        return empty


def rendered_text(row: tuple, stats: dict[str, str]) -> str:
    """Return the plain-text version of a profile row for width measurement."""
    if row[0] == "title":
        title = row[1]
        return title + " " + "-" * max(COLS - len(title) - 1, 2)
    if row[0] == "kv":
        key = row[1]
        value = row[2].format(**stats)
        dots = "." * max(COLS - len(key) - len(value) - 2, 2)
        return f"{key} {dots} {value}"
    return ""


def build_svg(theme: str, art: list[str], stats: dict[str, str]) -> str:
    """Build one themed SVG using the optional ASCII art on the left."""
    palette = THEMES[theme]
    font_size = 14
    line_height = 20
    profile_height = (len(PROFILE) - 1) * line_height + font_size
    # La foto se escala para ocupar todo el alto del bloque de texto
    art_fs = min(max(profile_height / (max(len(art), 1) * 1.2), ART_FS), ART_FS_MAX)
    art_cw = art_fs * 0.6
    art_lh = art_fs * 1.2
    font_size = 14
    char_width = font_size * 0.6
    line_height = 20
    pad = 20
    gap = 30

    art_width = max((len(line) for line in art), default=0) * art_cw
    info_x = pad + art_width + (gap if art else 0)
    max_chars = max(COLS, *(len(rendered_text(row, stats)) for row in PROFILE))
    width = info_x + max_chars * char_width + pad

    art_height = len(art) * art_lh
    profile_height = (len(PROFILE) - 1) * line_height + font_size
    height = max(art_height, profile_height) + 2 * pad + 10

    output = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}px" '
        f'height="{height:.0f}px" viewBox="0 0 {width:.0f} {height:.0f}">',
        "<style>"
        'text{font-family:ui-monospace,SFMono-Regular,Consolas,"DejaVu Sans Mono",monospace;white-space:pre}'
        f'.a{{fill:{palette["art"]};font-size:{art_fs}px}}'
        f'.f{{font-size:{font_size}px}}'
        f'.t{{fill:{palette["title"]}}}'
        f'.k{{fill:{palette["key"]}}}'
        f'.d{{fill:{palette["dots"]}}}'
        f'.v{{fill:{palette["val"]}}}'
        "</style>",
        f'<rect width="100%" height="100%" rx="12" fill="{palette["bg"]}"/>',
    ]

    for index, line in enumerate(art):
        y = pad + 10 + index * art_lh
        output.append(
            f'<text class="a" x="{pad}" y="{y:.1f}" xml:space="preserve">'
            f"{html.escape(line)}</text>"
        )

    for index, row in enumerate(PROFILE):
        y = pad + font_size + index * line_height
        if row[0] == "title":
            title = row[1]
            text = title + " " + "-" * max(COLS - len(title) - 1, 2)
            output.append(
                f'<text class="f t" x="{info_x:.1f}" y="{y:.1f}" xml:space="preserve">'
                f"{html.escape(text)}</text>"
            )
        elif row[0] == "kv":
            key = row[1]
            value = row[2].format(**stats)
            dots = "." * max(COLS - len(key) - len(value) - 2, 2)
            output.append(
                f'<text class="f" x="{info_x:.1f}" y="{y:.1f}" xml:space="preserve">'
                f'<tspan class="k">{html.escape(key)}</tspan>'
                f'<tspan class="d"> {dots} </tspan>'
                f'<tspan class="v">{html.escape(value)}</tspan></text>'
            )

    output.append("</svg>")
    return "\n".join(output)


def load_ascii_art(mode: str) -> list[str]:
    """Load ascii_dark.txt / ascii_light.txt, falling back to ascii.txt."""
    candidates = [ROOT / f"ascii_{mode}.txt", ROOT / "ascii.txt"]
    art_file = next((path for path in candidates if path.exists()), None)
    if art_file is None:
        return []
    return art_file.read_text(encoding="utf-8").rstrip("\n").splitlines()


def main() -> None:
    stats = fetch_stats()
    for theme in THEMES:
        mode = theme.removesuffix("_mode")
        art = load_ascii_art(mode)
        destination = ROOT / f"{theme}.svg"
        destination.write_text(build_svg(theme, art, stats), encoding="utf-8")
        print(f"Generated {destination.name}")


if __name__ == "__main__":
    main()
