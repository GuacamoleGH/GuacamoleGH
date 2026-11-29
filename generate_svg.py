#!/usr/bin/env python3
"""Genera dark_mode.svg y light_mode.svg (estilo neofetch) para el README del perfil."""
import os, json, html, urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = "GuacamoleGH"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
ROOT = Path(__file__).parent

# ------------------------- EDITA ESTO -------------------------
# Tipos: ("title", texto) | ("kv", clave, valor) | ("blank",)
# En los valores puedes usar {repos} {stars} {commits} {followers}
PROFILE = [
    ("title", "guacamolegh"),
    ("kv", "OS", "Windows 11"),
    ("kv", "Host", "suministrosdelsol.com"),
    ("kv", "Uni", "Universidad de Malaga (UMA)"),
    ("kv", "IDE", "VS Code"),
    ("blank",),
    ("kv", "Languages.Programming", "Python, JavaScript"),
    ("kv", "Languages.Real", "Spanish, English"),
    ("blank",),
    ("kv", "Hobbies.Software", "Self-hosting, Homelab"),
    ("kv", "Hobbies.Hardware", "PC building, Motorsport"),
    ("blank",),
    ("title", "Contact"),
    ("kv", "Email", "tu@email.com"),
    ("kv", "GitHub", "GuacamoleGH"),
    ("blank",),
    ("title", "GitHub Stats"),
    ("kv", "Repos", "{repos} | Stars: {stars}"),
    ("kv", "Commits", "{commits} | Followers: {followers}"),
]
ART_FS = 8  # tamano de letra del arte (menor = mas detalle en el mismo ancho)
COLS = 60  # ancho de la columna de texto (caracteres)
# --------------------------------------------------------------

THEMES = {
    "dark_mode":  dict(bg="#161b22", title="#c9d1d9", key="#ffa657", dots="#616e7f", val="#a5d6ff", art="#c9d1d9"),
    "light_mode": dict(bg="#f6f8fa", title="#24292f", key="#953800", dots="#8c959f", val="#0a3069", art="#24292f"),
}


def gql(query, variables=None):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def fetch_stats():
    try:
        u = gql("""query($u:String!){user(login:$u){createdAt followers{totalCount}
          repositories(ownerAffiliations:OWNER,first:100){totalCount nodes{stargazerCount}}}}""",
                {"u": USER})["user"]
        stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
        first = int(u["createdAt"][:4])
        commits = 0
        for y in range(first, datetime.now(timezone.utc).year + 1):
            c = gql("""query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
              contributionsCollection(from:$f,to:$t){totalCommitContributions restrictedContributionsCount}}}""",
                    {"u": USER, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"}
                    )["user"]["contributionsCollection"]
            commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]
        return dict(repos=u["repositories"]["totalCount"], stars=stars,
                    commits=f"{commits:,}", followers=u["followers"]["totalCount"])
    except Exception as e:
        print("Aviso: no se pudieron obtener stats:", e)
        return dict(repos="N/A", stars="N/A", commits="N/A", followers="N/A")


def build_svg(theme, art, stats):
    t = THEMES[theme]
    art_fs, art_cw, art_lh = ART_FS, ART_FS * 0.6, ART_FS * 1.2
    fs, cw, lh = 14, 8.4, 20
    pad, gap = 20, 30
    art_w = max((len(l) for l in art), default=0) * art_cw
    x_info = pad + art_w + (gap if art else 0)
    width = x_info + COLS * cw + pad
    height = max(len(art) * art_lh, len(PROFILE) * lh) + 2 * pad + 10

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
           f'viewBox="0 0 {width:.0f} {height:.0f}">',
           f'<style>text{{font-family:ui-monospace,SFMono-Regular,Consolas,"DejaVu Sans Mono",monospace;white-space:pre}}'
           f'.a{{fill:{t["art"]};font-size:{art_fs}px}}.f{{font-size:{fs}px}}'
           f'.t{{fill:{t["title"]}}}.k{{fill:{t["key"]}}}.d{{fill:{t["dots"]}}}.v{{fill:{t["val"]}}}</style>',
           f'<rect width="100%" height="100%" rx="12" fill="{t["bg"]}"/>']

    for i, line in enumerate(art):
        out.append(f'<text class="a" x="{pad}" y="{pad + 10 + i * art_lh}" xml:space="preserve">{html.escape(line)}</text>')

    for i, row in enumerate(PROFILE):
        y = pad + 14 + i * lh
        if row[0] == "title":
            txt = row[1] + " " + "-" * max(COLS - len(row[1]) - 1, 2)
            out.append(f'<text class="f t" x="{x_info:.1f}" y="{y}" xml:space="preserve">{html.escape(txt)}</text>')
        elif row[0] == "kv":
            k, v = row[1], row[2].format(**stats)
            dots = "." * max(COLS - len(k) - len(v) - 2, 2)
            out.append(
                f'<text class="f" x="{x_info:.1f}" y="{y}" xml:space="preserve">'
                f'<tspan class="k">{html.escape(k)}</tspan><tspan class="d"> {dots} </tspan>'
                f'<tspan class="v">{html.escape(v)}</tspan></text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    stats = fetch_stats()
    for theme in THEMES:
        short = theme.split("_")[0]  # dark / light
        art_file = next((f for f in (ROOT / f"ascii_{short}.txt", ROOT / "ascii.txt") if f.exists()), None)
        art = art_file.read_text(encoding="utf-8").rstrip("\n").split("\n") if art_file else []
        (ROOT / f"{theme}.svg").write_text(build_svg(theme, art, stats), encoding="utf-8")
        print("Generado", f"{theme}.svg")
