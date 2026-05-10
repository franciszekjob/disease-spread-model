"""Launch the Plotly Dash realtime dashboard (`agh-dashboard`)."""

from __future__ import annotations


def main() -> None:
    from disease_spread_model.realtime_dash import main as run_dash

    run_dash()


if __name__ == "__main__":
    main()
