#!/usr/bin/env python3
"""Build the levelset chooser, galleries and public packs with the ChipDX tools."""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
from urllib.parse import urlsplit, parse_qs
import zlib

from build_cc1 import LEVELS as CC1_LEVELS


ROOT = Path(__file__).resolve().parents[1]
SETS = ROOT / "sets"
DOCS = ROOT / "docs"
BUILD = ROOT / "tmp" / "site-build"
ORIGINAL = "pocket-wonders"
UNLISTED = {"field-trips", "field-trips-revisited"}
FEATURED_GROUPS = (
    (ORIGINAL,),
    ("lily-marshes",),
)
HOST = "https://casualhacks.net/chipdx/"
SITE = "https://casualhacks.net/pocket-wonders/"
CC1_NUMBERS = {source: i for i, (source, _) in enumerate(CC1_LEVELS, 1)}


def tool(chipdx, name):
    for profile in ("release", "debug"):
        path = chipdx / "target" / profile / name
        if path.is_file():
            return path
    raise SystemExit(f"Missing {name}; build it in ChipDX with cargo build -p {name}.")


def decode_link(link):
    url = urlsplit(link)
    assert f"{url.scheme}://{url.netloc}{url.path}" == HOST, link
    params = parse_qs(url.fragment.removeprefix("?"))
    assert set(params) == {"levelc"}, "Play links must contain only the compressed level."
    encoded = params["levelc"][0]
    level = json.loads(zlib.decompress(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))))
    assert not level.get("replays"), "A public link contains an author replay."
    return level


def stage_public_set(folder, manifest, public):
    """Strip author solutions and expand camera areas for older ChipDX players."""
    shutil.copyfile(folder / "index.json", public / "index.json")
    if manifest.get("splash"):
        splash = public / manifest["splash"]
        splash.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(folder / manifest["splash"], splash)
    for relative in manifest["levels"]:
        source = folder / relative
        target = public / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        level = json.loads(source.read_text())
        has_replays = "replays" in level
        level.pop("replays", None)
        triggers = level.get("camera_triggers", [])
        if not has_replays and all(len(t["player_pos"]) == 2 for t in triggers):
            shutil.copyfile(source, target)
            continue
        points = []
        for trigger in triggers:
            if len(trigger["player_pos"]) == 2:
                points.append(trigger)
                continue
            x, y, width, height = trigger["player_pos"]
            for row in range(max(0, y), min(level["map"]["height"], y + height)):
                for col in range(max(0, x), min(level["map"]["width"], x + width)):
                    points.append(dict(trigger, player_pos=[col, row]))
        level["camera_triggers"] = points
        target.write_text(json.dumps(level))


def render(folder, number, relative, preview, encoder, public):
    source = folder / relative
    level = json.loads(source.read_text())
    target = DOCS / "screenshots" / folder.name / f"level{number:02}.png"
    # Deliberately no --reveal or --replay: these are the normal initial boards.
    with tempfile.TemporaryDirectory(prefix="preview-", dir=BUILD) as staging:
        preview_source = source
        if folder.name == ORIGINAL and number == 8:
            # This mirror puzzle's second room must remain unseen in its public preview.
            cropped = json.loads(source.read_text())
            old_width = cropped["map"]["width"]
            width = min(26, old_width)
            rows = cropped["map"]["data"]
            cropped["map"]["data"] = [cell for y in range(cropped["map"]["height"])
                                        for cell in rows[y * old_width:y * old_width + width]]
            cropped["map"]["width"] = width
            cropped["entities"] = [e for e in cropped["entities"] if e["pos"][0] < width]
            if "connections" in cropped:
                cropped["connections"] = [c for c in cropped["connections"]
                                           if c["src"][0] < width and c["dest"][0] < width]
            preview_source = Path(staging) / "left-room.json"
            preview_source.write_text(json.dumps(cropped))
        result = subprocess.run([str(preview), "--json", str(preview_source), "-o", str(target)],
                                cwd=preview.parents[2], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"Rendering {relative} failed:\n{result.stderr}")
    link = subprocess.check_output([str(encoder), "--json", str(public / relative)],
                                   cwd=encoder.parents[2], text=True).strip()
    decoded = decode_link(link)
    assert decoded["name"] == level["name"]
    assert decoded.get("camera_triggers", []) == json.loads((public / relative).read_text()).get("camera_triggers", [])
    assert decoded["map"] == level["map"] and decoded["entities"] == level["entities"]
    raw = target.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", raw[16:24])
    return {"number": number, "title": level["name"], "link": link,
            "image": target.relative_to(DOCS).as_posix(), "width": width, "height": height,
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "image_sha256": hashlib.sha256(raw).hexdigest(),
            "render_log": result.stdout + result.stderr}


def card(item, original):
    number = item["number"]
    title = html.escape(item["title"])
    link = html.escape(item["link"], quote=True)
    search = html.escape(f"{number} {number:02} level{number} {item['title']}".casefold(), quote=True)
    cc1 = CC1_NUMBERS.get(number) if original else None
    badge = label = ""
    if cc1:
        search += " cc1"
        label = f", also available as CC1 level {cc1}"
        badge = f'<span class="cc1" title="Level {cc1} in the CC1 download">[CC1]</span>'
    credit = ('<p class="credit">Warehouse by David W. Skinner · ferry adaptation by Codex</p>'
              if original and number == 58 else "")
    return f'''<article class="level" id="level{number}" data-search="{search}">
  <a class="level-link" href="{link}" target="_blank" rel="noopener" aria-label="Play level {number}: {title}{label}">
    <div class="screenshot"><img src="{item['image']}" width="{item['width']}" height="{item['height']}" alt="Initial board of {title}" loading="lazy" decoding="async"></div>
    <h3 class="level-caption"><span class="level-number">{number:02}</span><span>{title}</span>{badge}</h3>
  </a>{credit}
</article>'''


def page(title, description, hero, main, slug=None, image=None):
    url = SITE + (f"{slug}.html" if slug else "")
    script = "gallery.js" if slug else "chooser.js"
    preview = f'<meta property="og:image" content="{SITE}{image}">' if image else ""
    target = "levels" if slug else "sets"
    nav = ('<a href="index.html">← All levelsets</a>' if slug else
           '<span><i class="pixel" aria-hidden="true"></i> A CHIPDX LEVEL COLLECTION</span>')
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0b171b">
  <meta name="description" content="{description}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
{preview}
  <meta property="og:type" content="website">
  <title>{title} — ChipDX</title>
  <link rel="canonical" href="{url}">
  <link rel="stylesheet" href="assets/style.css">
  <script src="assets/{script}" defer></script>
</head>
<body>
  <a class="skip" href="#{target}">Skip to {target}</a>
  <div class="page{"" if slug else " chooser"}">
    <header class="hero">
      <div class="masthead">{nav}<a href="https://github.com/CasualX/pocket-wonders">GitHub ↗</a></div>
      {hero}
    </header>
    <main id="{target}">
      {main}
    </main>
    <footer><p>Made for <a href="{HOST}" target="_blank" rel="noopener">ChipDX</a>.</p><a href="https://github.com/CasualX/pocket-wonders">Source &amp; credits ↗</a></footer>
  </div>
</body>
</html>
'''


def set_link(manifest, art=""):
    title = html.escape(manifest["title"])
    subtitle = html.escape(manifest.get("subtitle") or "")
    description = f'<p>{subtitle}</p>' if art and subtitle else ""
    count = len(manifest["levels"])
    return f'''<a class="set" href="{manifest['name']}.html">{art}
    <div class="set-details">
      <div class="set-info"><h2>{title}</h2>{description}</div>
      <span class="set-count">{count} {"level" if count == 1 else "levels"}</span>
      <span class="set-arrow" aria-hidden="true">→</span>
    </div>
    </a>'''


def set_group(versions):
    images = versions[0][1]
    art = "".join(f'<img src="{src}" alt="" loading="lazy">' for src in images)
    splash = f'<div class="set-art">{art}</div>'
    if len(versions) == 1:
        return f'<li class="set-group">{set_link(versions[0][0], splash)}</li>'
    links = "\n    ".join(set_link(manifest) for manifest, _ in versions)
    return f'''<li class="set-group set-row">
  {splash}
  <div class="set-versions">
    {links}
  </div>
</li>'''


def chooser(sets):
    remaining = {name: value for name, value in sets.items() if name not in UNLISTED}
    cards = []
    for group in FEATURED_GROUPS:
        versions = [remaining.pop(name) for name in group if name in remaining]
        if versions:
            cards.append(set_group(versions))
    cards.extend(set_group([remaining[name]]) for name in sorted(remaining))
    choices = "\n".join(cards)
    return page("Choose a levelset", "Browse ChipDX levelsets, play individual puzzles or download a pack.",
                "<h1>Choose a levelset</h1>", f'<ul class="set-list">{choices}</ul>')


def gallery(manifest, items, image):
    slug = manifest["name"]
    title = html.escape(manifest["title"])
    subtitle = html.escape(manifest.get("subtitle") or "")
    original = slug == ORIGINAL
    cc1 = ' · <a href="pocket-wonders-cc1.dat" download>CC1 DAT</a>' if original else ""
    placeholder = "Number, name or CC1" if original else "Number or name"
    digest = hashlib.sha256((DOCS / f"{slug}.paks").read_bytes()).digest()
    integrity = "sha256-" + base64.b64encode(digest).decode("ascii")
    cards = "\n".join(card(item, original) for item in items)
    hero = f'''<h1>{title}</h1>
      <p class="subtitle">{subtitle}</p>
      <div class="hero-actions">
        <button class="button primary" type="button" id="play-set" data-integrity="{integrity}" aria-describedby="install-note" hidden>Play levelset <span aria-hidden="true">→</span></button>
        <a class="button" href="#levels">Choose a level <span aria-hidden="true">↓</span></a>
      </div>
      <p class="install-note" id="install-note" role="status" hidden>Saves {title} in this browser and opens ChipDX.</p>
      <div class="downloads">Download <a id="pack" href="{slug}.paks" download>ChipDX pack</a>{cc1}</div>'''
    main = f'''<div class="gallery-heading"><h2>Levels <span>{len(items)}</span></h2>
        <form class="search" role="search" hidden><label for="level-search">Find a level</label><div class="search-box"><input id="level-search" type="search" placeholder="{placeholder}" autocomplete="off"><button type="button" id="clear-search" hidden>Clear</button></div></form>
      </div>
      <p id="result-count" class="sr-only" aria-live="polite"></p>
      <div class="levels">{cards}</div>
      <p class="empty" id="empty-state" hidden>No matching levels. Try another number or name.</p>'''
    return page(title, f"Play {title} in ChipDX. {subtitle}", hero, main, slug, image)


def build_pack(packer, slug, manifest, public):
    """Reuse the archive when its inputs match: paks creation includes fresh metadata."""
    fingerprint = hashlib.sha256()
    paths = ["index.json", *manifest["levels"]]
    if manifest.get("splash"):
        paths.append(manifest["splash"])
    for relative in paths:
        fingerprint.update(relative.encode() + b"\0" + (public / relative).read_bytes() + b"\0")
    source_hash = fingerprint.hexdigest()
    archive = DOCS / f"{slug}.paks"
    metadata = DOCS / "assets" / f"{slug}.json"
    try:
        previous = json.loads(metadata.read_text())
        if (previous["source_sha256"] == source_hash
                and previous["archive_sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()):
            return "Levelset archive unchanged; reused the verified public download.\n"
    except (OSError, ValueError, KeyError):
        pass
    # packset follows only index.json's level references and splash asset.
    with tempfile.TemporaryDirectory(prefix="pack-", dir=BUILD) as staging:
        packed = Path(staging) / archive.name
        result = subprocess.run([str(packer), str(public), str(packed)],
                                capture_output=True, text=True, check=True)
        assert packed.stat().st_size > 0
        packed.replace(archive)
    metadata.write_text(json.dumps({"source_sha256": source_hash,
                                   "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest()},
                                  indent=2) + "\n")
    return result.stdout + result.stderr


def build_set(folder, preview, encoder, packer):
    slug = folder.name
    manifest = json.loads((folder / "index.json").read_text())
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", slug) or slug == "index" or manifest["name"] != slug:
        raise ValueError(f"{folder}: use a URL-safe folder matching the set name, excluding 'index'")
    if not manifest["levels"]:
        raise ValueError(f"{folder}: empty levelset")
    paths = list(manifest["levels"])
    if manifest.get("splash"):
        paths.append(manifest["splash"])
    for path in paths:
        if (not isinstance(path, str) or Path(path).is_absolute() or ".." in Path(path).parts
                or not (folder / path).resolve().is_relative_to(folder)):
            raise ValueError(f"{folder}: expected a relative file path, got {path!r}")
    (DOCS / "screenshots" / slug).mkdir(parents=True, exist_ok=True)
    logs = BUILD / slug
    logs.mkdir(parents=True, exist_ok=True)
    jobs = enumerate(manifest["levels"], 1)
    with tempfile.TemporaryDirectory(dir=logs) as staging:
        public = Path(staging)
        stage_public_set(folder, manifest, public)
        with ThreadPoolExecutor(max_workers=4) as pool:
            items = list(pool.map(lambda job: render(folder, *job, preview, encoder, public), jobs))
        pack_log = build_pack(packer, slug, manifest, public)
    if manifest.get("splash"):
        source = folder / manifest["splash"]
        cover = f"assets/{slug}{source.suffix.lower()}"
        shutil.copyfile(source, DOCS / cover)
        images = [cover]
    else:
        images = [item["image"] for item in items[:2]]
    (DOCS / f"{slug}.html").write_text(gallery(manifest, items, images[0]))
    (logs / "manifest.json").write_text(json.dumps(items, indent=2) + "\n")
    (logs / "pack.log").write_text(pack_log)
    print(f"{slug}: {len(items)} screenshots and replay-free links")
    return manifest, images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chipdx", type=Path, help="ChipDX checkout containing the compiled tools")
    args = parser.parse_args()
    chipdx = args.chipdx
    if chipdx is None and ROOT.parent.name == "levelsets":
        chipdx = ROOT.parents[1]
    if chipdx is None:
        parser.error("Pass --chipdx /path/to/chipdx when building outside its levelsets directory.")
    chipdx = chipdx.resolve()
    preview, encoder, packer = (tool(chipdx, n) for n in ("levelpreview", "levelencode", "packset"))
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    sets = {path.parent.name: build_set(path.parent, preview, encoder, packer)
            for path in sorted(SETS.glob("*/index.json"))}
    (DOCS / "index.html").write_text(chooser(sets))
    (DOCS / ".nojekyll").touch()
    for folder in (DOCS, ROOT / "tmp"):
        (folder / ".levelsets-ignore").touch()


if __name__ == "__main__":
    main()
