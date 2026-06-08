"""Mesa ModularServer: multiple Chart.js panels + campus stats (step/run in browser)."""

from __future__ import annotations

from mesa.visualization import ChartModule, ModularServer, Slider


def campus_report(m) -> str:  # noqa: ANN001
    lines = [
        f"Hour {m.hour_idx} | scheduler steps {m.schedule.steps}",
        "Cumulative transmission events by setting:",
    ]
    for k, v in sorted(m.infections_by_kind.items(), key=lambda x: -x[1])[:10]:
        lines.append(f"  {k}: {v}")
    s, e, ia, iss, r, q = m._counts()
    lines.append(f"Compartments S={s} E={e} Ia={ia} Is={iss} R={r} Q={q}")
    return "\n".join(lines)


def make_server(port: int | None = 8765) -> ModularServer:
    from disease_spread_model.model import AGHModel

    chart_compartments = ChartModule(
        [
            {"Label": "S", "Color": "#4e79a7"},
            {"Label": "E", "Color": "#f28e2b"},
            {"Label": "Ia", "Color": "#e15759"},
            {"Label": "Is", "Color": "#b07aa1"},
            {"Label": "I_total", "Color": "#ff4444"},
            {"Label": "R", "Color": "#59a14f"},
            {"Label": "quarantined", "Color": "#888888"},
        ],
        data_collector_name="datacollector",
        canvas_height=220,
        canvas_width=600,
    )
    chart_epidemic = ChartModule(
        [
            {"Label": "new_infections", "Color": "#c0392b"},
        ],
        data_collector_name="datacollector",
        canvas_height=180,
        canvas_width=600,
    )

    return ModularServer(
        AGHModel,
        [chart_compartments, chart_epidemic, campus_report],
        name="AGH Campus Disease Spread (Mesa)",
        model_params={
            "seed": Slider("RNG seed", value=42, min_value=1, max_value=99999, step=1),
            "beta_base_hourly": Slider(
                "β base (hourly)",
                value=0.42,
                min_value=0.05,
                max_value=0.80,
                step=0.01,
            ),
            "rho_online": Slider(
                "Online lecture probability",
                value=0.0,
                min_value=0.0,
                max_value=1.0,
                step=0.05,
            ),
        },
        port=port,
    )


def main() -> None:
    make_server().launch()


if __name__ == "__main__":
    main()
