#!/usr/bin/env python3
"""Render a publication-grade campus map of AGH simulation sites to PDF.

Loads ``src/disease_spread_model/places.json`` and writes a clean PDF figure
to ``raport/images/agh_campus.pdf``. Each place type uses a distinct marker
and colour; a handful of landmarks are labelled (Miasteczko, main library,
main pavilions, three dormitories).

Coordinates are projected to local east/north metres via an equirectangular
approximation centred on the mean latitude/longitude of the loaded places.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


_ROOT = Path(__file__).resolve().parents[1]
_JSON = _ROOT / "src" / "disease_spread_model" / "places.json"
_OUT = _ROOT / "raport" / "images" / "agh_campus.pdf"


@dataclass(frozen=True, slots=True)
class TypeStyle:
    color: str
    marker: str
    size: float
    label: str


_STYLES: dict[str, TypeStyle] = {
    "dormitory": TypeStyle("#4e79a7", "s", 70, "Dormitory"),
    "academic": TypeStyle("#f28e2b", "o", 70, "Academic building"),
    "admin": TypeStyle("#59a14f", "D", 70, "Administrative"),
    "recreational": TypeStyle("#e15759", "*", 260, "Miasteczko core"),
}

_LANDMARKS: dict[str, str] = {
    "MIASTECZKO_CORE": "Miasteczko",
    "LIBRARY_MAIN_U1": "U-1 Library",
    "PAV_D17": "D-17",
    "DS_ALFA": "DS Alfa",
    "DS_1_OLIMP": "DS1 Olimp",
    "DS_19_APOLLO": "DS19 Apollo",
}


def _project(places: list[dict]) -> tuple[list[float], list[float]]:
    r_earth = 6_378_137.0
    clat = sum(p["lat"] for p in places) / len(places)
    clon = sum(p["lon"] for p in places) / len(places)
    cos_ref = max(1e-6, math.cos(math.radians(clat)))
    xs: list[float] = []
    ys: list[float] = []
    for p in places:
        xs.append(math.radians(p["lon"] - clon) * r_earth * cos_ref)
        ys.append(math.radians(p["lat"] - clat) * r_earth)
    return xs, ys


def main() -> None:
    places: list[dict] = json.loads(_JSON.read_text(encoding="utf-8"))
    if not places:
        raise SystemExit("places.json is empty")

    xs, ys = _project(places)

    fig, ax = plt.subplots(figsize=(7.5, 5.6))

    grouped: dict[str, list[int]] = {k: [] for k in _STYLES}
    for i, p in enumerate(places):
        t = p.get("type", "")
        if t in grouped:
            grouped[t].append(i)

    for t, idxs in grouped.items():
        if not idxs:
            continue
        st = _STYLES[t]
        ax.scatter(
            [xs[i] for i in idxs],
            [ys[i] for i in idxs],
            c=st.color,
            marker=st.marker,
            s=st.size,
            edgecolors="black",
            linewidths=0.55,
            alpha=0.92,
            zorder=3,
        )

    id_to_xy = {p["id"]: (xs[i], ys[i]) for i, p in enumerate(places)}
    for pid, label in _LANDMARKS.items():
        if pid not in id_to_xy:
            continue
        x, y = id_to_xy[pid]
        ax.annotate(
            label,
            (x, y),
            xytext=(7, 7),
            textcoords="offset points",
            fontsize=8.5,
            fontweight="semibold",
            bbox=dict(
                boxstyle="round,pad=0.22",
                facecolor="white",
                alpha=0.88,
                edgecolor="black",
                linewidth=0.35,
            ),
            zorder=5,
        )

    handles = [
        Line2D(
            [0],
            [0],
            marker=st.marker,
            color="none",
            markerfacecolor=st.color,
            markeredgecolor="black",
            markeredgewidth=0.55,
            markersize=math.sqrt(st.size) * 0.95,
            label=st.label,
        )
        for st in _STYLES.values()
    ]
    ax.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(1.01, 1.0),
        borderaxespad=0.0,
        frameon=True,
        framealpha=0.92,
        fontsize=8.5,
        title="Place type",
        title_fontsize=9,
    )

    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.grid(True, alpha=0.25, linestyle=":", linewidth=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    _OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(_OUT, format="pdf", bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {_OUT}")


if __name__ == "__main__":
    main()
