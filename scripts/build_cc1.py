#!/usr/bin/env python3
"""Build the tested Microsoft CC1 edition of Pocket Wonders."""

from itertools import groupby
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "pocket-wonders-cc1.dat"

# Level slugs and stable passwords in DAT order. Keep in sync with the TWS.
LEVELS = (
    ("flutter-of-copper", "SVVA"),
    ("pocket-press", "AVEN"),
    ("return-to-sender", "RIBA"),
    ("temporary-parking", "PMVV"),
    ("standby-luggage", "RHCF"),
    ("forgetful-cloakroom", "YDAV"),
    ("beekeepers-waltz", "HONT"),
    ("live-load", "OQPH"),
    ("forecast-detours", "ESDS"),
    ("seam-allowance", "PTOL"),
    ("last-ferry", "RPFK"),
    ("brass-exchange", "THJR"),
    ("customs-of-elsewhere", "ZIWI"),
    ("souvenirs-and-safety-rails", "GWDA"),
    ("signed-in-triplicate", "MLOQ"),
    ("current-account", "MXAQ"),
    ("shelter-on-loan", "JUCM"),
    ("last-three-bells", "JGUT"),
    ("borrowed-bearings", "AGID"),
    ("keyhole-quilt", "CYGO"),
    ("public-right-of-way", "LNFW"),
    ("closing-time", "OATC"),
    ("night-freight", "FKAN"),
    ("cold-way-home", "KFGZ"),
    ("last-ferry-six-loads", "NCQC"),
    ("two-power-pellets", "RCDN"),
    ("lockstitch", "DLPG"),
    ("sandbar", "BAWV"),
    ("curling-club", "OJAX"),
    ("signalman", "TPAQ"),
    ("four-winds", "WQNF"),
    ("skeleton-key", "COLD"),
)

TILES = {
    "Floor": 0, "Wall": 1, "Blank": 1, "Chip": 2, "Water": 3, "Fire": 4,
    "ThinWallN": 6, "ThinWallW": 7, "ThinWallS": 8, "ThinWallE": 9,
    "Block": 10, "Dirt": 11, "Ice": 12, "ForceS": 13,
    "ForceN": 18, "ForceE": 19, "ForceW": 20, "Exit": 21,
    "BlueLock": 22, "RedLock": 23, "GreenLock": 24, "YellowLock": 25,
    "IceNW": 26, "IceNE": 27, "IceSE": 28, "IceSW": 29,
    "FakeBlueWall": 30, "RealBlueWall": 31, "Thief": 33, "Socket": 34,
    "GreenButton": 35, "ToggleWall": 37, "ToggleFloor": 38,
    "BrownButton": 39, "BlueButton": 40, "Teleport": 41, "Bomb": 42,
    "BearTrap": 43, "Gravel": 45, "RecessedWall": 46, "Hint": 47,
    "ForceRandom": 50, "BlueKey": 100, "RedKey": 101, "GreenKey": 102,
    "YellowKey": 103, "Flippers": 104, "FireBoots": 105, "IceSkates": 106,
    "SuctionBoots": 107, "Player": 110,
}
MONSTERS = ("Bug", "FireBall", "PinkBall", "Tank", "Glider", "Teeth",
            "Walker", "Blob", "Paramecium")
DIRECTIONS = ("Up", "Left", "Down", "Right")


def words(*values):
    return struct.pack(f"<{len(values)}H", *values)


def sized(data):
    return words(len(data)) + data


def field(tag, data):
    return bytes([tag, len(data)]) + data if data else b""


def layer(tiles):
    encoded = bytearray()
    for tile, run in groupby(tiles):
        count = sum(1 for _ in run)
        while count:
            length = min(count, 255)
            encoded.extend([255, length, tile] if length > 3 else [tile] * length)
            count -= length
    return sized(encoded)


def convert(number, source, password):
    level = json.loads((ROOT / "sets" / "pocket-wonders" / "lv" / f"{source}.json").read_text())
    board = level["map"]
    width, height = board["width"], board["height"]
    dx, dy = (32 - width) // 2, (32 - height) // 2

    def position(pos):
        x, y = pos[0] + dx, pos[1] + dy
        if not (0 <= x < 32 and 0 <= y < 32):
            raise ValueError(f"Level {source} has an off-board object at {pos}")
        return x, y

    top = [TILES["Wall"]] * 1024
    bottom = [TILES["Floor"]] * 1024
    for index, code in enumerate(board["data"]):
        y, x = divmod(index, width)
        kind = board["legend"][code]
        # Return to Sender has three surplus rows of sea and perimeter wall.
        if source == "return-to-sender" and y in (0, 1, 34) and kind in ("Wall", "Water"):
            continue
        if source == "signalman" and kind == "ThinWallH" and y in (1, 15):
            kind = "ThinWallN"  # Decorative railway outside the puzzle.
        col, row = position((x, y))
        top[row * 32 + col] = TILES[kind]

    actors = bytearray()
    occupied = set()
    for entity in level["entities"]:
        x, y = position(entity["pos"])
        index = 32 * y + x
        if index in occupied:
            raise ValueError(f"Level {source} stacks entities at {entity['pos']}")
        occupied.add(index)
        kind = entity["kind"]
        bottom[index] = top[index]
        if kind in MONSTERS:
            actors.extend((x, y))
            direction = DIRECTIONS.index(entity.get("face_dir", "Down"))
            top[index] = 64 + 4 * MONSTERS.index(kind) + direction
        else:
            top[index] = TILES[kind]

    # Extend the exit into a walled dead end, keeping the socket in place.
    if source in ("borrowed-bearings", "public-right-of-way"):
        socket = top.index(TILES["Socket"])
        exit_tile = socket + (1 if source == "borrowed-bearings" else 32)
        if bottom[socket] != TILES["Exit"] or top[exit_tile] != TILES["Wall"]:
            raise ValueError(f"Level {source} no longer has the expected exit layout")
        if any(top[exit_tile + d] != TILES["Wall"] for d in (-32, -1, 1, 32)
               if exit_tile + d != socket):
            raise ValueError(f"Level {source} would allow bypassing the socket")
        bottom[socket] = TILES["Floor"]
        top[exit_tile] = TILES["Exit"]

    wires = level.get("connections", [])
    if source == "borrowed-bearings":
        # MS releases an already trapped creature only on the first link
        # from a button. Put the fireball before the empty exit gate.
        wires = sorted(wires, key=lambda wire: wire["dest"] != [2, 8])
    traps = bytearray()
    for wire in wires:
        start, end = position(wire["src"]), position(wire["dest"])
        for (x, y), kind in ((start, "BrownButton"), (end, "BearTrap")):
            i = 32 * y + x
            if TILES[kind] not in (top[i], bottom[i]):
                raise ValueError(f"Level {source} has unsupported wiring {wire}")
        traps.extend(words(*start, *end, 0))

    hint = level["hint"].replace("\n", " ").encode("cp1252")
    encrypted = bytes(c ^ 0x99 for c in password.encode("ascii"))
    metadata = (
        field(3, level["name"].encode("cp1252") + b"\0")
        + field(4, traps)
        + field(6, encrypted + b"\0")
        + field(7, hint + b"\0")
        + field(10, actors)
    )
    header = words(number, 0, level["required_chips"], 1)
    return sized(header + layer(top) + layer(bottom) + sized(metadata))


if __name__ == "__main__":
    data = struct.pack("<IH", 0x0002AAAC, len(LEVELS))
    data += b"".join(convert(i, *entry) for i, entry in enumerate(LEVELS, 1))
    OUTPUT.write_bytes(data)
    print(f"Wrote {len(LEVELS)} levels to {OUTPUT}")
