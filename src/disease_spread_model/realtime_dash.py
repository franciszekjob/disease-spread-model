"""Plotly Dash — live-updating SEIR curves + campus map (real simulation ticks)."""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
from dash import Dash, Input, Output, State, callback, ctx, dcc, html
from plotly.subplots import make_subplots

from disease_spread_model.config import flu_like, with_overrides
from disease_spread_model.geo_viz import plotly_campus_map
from disease_spread_model.model import AGHModel

_MODEL: AGHModel | None = None


def _cfg_from_values(
    *,
    seed: int,
    days: int,
    beta: float,
    rho: float,
    dist: float,
    curfew: float,
    n_seed: int,
    squad_q: bool,
    qc_s: float,
    qc_q: float,
) -> Any:
    return with_overrides(
        flu_like(),
        horizon_hours=int(days) * 24,
        rng_seed=int(seed),
        beta_base_hourly=float(beta),
        rho_online=float(rho),
        social_distancing_factor=float(dist),
        miasteczko_curfew_factor=float(curfew),
        n_seed_exposed=int(n_seed),
        squad_quarantine_enabled=bool(squad_q),
        self_quarantine_compliance=float(qc_s),
        squad_quarantine_compliance=float(qc_q),
    )


def _ensure_model(reset: bool, **kwargs: Any) -> AGHModel:
    global _MODEL
    if reset or _MODEL is None:
        _MODEL = AGHModel(config=_cfg_from_values(**kwargs))
    return _MODEL


def _fig_seir(m: AGHModel) -> go.Figure:
    mv = m.datacollector.model_vars
    t = list(range(len(mv["S"])))
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        row_heights=[0.42, 0.58],
        subplot_titles=("Susceptible / recovered", "Exposed / infectious / quarantine"),
    )
    fig.add_trace(go.Scatter(x=t, y=mv["S"], name="S", line=dict(color="#4e79a7", width=2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=t, y=mv["R"], name="R", line=dict(color="#59a14f", width=2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=t, y=mv["E"], name="E", line=dict(color="#f28e2b", width=2)), row=2, col=1)
    fig.add_trace(go.Scatter(x=t, y=mv["Ia"], name="Ia", line=dict(color="#e15759", width=2)), row=2, col=1)
    fig.add_trace(go.Scatter(x=t, y=mv["Is"], name="Is", line=dict(color="#b07aa1", width=2)), row=2, col=1)
    fig.add_trace(
        go.Scatter(x=t, y=mv["I_total"], name="I total", line=dict(color="#ff6b6b", width=2, dash="dot")),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(x=t, y=mv["quarantined"], name="Quarantined", line=dict(color="#888888", width=1, dash="dash")),
        row=2,
        col=1,
    )
    fig.update_xaxes(title_text="Simulation hour", row=2, col=1)
    fig.update_yaxes(title_text="Count", row=1, col=1)
    fig.update_yaxes(title_text="Count", row=2, col=1)
    fig.update_layout(
        title="Compartments (updates every tick)",
        height=480,
        margin=dict(l=50, r=20, t=80, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=10)),
        paper_bgcolor="#fafafa",
    )
    return fig


def _fig_new_infections(m: AGHModel, window: int = 120) -> go.Figure:
    mv = m.datacollector.model_vars["new_infections"]
    if len(mv) <= 1:
        return go.Figure()
    series = mv[1:]
    w = min(window, len(series))
    tail = series[-w:]
    x0 = len(series) - w
    fig = go.Figure(
        go.Bar(
            x=[x0 + i for i in range(len(tail))],
            y=tail,
            marker_color="#e15759",
            marker_line_width=0,
        )
    )
    fig.update_layout(
        title=f"New infections per hour (last {w} h)",
        title_font_size=14,
        xaxis_title="Hour",
        yaxis_title="New E",
        height=320,
        margin=dict(l=50, r=20, t=50, b=40),
        paper_bgcolor="#fafafa",
    )
    return fig


def build_app() -> Dash:
    app = Dash(__name__)
    app.title = "AGH — epidemic dashboard"

    app.layout = html.Div(
        className="dash-outer",
        style={"fontFamily": "system-ui,sans-serif", "maxWidth": "1600px", "margin": "0 auto", "padding": "12px"},
        children=[
            html.H1("AGH campus — live epidemic dashboard", style={"marginBottom": "0.2em"}),
            html.P(
                "Press Play for automatic hourly steps (faster in wall-clock time with burst + interval). "
                "The campus map is a scatter plot in local E/N metres from coordinates in places.json; "
                "marker size/color = infectious people on site this hour (no basemap tiles).",
                style={"color": "#444", "maxWidth": "900px"},
            ),
            html.Div(
                [
                    html.Button("Play", id="btn-play", n_clicks=0, style=_btn("#2e7d32")),
                    html.Button("Pause", id="btn-pause", n_clicks=0, style=_btn("#c62828")),
                    html.Button("Step +1 h", id="btn-step", n_clicks=0, style=_btn("#1565c0")),
                    html.Button("Reset model", id="btn-reset", n_clicks=0, style=_btn("#6a1b9a")),
                ],
                style={"display": "flex", "gap": "8px", "flexWrap": "wrap", "margin": "12px 0"},
            ),
            html.Div(
                [
                    html.Label("Tick interval (ms) "),
                    dcc.Slider(
                        id="s-interval",
                        min=80,
                        max=1500,
                        step=20,
                        value=300,
                        marks={80: "80", 400: "400", 900: "900", 1500: "1.5s"},
                    ),
                    html.Label("Hours per tick (burst) "),
                    dcc.Slider(id="s-burst", min=1, max=12, step=1, value=2, marks=None),
                ],
                style={"marginBottom": "16px"},
            ),
            html.Hr(),
            html.H3("Scenario (applied on Reset)"),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Days"),
                            dcc.Slider(id="s-days", min=30, max=120, step=5, value=100, marks={30: "30", 100: "100"}),
                            html.Label("RNG seed"),
                            dcc.Input(id="in-seed", type="number", value=42, min=1, max=999999, style={"width": "100px"}),
                        ],
                        style={"flex": "1", "minWidth": "220px"},
                    ),
                    html.Div(
                        [
                            html.Label("β (hourly)"),
                            dcc.Slider(id="s-beta", min=0.1, max=0.8, step=0.02, value=0.42),
                            html.Label("ρ online"),
                            dcc.Slider(id="s-rho", min=0.0, max=1.0, step=0.05, value=0.0),
                            html.Label("δ distancing"),
                            dcc.Slider(id="s-dist", min=0.1, max=1.0, step=0.05, value=1.0),
                            html.Label("τ Miasteczko Thu"),
                            dcc.Slider(id="s-curfew", min=0.0, max=1.0, step=0.05, value=1.0),
                        ],
                        style={"flex": "2", "minWidth": "320px"},
                    ),
                    html.Div(
                        [
                            html.Label("Initial exposed"),
                            dcc.Slider(id="s-nseed", min=1, max=30, step=1, value=5),
                            dcc.Checklist(
                                id="ch-squad",
                                options=[{"label": " Squad quarantine", "value": "on"}],
                                value=["on"],
                                style={"marginTop": "8px"},
                            ),
                            html.Label("Self-Q compliance"),
                            dcc.Slider(id="s-qcs", min=0.0, max=1.0, step=0.05, value=0.75),
                            html.Label("Squad-Q compliance"),
                            dcc.Slider(id="s-qcq", min=0.0, max=1.0, step=0.05, value=0.85),
                        ],
                        style={"flex": "1", "minWidth": "220px"},
                    ),
                ],
                style={"display": "flex", "flexWrap": "wrap", "gap": "20px"},
            ),
            dcc.Store(id="store-playing", data=False),
            dcc.Interval(id="clock", interval=400, n_intervals=0, disabled=True),
            html.Div(id="status", style={"margin": "12px 0", "fontWeight": "600"}),
            html.Div(
                [
                    dcc.Graph(id="g-seir", style={"minWidth": "45%"}),
                    dcc.Graph(id="g-map", style={"minWidth": "45%"}),
                ],
                style={"display": "flex", "flexWrap": "wrap", "gap": "12px", "justifyContent": "space-between"},
            ),
            dcc.Graph(id="g-new"),
        ],
    )

    @callback(
        Output("clock", "interval"),
        Input("s-interval", "value"),
    )
    def set_interval(ms: float | None) -> int:
        return int(ms or 400)

    @callback(
        Output("store-playing", "data"),
        Input("btn-play", "n_clicks"),
        Input("btn-pause", "n_clicks"),
        State("store-playing", "data"),
    )
    def toggle_play(_p, _pause, playing: bool) -> bool:
        tid = ctx.triggered_id
        if tid == "btn-play":
            return True
        if tid == "btn-pause":
            return False
        return bool(playing)

    @callback(
        Output("clock", "disabled"),
        Input("store-playing", "data"),
    )
    def clock_on(play: bool) -> bool:
        return not play

    @callback(
        Output("g-seir", "figure"),
        Output("g-map", "figure"),
        Output("g-new", "figure"),
        Output("status", "children"),
        Input("clock", "n_intervals"),
        Input("btn-step", "n_clicks"),
        Input("btn-reset", "n_clicks"),
        State("store-playing", "data"),
        State("s-burst", "value"),
        State("in-seed", "value"),
        State("s-days", "value"),
        State("s-beta", "value"),
        State("s-rho", "value"),
        State("s-dist", "value"),
        State("s-curfew", "value"),
        State("s-nseed", "value"),
        State("ch-squad", "value"),
        State("s-qcs", "value"),
        State("s-qcq", "value"),
    )
    def update_figs(
        _tick,
        _step,
        _reset,
        playing: bool,
        burst,
        seed,
        days,
        beta,
        rho,
        dist,
        curfew,
        n_seed,
        squad_v,
        qc_s,
        qc_q,
    ) -> tuple[go.Figure, go.Figure, go.Figure, str]:
        tid = ctx.triggered_id
        reset = tid == "btn-reset"
        squad_on = squad_v is not None and "on" in squad_v
        m = _ensure_model(
            reset,
            seed=int(seed or 42),
            days=int(days or 100),
            beta=float(beta or 0.42),
            rho=float(rho or 0),
            dist=float(dist or 1),
            curfew=float(curfew or 1),
            n_seed=int(n_seed or 5),
            squad_q=squad_on,
            qc_s=float(qc_s or 0.75),
            qc_q=float(qc_q or 0.85),
        )

        lim = m.cfg.horizon_hours
        burst_n = max(1, int(burst or 1))
        if tid == "clock" and playing:
            for _ in range(burst_n):
                if m.hour_idx >= lim:
                    break
                m.step()
        elif tid == "btn-step":
            if m.hour_idx < lim:
                m.step()

        s, e, ia, iss, r, q = m._counts()
        itot = ia + iss
        day = m.hour_idx // 24
        hr = m.hour_idx % 24
        wd = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][day % 7]
        stat = (
            f"Hour {m.hour_idx} / {lim}  ·  Cal. {wd} {hr:02d}:00 (day {day})  ·  "
            f"S={s:,} E={e:,} Ia={ia:,} Is={iss:,} (I={itot:,}) R={r:,} Q={q:,}  ·  "
            f"{'Playing' if playing and tid == 'clock' else 'Idle / step'}"
        )
        if m.hour_idx >= lim:
            stat += " — **horizon reached** (Reset to rerun)."

        fmap = plotly_campus_map(
            m.campus,
            m.last_infectious_by_place,
            title="Campus map — infectious counts on site",
            subtitle=f"Simulation hour {m.hour_idx} · places from AGH dataset",
        )
        return _fig_seir(m), fmap, _fig_new_infections(m), stat

    return app


def _btn(bg: str) -> dict[str, Any]:
    return {
        "backgroundColor": bg,
        "color": "white",
        "border": "none",
        "padding": "10px 18px",
        "borderRadius": "8px",
        "cursor": "pointer",
        "fontWeight": "600",
    }


def main(host: str = "127.0.0.1", port: int = 8050, debug: bool = False) -> None:
    app = build_app()
    app.run(host=host, port=port, debug=debug)
