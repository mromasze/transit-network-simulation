from pathlib import Path

from src.config import load_config
from src.model import TransportModel
from src.reports import generate_report, save_summary_table


def test_generate_report_outputs(tmp_path: Path):
    config = load_config(overrides={"simulation": {"steps": 40, "seed": 1}, "agents": {"num_passengers": 15}})
    model = TransportModel(**config.to_model_kwargs())
    for _ in range(config.simulation.steps):
        model.step()

    summary = generate_report(model, "test_run", tmp_path)
    assert summary["experiment"] == "test_run"
    assert (tmp_path / "test_run" / "steps.csv").exists()
    assert (tmp_path / "test_run" / "simulation_timeseries.png").exists()

    table_path = save_summary_table([summary], tmp_path)
    assert table_path.exists()
