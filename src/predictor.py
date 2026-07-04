from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset


class DemandNet(nn.Module):
    """Sieć neuronowa estymująca popyt w węzłach przesiadkowych."""

    def __init__(self, input_dim: int, hidden_dim: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
            nn.Softplus(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@dataclass
class PredictorBundle:
    model: DemandNet
    node_ids: list[int]
    mean_demand: float

    def predict_hourly_demand(self, hour: int) -> dict[int, float]:
        hour = hour % 24
        hour_sin = math.sin(2 * math.pi * hour / 24)
        hour_cos = math.cos(2 * math.pi * hour / 24)
        predictions: dict[int, float] = {}

        self.model.eval()
        with torch.no_grad():
            for node in self.node_ids:
                node_sin = math.sin(2 * math.pi * node / max(len(self.node_ids), 1))
                node_cos = math.cos(2 * math.pi * node / max(len(self.node_ids), 1))
                features = torch.tensor(
                    [[node_sin, node_cos, hour_sin, hour_cos, float(node)]],
                    dtype=torch.float32,
                )
                value = float(self.model(features).item())
                predictions[node] = max(value, 0.0)
        return predictions

    def spawn_count(self, hour: int, scale: float = 1.0) -> int:
        demand = self.predict_hourly_demand(hour)
        total = sum(demand.values())
        return max(int(round(total * scale)), 1)


def _generate_synthetic_training_data(
    node_ids: list[int],
    samples: int = 2000,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    rows: list[list[float]] = []
    targets: list[float] = []

    for _ in range(samples):
        node = int(rng.choice(node_ids))
        hour = int(rng.integers(0, 24))
        node_sin = math.sin(2 * math.pi * node / max(len(node_ids), 1))
        node_cos = math.cos(2 * math.pi * node / max(len(node_ids), 1))
        hour_sin = math.sin(2 * math.pi * hour / 24)
        hour_cos = math.cos(2 * math.pi * hour / 24)

        rush = 1.0
        if hour in (7, 8, 9, 16, 17, 18):
            rush = 2.2
        elif hour in (0, 1, 2, 3, 4, 5):
            rush = 0.4

        hub_factor = 1.0 + 0.15 * (node % 3)
        noise = float(rng.normal(0, 0.3))
        demand = max(rush * hub_factor + noise, 0.05)

        rows.append([node_sin, node_cos, hour_sin, hour_cos, float(node)])
        targets.append(demand)

    return np.array(rows, dtype=np.float32), np.array(targets, dtype=np.float32).reshape(-1, 1)


def train_predictor(
    node_ids: list[int],
    hidden_dim: int = 64,
    epochs: int = 80,
    learning_rate: float = 0.001,
    seed: int = 42,
) -> PredictorBundle:
    features, targets = _generate_synthetic_training_data(node_ids, seed=seed)
    dataset = TensorDataset(torch.from_numpy(features), torch.from_numpy(targets))
    loader = DataLoader(dataset, batch_size=64, shuffle=True)

    model = DemandNet(input_dim=features.shape[1], hidden_dim=hidden_dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(epochs):
        for batch_x, batch_y in loader:
            optimizer.zero_grad()
            preds = model(batch_x)
            loss = loss_fn(preds, batch_y)
            loss.backward()
            optimizer.step()

    mean_demand = float(targets.mean())
    return PredictorBundle(model=model, node_ids=node_ids, mean_demand=mean_demand)
