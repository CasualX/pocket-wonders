# Pocket Wonders

[Play Pocket Wonders](https://casualhacks.net/pocket-wonders/) · [Download the ChipDX pack](docs/pocket-wonders.paks) · [Download the CC1 edition](docs/pocket-wonders-cc1.dat)

Pocket Wonders brings 103 puzzles together in one [ChipDX](https://casualhacks.net/chipdx/) levelset. All levels are open. Click a board in the gallery to play it, or choose **Play levelset** to save the full pack in your browser. You can remove it under **Manage Levelsets**.

| Levels | Puzzles |
| --- | --- |
| 1–11 | [First Steps](sets/pocket-wonders/lv/) introduces keys, ice, cloning machines and more. Start with **Key Bricks** and step on a question mark for a hint. |
| 12–28 | [Field Trips](sets/pocket-wonders/lv/) includes seven pairs of puzzles and three standalone challenges, **Sokoban Trials** at 12, **Button Up!** at 23 and **Checkerboard Tides** at 26. Some trips have time limits. |
| 29–34 | [The Lily Marshes](sets/pocket-wonders/lv/) explores six puzzles on lily pads. A pad holds while you stand on it. |
| 35–103 | [The original Pocket Wonders](sets/pocket-wonders/lv/) ranges from compact puzzles to full adventures. |

Search the gallery by number, title or section. Search for `CC1` to see the 32 puzzles in the separate Microsoft rules edition. Hover over a badge for its DAT number.

## Edit the set

Open [the level folder](sets/pocket-wonders/lv/) in ChipEdit to find a puzzle by title. All levels share this folder. Use lowercase filenames with hyphens between words, such as `sokoban-trials.json` and `button-up.json`. Drop punctuation and omit a leading “A” or “The” from the filename. For example, **The Last Ferry** uses `last-ferry.json`.

[The manifest](sets/pocket-wonders/index.json) controls play order. Keep level titles unique because ChipDX uses them to match scores and replays. When renaming a board, update its filename, manifest path and each replay’s `level_name`. Check the [CC1 exporter](scripts/build_cc1.py) and [gallery builder](scripts/build_site.py) for references to the old filename.

The set uses [banner.png](sets/pocket-wonders/banner.png). The [art folder](sets/pocket-wonders/art/) holds the banner source and the four earlier splash screens.

## Build and preview

Clone this repository into `levelsets/pocket-wonders` inside ChipDX. ChipDX loads the source set directly. The `.levelsets-ignore` markers keep downloads, experiments and backups out of the game menu.

From the [ChipDX checkout](https://github.com/CasualX/chipdx), build the tools once.

```sh
cargo build --release -p levelencode -p packset -p levelpreview -p replaycheck
```

From this repository, run the following commands with Python 3.9 or newer. For a checkout outside ChipDX's `levelsets/` directory, pass `--chipdx /path/to/chipdx` to the builder.

```sh
python3 scripts/build_site.py
python3 -m http.server 8000 --directory docs
```

Open [the local gallery](http://localhost:8000/). Individual board links open hosted ChipDX. The full-pack button needs ChipDX at `/chipdx/` on the same origin. For GitHub Pages, publish `/docs` from `master`. Keep the generated `docs/index.html`, screenshots, downloads and pack hashes in Git.

The builder strips solutions from the public pack and play links. It renders initial boards without reveal mode or replay overlays. Logs and hashes go in `tmp/site-build/pocket-wonders/`.

## Check recordings

Each board stores its recordings in the `replays` array. Put the primary recording first, followed by any alternate routes. The CC1 edition keeps its separate [Tile World recording](sets/pocket-wonders/replays/pocket-wonders-cc1.tws).

Run the following command from the ChipDX root to check every embedded recording.

```sh
cargo run --release -p replaycheck -- levelsets/pocket-wonders/sets/pocket-wonders
```

## Credits

CasualX developed these levels and the [banner](sets/pocket-wonders/art/banner.svg) with Codex. [CasualX](https://github.com/CasualX/chipdx) maintains ChipDX and its assets.

**Last Ferry, Six Loads (level 91)** adapts David W. Skinner's **Sasquatch IV #12** warehouse and adds the ferry and boarding constraint. Individual source credits are retained in the level JSONs.
