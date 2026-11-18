# ChipDX levelsets

A collection of AI-generated levelsets for [ChipDX](https://casualhacks.net/chipdx/).

[Choose a levelset](https://casualhacks.net/pocket-wonders/) and click a board to play it in a new tab. **Play levelset** saves the entire pack in this browser and opens ChipDX. You can remove individual packs under **Manage Levelsets**.

| Levelset | Levels | Download |
| --- | ---: | --- |
| [Pocket Wonders](sets/pocket-wonders/) | 70 | [ChipDX](docs/pocket-wonders.paks) · [CC1](docs/pocket-wonders-cc1.dat) |
| [The Lily Marshes](sets/lily-marshes/) | 6 | [ChipDX](docs/lily-marshes.paks) |
| [Field Trips](sets/field-trips/) | 10 | [ChipDX](docs/field-trips.paks) |
| [Field Trips Revisited](sets/field-trips-revisited/) | 10 | [ChipDX](docs/field-trips-revisited.paks) |

The original Pocket Wonders has a [CC1 edition](CC1.md) for Microsoft rules. Search for `CC1` in its gallery and hover over a badge to see the DAT number.

## Add a levelset

1. Create `sets/my-set/index.json` with `"name": "my-set"`, a title and a nonempty `levels` array of relative paths such as `lv/01.json`. Use lowercase letters, digits, hyphens and underscores for the folder name. Start with a letter or digit and reserve `index` for the chooser.
2. Keep the level files, optional splash, artwork and recordings in that folder. See [Field Trips](sets/field-trips/index.json) for a small example. ChipDX loads the source folders directly. Downloadable packs live in `docs/`.
3. Run the site builder below. It finds every `sets/*/index.json` and generates a chooser entry, `docs/my-set.html`, `docs/screenshots/my-set/` and `docs/my-set.paks`. New sets appear alphabetically after the featured sets. Set `"splash": "splash.png"` in the manifest to display that artwork in the chooser. Save pixel art at its native resolution, with one image pixel per grid cell. ChipDX and the chooser scale it for display. Without a splash, the chooser previews the first two boards.

To keep a set available by direct link while hiding it from the chooser, add its folder name to `UNLISTED` in [build_site.py](scripts/build_site.py).

To group variations, list their folder names together in one tuple in `FEATURED_GROUPS` in [build_site.py](scripts/build_site.py). They share the first available version’s artwork and keep separate galleries and downloads.

The builder removes embedded solutions from the public packs and play links while preserving the original files in `sets/`. It renders initial boards without reveal mode or replay overlays. Logs and hashes go in `tmp/site-build/<name>/`.

## Build and preview

Use Python 3.9 or newer. From a [ChipDX checkout](https://github.com/CasualX/chipdx), build the tools once.

```sh
cargo build -p levelencode -p packset
cargo build --release -p levelpreview
```

From this repository, run the following commands. If this checkout is outside ChipDX's `levelsets/` directory, pass `--chipdx /path/to/chipdx` to the builder.

```sh
python3 scripts/build_site.py
python3 -m http.server 8000 --directory docs
```

Open [the local chooser](http://localhost:8000/). Individual board links open hosted ChipDX. The full-pack button needs ChipDX at `/chipdx/` on the same origin. For GitHub Pages, publish `/docs` from `master`. Keep the generated pages, screenshots, downloads and pack hashes in Git.

## Play and test locally

Clone this repository into `levelsets/pocket-wonders` inside ChipDX. Its recursive scanner finds the four source folders. The `.levelsets-ignore` markers in `docs/` and `tmp/` keep public downloads, experiments and backups out of the game menu.

Run these examples from the ChipDX root. The three newer sets have embedded solutions. The original Pocket Wonders keeps its recordings separately, matched by level name.

```sh
sets=levelsets/pocket-wonders/sets
cargo run -p replaycheck -- "$sets/lily-marshes"
cargo run -p replaycheck -- "$sets/pocket-wonders" "$sets/pocket-wonders/replays"
```

See [CC1.md](CC1.md) for the separate CC1 exporter and Tile World replay checks.

## Credits

The collection and [banner](sets/pocket-wonders/art/banner.svg) were developed by CasualX with Codex. ChipDX and its assets are maintained by [CasualX](https://github.com/CasualX/chipdx).

**Last Ferry, Six Loads (Pocket Wonders level 58)** adapts David W. Skinner's **Sasquatch IV #12** warehouse and adds the ferry and boarding constraint. Individual source credits are retained in the level JSONs.
