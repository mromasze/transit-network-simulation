from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class SimulationMetrics:
    step_records: list[dict] = field(default_factory=list)
    arrival_records: list[dict] = field(default_factory=list)
    predicted_demand_records: list[dict] = field(default_factory=list)
    actual_spawn_records: list[dict] = field(default_factory=list)
    transfer_count: int = 0

    def record_step(
        self,
        step: int,
        waiting: int,
        drt_busy: int,
        main_line_load: int,
        arrived: int,
        avg_t_total: float,
    ) -> None:
        self.step_records.append(
            {
                "step": step,
                "waiting": waiting,
                "drt_busy": drt_busy,
                "main_line_load": main_line_load,
                "arrived": arrived,
                "avg_t_total": avg_t_total,
            }
        )

    def record_transfer(self, passenger_id: int) -> None:
        self.transfer_count += 1
        _ = passenger_id

    def record_arrival(self, passenger) -> None:
        self.arrival_records.append(
            {
                "passenger_id": passenger.unique_id,
                "origin_node": passenger.origin_node,
                "transfer_hub": passenger.transfer_hub,
                "destination_hub": passenger.destination_hub,
                "t_wait": passenger.t_wait,
                "t_travel": passenger.t_travel,
                "transfers": passenger.transfers,
                "t_total": passenger.t_total,
            }
        )

    def record_predicted_demand(self, step: int, hour: int, demand: dict[int, float]) -> None:
        for node, value in demand.items():
            self.predicted_demand_records.append(
                {"step": step, "hour": hour, "node": node, "predicted_demand": value}
            )

    def record_actual_spawn(self, step: int, hour: int, node: int) -> None:
        self.actual_spawn_records.append({"step": step, "hour": hour, "node": node, "count": 1})

    def steps_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self.step_records)

    def arrivals_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self.arrival_records)

    def demand_comparison_dataframe(self) -> pd.DataFrame:
        predicted = pd.DataFrame(self.predicted_demand_records)
        actual = pd.DataFrame(self.actual_spawn_records)
        if predicted.empty:
            return pd.DataFrame()
        if actual.empty:
            predicted["actual_demand"] = 0.0
            return predicted

        actual_grouped = (
            actual.groupby(["step", "hour", "node"], as_index=False)["count"].sum().rename(columns={"count": "actual_demand"})
        )
        return predicted.merge(actual_grouped, on=["step", "hour", "node"], how="left").fillna({"actual_demand": 0.0})

    def summary(self) -> dict:
        arrivals = self.arrivals_dataframe()
        if arrivals.empty:
            return {
                "completed_trips": 0,
                "avg_t_total": 0.0,
                "avg_t_wait": 0.0,
                "avg_t_travel": 0.0,
                "avg_transfers": 0.0,
                "transfer_count": self.transfer_count,
            }

        return {
            "completed_trips": int(len(arrivals)),
            "avg_t_total": float(arrivals["t_total"].mean()),
            "avg_t_wait": float(arrivals["t_wait"].mean()),
            "avg_t_travel": float(arrivals["t_travel"].mean()),
            "avg_transfers": float(arrivals["transfers"].mean()),
            "transfer_count": int(self.transfer_count),
        }
