from __future__ import annotations

import argparse
from pathlib import Path

from src.config import default_config_path, load_config
from src.model import TransportModel
from src.reports import generate_report, save_summary_table


def run_single_experiment(config_path: Path | None, overrides: dict | None, name: str) -> dict:
    config = load_config(config_path, overrides=overrides)
    kwargs = config.to_model_kwargs()
    model = TransportModel(**kwargs)

    for _ in range(config.simulation.steps):
        model.step()

    return generate_report(model, experiment_name=name, output_dir=config.output.dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Uruchom eksperymenty symulacji transportu")
    parser.add_argument("--config", type=Path, default=default_config_path(), help="Ścieżka do pliku YAML")
    parser.add_argument("--name", type=str, default=None, help="Nazwa pojedynczego eksperymentu")
    parser.add_argument("--steps", type=int, default=None, help="Nadpisanie liczby kroków")
    parser.add_argument("--passengers", type=int, default=None, help="Nadpisanie liczby pasażerów")
    parser.add_argument("--drt", type=int, default=None, help="Nadpisanie liczby DRT")
    args = parser.parse_args()

    overrides: dict = {}
    if args.steps is not None:
        overrides.setdefault("simulation", {})["steps"] = args.steps
    if args.passengers is not None:
        overrides.setdefault("agents", {})["num_passengers"] = args.passengers
    if args.drt is not None:
        overrides.setdefault("agents", {})["num_drt"] = args.drt

    config = load_config(args.config, overrides=overrides)
    summaries: list[dict] = []

    if args.name:
        summaries.append(run_single_experiment(args.config, overrides, args.name))
    elif config.experiments:
        for experiment in config.experiments:
            exp_name = experiment.get("name", "experiment")
            exp_overrides = overrides.copy()
            for key, value in experiment.items():
                if key == "name":
                    continue
                exp_overrides[key] = value
            summaries.append(run_single_experiment(args.config, exp_overrides, exp_name))
    else:
        summaries.append(run_single_experiment(args.config, overrides, "default"))

    output_dir = Path(config.output.dir)
    save_summary_table(summaries, output_dir)
    print(f"Zapisano wyniki w katalogu: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
