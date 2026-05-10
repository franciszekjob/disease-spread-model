from __future__ import annotations

import argparse
from pathlib import Path

from .batch import run_batch_experiment
from .config import SimulationConfig
from .ui import create_server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Symulacja rozprzestrzeniania chorob na AGH")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    web_parser = subparsers.add_parser("web", help="Uruchom interfejs web Mesa")
    web_parser.add_argument("--scenario", type=Path, default=None, help="Scenariusz YAML")
    web_parser.add_argument("--port", type=int, default=8521, help="Port serwera Mesa")

    batch_parser = subparsers.add_parser("batch", help="Uruchom eksperyment batch")
    batch_parser.add_argument("--scenario", type=Path, required=True, help="Scenariusz YAML")
    batch_parser.add_argument("--repetitions", type=int, default=None, help="Liczba powtorzen")
    batch_parser.add_argument("--output", type=Path, default=None, help="Sciezka CSV")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.mode == "web":
        config = SimulationConfig.from_yaml(args.scenario) if args.scenario else SimulationConfig()
        server = create_server(config=config, port=args.port)
        server.launch(open_browser=False)
        return 0

    rows, summary = run_batch_experiment(
        scenario_path=args.scenario,
        repetitions=args.repetitions,
        output_csv=args.output,
    )
    print(f"Zapisano {len(rows)} uruchomien do CSV.")
    for key, value in summary.items():
        print(f"{key}: {value:.2f}")
    return 0
