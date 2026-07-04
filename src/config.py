from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class SimulationConfig:
    steps: int = 200
    seed: int = 42


@dataclass
class AgentsConfig:
    num_passengers: int = 50
    num_drt: int = 5
    num_main_line: int = 4
    main_line_capacity: int = 20
    spawn_mode: str = "predictor"


@dataclass
class NetworkConfig:
    type: str = "city"
    grid_rows: int = 12
    grid_cols: int = 12
    arterial_spacing: int = 3
    ring_size: int = 8
    num_spokes: int = 8
    nodes_per_spoke: int = 1
    osmnx_place: str = "Krakow, Poland"
    osmnx_dist_m: int = 4000


@dataclass
class CostConfig:
    alpha: float = 1.5
    beta: float = 1.0
    gamma: float = 5.0


@dataclass
class DRTConfig:
    max_radius_euclidean: float = 2.5


@dataclass
class PredictorConfig:
    enabled: bool = True
    train_epochs: int = 80
    hidden_dim: int = 64
    learning_rate: float = 0.001


@dataclass
class OutputConfig:
    dir: str = "output"


@dataclass
class AppConfig:
    simulation: SimulationConfig = field(default_factory=SimulationConfig)
    agents: AgentsConfig = field(default_factory=AgentsConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    cost: CostConfig = field(default_factory=CostConfig)
    drt: DRTConfig = field(default_factory=DRTConfig)
    predictor: PredictorConfig = field(default_factory=PredictorConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    experiments: list[dict[str, Any]] = field(default_factory=list)

    def to_model_kwargs(self) -> dict[str, Any]:
        return {
            "num_passengers": self.agents.num_passengers,
            "num_drt": self.agents.num_drt,
            "num_main_line": self.agents.num_main_line,
            "main_line_capacity": self.agents.main_line_capacity,
            "spawn_mode": self.agents.spawn_mode,
            "alpha": self.cost.alpha,
            "beta": self.cost.beta,
            "gamma": self.cost.gamma,
            "max_radius_euclidean": self.drt.max_radius_euclidean,
            "use_predictor": self.predictor.enabled,
            "predictor_epochs": self.predictor.train_epochs,
            "predictor_hidden_dim": self.predictor.hidden_dim,
            "predictor_lr": self.predictor.learning_rate,
            "network_type": self.network.type,
            "grid_rows": self.network.grid_rows,
            "grid_cols": self.network.grid_cols,
            "arterial_spacing": self.network.arterial_spacing,
            "ring_size": self.network.ring_size,
            "num_spokes": self.network.num_spokes,
            "nodes_per_spoke": self.network.nodes_per_spoke,
            "osmnx_place": self.network.osmnx_place,
            "osmnx_dist_m": self.network.osmnx_dist_m,
            "seed": self.simulation.seed,
        }


def _merge_dict(base: dict, override: dict) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge_dict(result[key], value)
        else:
            result[key] = value
    return result


def _dict_to_config(data: dict[str, Any]) -> AppConfig:
    return AppConfig(
        simulation=SimulationConfig(**data.get("simulation", {})),
        agents=AgentsConfig(**data.get("agents", {})),
        network=NetworkConfig(**data.get("network", {})),
        cost=CostConfig(**data.get("cost", {})),
        drt=DRTConfig(**data.get("drt", {})),
        predictor=PredictorConfig(**data.get("predictor", {})),
        output=OutputConfig(**data.get("output", {})),
        experiments=data.get("experiments", []),
    )


def load_config(path: str | Path | None = None, overrides: dict[str, Any] | None = None) -> AppConfig:
    data: dict[str, Any] = {}
    if path is not None:
        config_path = Path(path)
        with config_path.open(encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
    if overrides:
        data = _merge_dict(data, overrides)
    return _dict_to_config(data)


def default_config_path() -> Path:
    return Path(__file__).resolve().parent.parent / "config" / "default.yaml"
