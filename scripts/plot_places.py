#!/usr/bin/env python3
"""Load ``places.json`` and show a scatter plot (ENU m). Does not save files."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt

_ROOT = Path(__file__).resolve().parents[1]
_JSON = _ROOT / "src" / "disease_spread_model" / "places.json"

_COLORS = {
    "dormitory": "#4e79a7",
    "academic": "#f28e2b",
    "admin": "#59a14f",
    "recreational": "#76b7b2",
}


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else _JSON
    places: list[dict] = json.loads(path.read_text(encoding="utf-8"))
    if not places:
        raise SystemExit("no places in json")

    r = 6_378_137.0
    clat = sum(p["lat"] for p in places) / len(places)
    clon = sum(p["lon"] for p in places) / len(places)
    cos_ref = max(1e-6, math.cos(math.radians(clat)))

    fig, ax = plt.subplots(figsize=(9, 7))
    for p in places:
        x = math.radians(p["lon"] - clon) * r * cos_ref
        y = math.radians(p["lat"] - clat) * r
        c = _COLORS.get(p.get("type", ""), "#888888")
        ax.scatter([x], [y], c=c, s=42, edgecolors="k", linewidths=0.35, alpha=0.88)
        ax.annotate(p["id"], (x, y), xytext=(3, 3), textcoords="offset points", fontsize=5.5)

    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.set_title("AGH Places")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
