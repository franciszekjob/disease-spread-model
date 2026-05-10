"""Geographic snapshots: infectious counts per place from resolved mixing buckets."""

from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

from disease_spread_model.agent import StudentAgent
from disease_spread_model.places import CampusMap


def infectious_by_place_from_locs(
    locs: dict[StudentAgent, tuple[str, str]],
    campus: CampusMap,
) -> dict[str, int]:
    """Count infectious agents by `places.json` id using this hour's mixing buckets."""
    counts: dict[str, int] = defaultdict(int)
    for ag, (key, kind) in locs.items():
        if ag.is_infectious:
            pid = _bucket_to_place_id(key, kind, ag, campus.miasteczko_id)
            if pid != "OFF":
                counts[pid] += 1
    return dict(counts)


def _bucket_to_place_id(key: str, kind: str, ag: StudentAgent, miaz_id: str) -> str:
    if kind == "off":
        return "OFF"
    parts = key.split("|")
    if kind in ("squad", "floor"):
        return ag.squad_dorm_id or "UNKNOWN"
    if kind == "lecture":
        # LE|cohort|building — one bucket per cohort (small-class semantics; cohorts do not share a room key).
        return parts[-1]
    if kind in ("miasteczko_normal", "miasteczko_thursday"):
        return miaz_id
    return parts[-1] if parts else "UNKNOWN"


def render_frame(
    campus: CampusMap,
    counts: dict[str, int],
    out_path: Path,
    *,
    day_label: str,
    vmax: int | None = None,
    top_k_labels: int = 3,
) -> None:
    if vmax is None:
        vmax = max(counts.values(), default=1)
    vmax = max(vmax, 1)

    raw = campus.raw_by_id
    r = 6_378_137.0
    lats = [raw[p].lat for p in campus.dorms + campus.academic_building_ids + [campus.miasteczko_id] if p in raw]
    lons = [raw[p].lon for p in campus.dorms + campus.academic_building_ids + [campus.miasteczko_id] if p in raw]
    if not lats:
        return
    clat = sum(lats) / len(lats)
    clon = sum(lons) / len(lons)
    cos_ref = max(1e-6, math.cos(math.radians(clat)))

    norm = plt.Normalize(vmin=0, vmax=vmax)

    fig, ax = plt.subplots(figsize=(10, 8))
    sizes = []
    xs = []
    ys = []
    for pid in sorted(raw.keys()):
        p = raw[pid]
        x = math.radians(p.lon - clon) * r * cos_ref
        y = math.radians(p.lat - clat) * r
        xs.append(x)
        ys.append(y)
        c = counts.get(pid, 0)
        sizes.append(28 + 40 * c)

    sc = ax.scatter(
        xs,
        ys,
        c=[counts.get(pid, 0) for pid in sorted(raw.keys())],
        cmap="magma",
        norm=norm,
        s=sizes,
        edgecolors="k",
        linewidths=0.2,
    )
    cbar = fig.colorbar(sc, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("Infectious on site")

    ranked = sorted((counts.get(pid, 0), pid) for pid in raw.keys() if counts.get(pid, 0) > 0)
    ranked.sort(key=lambda t: -t[0])
    for rank in range(min(top_k_labels, len(ranked))):
        _cnt, pid = ranked[rank]
        p = raw[pid]
        x = math.radians(p.lon - clon) * r * cos_ref
        y = math.radians(p.lat - clat) * r
        short = (p.building_code or p.id).replace("_", " ")
        ax.annotate(
            short,
            (x, y),
            xytext=(6, 6),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.85, edgecolor="black", linewidth=0.3),
        )

    ax.set_aspect("equal", adjustable="box")
    ax.set_title(f"Infectious on campus — {day_label}")
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def plotly_campus_map(
    campus: CampusMap,
    counts: dict[str, int],
    *,
    title: str = "Campus map",
    subtitle: str = "",
    annotate_top_k: int = 3,
) -> "go.Figure":
    """Interactive Plotly scatter: `places.json` locations, marker size/color = infectious count."""
    import plotly.graph_objects as go

    raw = campus.raw_by_id
    if not raw:
        return go.Figure()

    r_e = 6_378_137.0
    lats = [p.lat for p in raw.values()]
    lons = [p.lon for p in raw.values()]
    clat = sum(lats) / len(lats)
    clon = sum(lons) / len(lons)
    cos_ref = max(1e-6, math.cos(math.radians(clat)))

    xs: list[float] = []
    ys: list[float] = []
    hover: list[str] = []
    sz: list[float] = []
    col: list[int] = []
    pids = sorted(raw.keys())

    vals = [counts.get(pid, 0) for pid in pids]
    cmax = max(vals, default=1)
    cmax = max(cmax, 1)

    ranked_idx = sorted(range(len(pids)), key=lambda i: vals[i], reverse=True)
    annotate_set = set(ranked_idx[:annotate_top_k]) if annotate_top_k else set()

    ann_x: list[float] = []
    ann_y: list[float] = []
    ann_text: list[str] = []

    for i, pid in enumerate(pids):
        p = raw[pid]
        x = math.radians(p.lon - clon) * r_e * cos_ref
        y = math.radians(p.lat - clat) * r_e
        xs.append(x)
        ys.append(y)
        cnt = counts.get(pid, 0)
        code = p.building_code or ""
        label = p.id.replace("_", " ")
        top_note = " (top site)" if i in annotate_set and cnt > 0 else ""
        hover.append(f"<b>{label}</b><br>type: {p.type}<br>{code}<br>infectious present: {cnt}{top_note}")
        sz.append(10 + min(72, 3.0 * math.sqrt(cnt + 1)))
        col.append(cnt)
        if i in annotate_set and cnt > 0:
            ann_x.append(x)
            ann_y.append(y)
            ann_text.append((code or label)[:18])

    fig = go.Figure(
        data=[
            go.Scatter(
                x=xs,
                y=ys,
                mode="markers",
                marker=dict(
                    size=sz,
                    color=col,
                    cmin=0,
                    cmax=cmax,
                    colorscale="Reds",
                    line=dict(width=1.2, color="rgba(0,0,0,0.55)"),
                    showscale=True,
                    colorbar=dict(title="Infectious<br>on site"),
                ),
                text=hover,
                hoverinfo="text",
            )
        ]
    )
    if ann_x:
        fig.add_trace(
            go.Scatter(
                x=ann_x,
                y=ann_y,
                mode="text",
                text=ann_text,
                textposition="top center",
                textfont=dict(size=11, color="#111"),
                hoverinfo="skip",
                showlegend=False,
            )
        )
    t = title if not subtitle else f"{title}<br><sup>{subtitle}</sup>"
    fig.update_layout(
        title=dict(text=t, x=0.5),
        xaxis_title="East (m)",
        yaxis_title="North (m)",
        height=560,
        margin=dict(l=50, r=30, t=80, b=50),
        paper_bgcolor="#fafafa",
        plot_bgcolor="#f0f0f0",
    )
    fig.update_yaxes(scaleanchor="x", scaleratio=1)
    return fig


def save_geo_animation(
    campus: CampusMap,
    snapshots: list[dict[str, int]],
    out_dir: Path,
    gif_path: Path | None = None,
    *,
    frame_labels: list[str] | None = None,
) -> None:
    if not snapshots:
        return
    mx = 1
    for c in snapshots:
        cpop = {k: v for k, v in c.items() if k != "OFF"}
        mx = max(mx, max(cpop.values(), default=1))
    out_dir.mkdir(parents=True, exist_ok=True)
    for d, c in enumerate(snapshots):
        label = frame_labels[d] if frame_labels and d < len(frame_labels) else f"frame {d}"
        render_frame(campus, c, out_dir / f"day_{d:03d}.png", day_label=label, vmax=mx)
    if gif_path is None or not snapshots:
        return
    try:
        import PIL.Image
    except ImportError:
        return
    frames = [PIL.Image.open(out_dir / f"day_{d:03d}.png") for d in range(len(snapshots))]
    if frames:
        frames[0].save(
            gif_path,
            save_all=True,
            append_images=frames[1:],
            duration=500,
            loop=0,
        )
