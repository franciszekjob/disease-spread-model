#!/usr/bin/env python3
"""Plot AGH place coordinates from ``agh_geocode_cache.json`` via ``agh_places``.

The cache must live next to ``agh_places.py`` (default package layout).
Run from repo root::

    uv run python scripts/plot_agh_campus.py
    uv run python scripts/plot_agh_campus.py -o out/agh_layout.png
    uv run python scripts/plot_agh_campus.py --show
    uv run python scripts/plot_agh_campus.py --plotly
    uv run python scripts/plot_agh_campus.py --plotly --browser
"""

from __future__ import annotations

import argparse
import html
import sys
import webbrowser
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "src"))

from disease_spread_model.agh_places import PlaceType, enu_meters, get_places, plot_layout  # noqa: E402

_DEFAULT_PNG = _REPO_ROOT / "figures" / "agh_campus_layout.png"
_DEFAULT_HTML = _REPO_ROOT / "figures" / "agh_campus_layout.html"

_COLOURS: dict[str, str] = {
    PlaceType.DORMITORY.value: "#4e79a7",
    PlaceType.ACADEMIC.value: "#f28e2b",
    PlaceType.ADMIN.value: "#59a14f",
    PlaceType.FOOD_RETAIL.value: "#e15759",
    PlaceType.SPORTS.value: "#edc948",
    PlaceType.SOCIAL_VENUE.value: "#af7aa1",
    PlaceType.TRANSIT_HUB.value: "#ff9da7",
    PlaceType.PUBLIC_SPACE.value: "#9c755f",
}


def _plot_matplotlib(*, output: Path, show: bool, title: str | None) -> None:
    import matplotlib.pyplot as plt

    kwargs: dict = {}
    if title:
        kwargs["title"] = title
    plot_layout(**kwargs)
    plt.tight_layout()
    if show:
        plt.show()
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output, dpi=150)
        print(f"Wrote {output}")


def _hover_lines(p) -> str:
    parts = [
        f"<b>{html.escape(p.id)}</b>",
        html.escape(p.official_name_pl),
        html.escape(p.full_address_line()),
        f"WGS84: {p.lat:.6f}, {p.lon:.6f}",
        f"approximate: {p.approximate}",
        html.escape(p.source_note),
    ]
    return "<br>".join(parts)


def _plot_plotly(*, output: Path, title: str | None, use_cdn: bool, open_browser: bool) -> None:
    import plotly.graph_objects as go

    places = list(get_places())
    xy = enu_meters(places)
    fig = go.Figure()
    shown_types = [t for t in PlaceType if any(p.type is t for p in places)]

    for t in shown_types:
        group = [p for p in places if p.type is t]
        colour = _COLOURS.get(t.value, "#888888")
        fig.add_trace(
            go.Scatter(
                x=[xy[p.id][0] for p in group],
                y=[xy[p.id][1] for p in group],
                mode="markers+text",
                name=t.value.replace("_", " "),
                text=[p.id for p in group],
                textfont=dict(size=9, color="#333"),
                textposition="top center",
                marker=dict(
                    size=11,
                    color=colour,
                    line=dict(width=0.8, color="black"),
                    opacity=0.9,
                ),
                hovertext=[_hover_lines(p) for p in group],
                hovertemplate="%{hovertext}<extra></extra>",
            )
        )

    ttl = title or "AGH main campus & Miasteczko (relative positions, ENU m)"
    fig.update_layout(
        title=dict(text=ttl),
        height=760,
        width=980,
        legend_title_text="place type",
        hovermode="closest",
        xaxis_title="East (m)",
        yaxis_title="North (m)",
        template="plotly_white",
    )
    fig.update_yaxes(scaleanchor="x", scaleratio=1)

    output.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(
        output,
        include_plotlyjs="cdn" if use_cdn else True,
        config=dict(scrollZoom=True),
    )
    print(f"Wrote {output}")
    if open_browser:
        webbrowser.open(output.resolve().as_uri())


def main() -> None:
    ap = argparse.ArgumentParser(description="Plot campus / Miasteczko place positions (ENU metres).")
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Output path (.png matplotlib, .html plotly); default depends on backend.",
    )
    ap.add_argument(
        "--matplotlib",
        action="store_true",
        help="Static PNG via matplotlib (default if neither backend flag is passed).",
    )
    ap.add_argument(
        "--plotly",
        action="store_true",
        help="Interactive HTML via Plotly (pan/zoom/hover).",
    )
    ap.add_argument(
        "--plotly-inline-js",
        action="store_true",
        help="With --plotly, bundle plotly.js in the HTML (~3 MB) instead of CDN.",
    )
    ap.add_argument("--show", action="store_true", help="Show matplotlib window (ignored for --plotly).")
    ap.add_argument(
        "--browser",
        action="store_true",
        help="With --plotly, open the HTML file in the default browser.",
    )
    ap.add_argument("--title", default="", help="Override plot title.")
    args = ap.parse_args()

    get_places()  # validates cache exists
    title = args.title or None

    use_plotly = args.plotly or (not args.matplotlib and args.output and args.output.suffix.lower() == ".html")
    if args.plotly and args.matplotlib:
        ap.error("use either --plotly or --matplotlib, not both")

    if use_plotly:
        out = args.output or _DEFAULT_HTML
        _plot_plotly(
            output=out,
            title=title,
            use_cdn=not args.plotly_inline_js,
            open_browser=args.browser,
        )
        return

    out = args.output or _DEFAULT_PNG
    _plot_matplotlib(output=out, show=args.show, title=title)


if __name__ == "__main__":
    main()
