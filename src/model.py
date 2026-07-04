from __future__ import annotations

import mesa
from mesa.datacollection import DataCollector

from src.agents import DRTVehicle, MainLineVehicle, PassengerAgent, PassengerState
from src.algorithms import find_optimal_drt_pickup
from src.metrics import SimulationMetrics
from src.network import NetworkData, build_network, nearest_station, reachable_destinations, route_serves_trip
from src.predictor import PredictorBundle, train_predictor


def _coerce_params(kwargs: dict) -> dict:
    int_keys = (
        "num_passengers", "num_drt", "num_main_line", "main_line_capacity",
        "grid_rows", "grid_cols", "arterial_spacing", "ring_size", "num_spokes",
        "nodes_per_spoke", "predictor_epochs", "predictor_hidden_dim", "osmnx_dist_m", "seed",
    )
    float_keys = ("alpha", "beta", "gamma", "max_radius_euclidean", "predictor_lr")
    result = dict(kwargs)
    for key in int_keys:
        if key in result and result[key] is not None:
            result[key] = int(result[key])
    for key in float_keys:
        if key in result and result[key] is not None:
            result[key] = float(result[key])
    if "use_predictor" in result:
        result["use_predictor"] = bool(result["use_predictor"])
    if "network_type" in result:
        result["network_type"] = str(result["network_type"]).strip().lower()
    return result


class TransportModel(mesa.Model):
    def __init__(
        self,
        num_passengers: int = 50,
        num_drt: int = 5,
        num_main_line: int = 4,
        main_line_capacity: int = 20,
        spawn_mode: str = "predictor",
        alpha: float = 1.5,
        beta: float = 1.0,
        gamma: float = 5.0,
        max_radius_euclidean: float = 2.5,
        use_predictor: bool = True,
        predictor_epochs: int = 80,
        predictor_hidden_dim: int = 64,
        predictor_lr: float = 0.001,
        network_type: str = "city",
        grid_rows: int = 12,
        grid_cols: int = 12,
        arterial_spacing: int = 3,
        ring_size: int = 8,
        num_spokes: int = 8,
        nodes_per_spoke: int = 1,
        osmnx_place: str = "Krakow, Poland",
        osmnx_dist_m: int = 4000,
        seed: int = 42,
        **_,
    ):
        params = _coerce_params(locals())
        params.pop("self", None)
        params.pop("_", None)

        super().__init__(seed=params["seed"])
        self.num_passengers = params["num_passengers"]
        self.num_drt = params["num_drt"]
        self.num_main_line = params["num_main_line"]
        self.main_line_capacity = params["main_line_capacity"]
        self.spawn_mode = params["spawn_mode"]
        self.alpha = params["alpha"]
        self.beta = params["beta"]
        self.gamma = params["gamma"]
        self.max_radius_euclidean = params["max_radius_euclidean"]
        self.use_predictor = params["use_predictor"]
        self.network_type = params["network_type"]
        self.current_step = 0
        self.spawned_passengers = 0
        self._next_passenger_id = 0

        network_data: NetworkData = build_network(
            network_type=params["network_type"],
            grid_rows=params["grid_rows"],
            grid_cols=params["grid_cols"],
            arterial_spacing=params["arterial_spacing"],
            ring_size=params["ring_size"],
            num_spokes=params["num_spokes"],
            nodes_per_spoke=params["nodes_per_spoke"],
            num_main_lines=params["num_main_line"],
            osmnx_place=params["osmnx_place"],
            osmnx_dist_m=params["osmnx_dist_m"],
            seed=params["seed"],
        )
        self.network_data = network_data
        self.G = network_data.graph
        self.coords = network_data.coords
        self.hub_nodes = network_data.hub_nodes
        self.spoke_nodes = network_data.spoke_nodes
        self.spoke_home_hub = network_data.spoke_home_hub
        self.main_line_routes = network_data.main_line_routes[: self.num_main_line]
        self.main_line_paths = network_data.main_line_paths[: self.num_main_line]
        self.line_names = network_data.line_names[: self.num_main_line]
        self.map_scale = network_data.map_scale

        while len(self.main_line_paths) < self.num_main_line and network_data.main_line_paths:
            idx = len(self.main_line_paths) % len(network_data.main_line_paths)
            self.main_line_paths.append(network_data.main_line_paths[idx])
            self.main_line_routes.append(network_data.main_line_routes[idx])
            self.line_names.append(
                network_data.line_names[idx] if idx < len(network_data.line_names) else f"Linia {idx + 1}"
            )

        self.drt_radius = max(
            self.max_radius_euclidean,
            self.map_scale * 0.5 if self.network_type in ("city", "osmnx") else self.max_radius_euclidean,
        )

        self.predictor: PredictorBundle | None = None
        if self.use_predictor:
            self.predictor = train_predictor(
                node_ids=self.hub_nodes,
                hidden_dim=params["predictor_hidden_dim"],
                epochs=params["predictor_epochs"],
                learning_rate=params["predictor_lr"],
                seed=params["seed"],
            )

        self.metrics = SimulationMetrics()
        self.grid = mesa.space.NetworkGrid(self.G)
        self.schedule = mesa.time.RandomActivation(self)
        self.datacollector = DataCollector(
            model_reporters={
                "Oczekujacy_DRT": lambda m: m._count_passengers(PassengerState.WAITING),
                "W_DRT": lambda m: m._count_passengers(PassengerState.DRT_TRAVEL)
                + m._count_passengers(PassengerState.DRT_PICKUP),
                "Na_wezle": lambda m: m._count_passengers(PassengerState.AT_HUB),
                "W_pociagu": lambda m: m._count_on_main_line(),
                "Ukonczone": lambda m: len(m.metrics.arrival_records),
            }
        )

        self._place_drt_fleet()
        self._place_main_line_fleet()

        initial_spawn = self.num_passengers if self.spawn_mode == "fixed" else max(self.num_passengers // 4, 5)
        for _ in range(initial_spawn):
            self._spawn_passenger()

        self.datacollector.collect(self)

    def _place_drt_fleet(self) -> None:
        parking_nodes = self.spoke_nodes if self.spoke_nodes else self.hub_nodes
        if not parking_nodes:
            parking_nodes = list(self.G.nodes)

        chosen_nodes: list[int] = []
        pool = list(parking_nodes)
        self.random.shuffle(pool)
        for node in pool:
            if len(chosen_nodes) >= self.num_drt:
                break
            chosen_nodes.append(node)

        while len(chosen_nodes) < self.num_drt:
            chosen_nodes.append(self.random.choice(parking_nodes))

        for i in range(self.num_drt):
            vehicle = DRTVehicle(1000 + i, self)
            vehicle.label = f"DRT-{i + 1}"
            self.schedule.add(vehicle)
            self.grid.place_agent(vehicle, chosen_nodes[i])

    def _place_main_line_fleet(self) -> None:
        for i in range(self.num_main_line):
            path = self.main_line_paths[i % len(self.main_line_paths)]
            stations = self.main_line_routes[i % len(self.main_line_routes)]
            train = MainLineVehicle(2000 + i, self, path=path, stations=stations, line_id=i)
            train.label = self.line_names[i] if i < len(self.line_names) else f"Linia {i + 1}"
            self.schedule.add(train)
            self.grid.place_agent(train, path[0])

    def count_drt(self) -> int:
        return sum(1 for a in self.schedule.agents if isinstance(a, DRTVehicle))

    def count_main_lines(self) -> int:
        return sum(1 for a in self.schedule.agents if isinstance(a, MainLineVehicle))

    def _count_passengers(self, state: PassengerState) -> int:
        return sum(
            1
            for agent in self.schedule.agents
            if isinstance(agent, PassengerAgent) and agent.state == state
        )

    def _count_on_main_line(self) -> int:
        return sum(
            len(agent.passengers)
            for agent in self.schedule.agents
            if isinstance(agent, MainLineVehicle)
        )

    def passengers_by_state(self) -> dict[str, int]:
        counts = {state.value: 0 for state in PassengerState}
        for agent in self.schedule.agents:
            if isinstance(agent, PassengerAgent):
                counts[agent.state.value] += 1
        return counts

    def node_occupancy(self) -> dict[int, dict[str, int]]:
        """Liczba pasażerów na węźle wg stanu (tylko ci widoczni na mapie)."""
        occupancy: dict[int, dict[str, int]] = {}
        for agent in self.schedule.agents:
            if not isinstance(agent, PassengerAgent):
                continue
            if agent.state not in (
                PassengerState.WAITING,
                PassengerState.AT_HUB,
                PassengerState.DRT_PICKUP,
                PassengerState.DRT_TRAVEL,
            ):
                continue
            node = agent.pos
            if node is None:
                continue
            bucket = occupancy.setdefault(
                node,
                {"waiting": 0, "awaiting_pickup": 0, "at_hub": 0, "in_drt": 0},
            )
            if agent.state == PassengerState.WAITING:
                bucket["waiting"] += 1
            elif agent.state == PassengerState.DRT_PICKUP:
                bucket["awaiting_pickup"] += 1
            elif agent.state == PassengerState.AT_HUB:
                bucket["at_hub"] += 1
            elif agent.state == PassengerState.DRT_TRAVEL:
                bucket["in_drt"] += 1
        return occupancy

    def count_active_passengers(self) -> int:
        return sum(1 for agent in self.schedule.agents if isinstance(agent, PassengerAgent))

    def passengers_on_nodes(self) -> int:
        return sum(sum(counts.values()) for counts in self.node_occupancy().values())

    def passenger_flow_summary(self) -> dict[str, int]:
        return {
            "limit": self.num_passengers,
            "spawned": self.spawned_passengers,
            "active": self.count_active_passengers(),
            "on_nodes": self.passengers_on_nodes(),
            "in_trains": self._count_on_main_line(),
            "arrived": len(self.metrics.arrival_records),
        }

    def drt_fleet_summary(self) -> list[tuple[str, int, str]]:
        rows: list[tuple[str, int, str]] = []
        for agent in self.schedule.agents:
            if isinstance(agent, DRTVehicle):
                mode = {"idle": "postój", "to_pickup": "→ odbiór", "to_hub": "→ stacja"}.get(agent.mode, agent.mode)
                rows.append((agent.label, agent.pos, mode))
        rows.sort(key=lambda row: row[0])
        return rows

    def main_line_occupancy(self) -> list[tuple[str, int, int]]:
        rows: list[tuple[str, int, int]] = []
        for agent in self.schedule.agents:
            if isinstance(agent, MainLineVehicle):
                rows.append((agent.label, len(agent.passengers), agent.available_capacity))
        return rows

    def _pick_line_for_trip(self, transfer_hub: int, destination_hub: int) -> int:
        for idx, path in enumerate(self.main_line_paths):
            if route_serves_trip(path, transfer_hub, destination_hub):
                return idx
        return 0

    def _spawn_passenger(self) -> None:
        if self.spawned_passengers >= self.num_passengers:
            return

        hour = (self.current_step // 10) % 24
        origin_node = self.random.choice(self.spoke_nodes) if self.spoke_nodes else self.random.choice(self.hub_nodes)
        transfer_hub = nearest_station(self.G, self.coords, origin_node, self.hub_nodes)

        if self.spawn_mode == "predictor" and self.predictor is not None:
            demand = self.predictor.predict_hourly_demand(hour)
            self.metrics.record_predicted_demand(self.current_step, hour, demand)

        destinations = reachable_destinations(self.network_data, transfer_hub)
        destination_hub = self.random.choice(destinations)
        line_id = self._pick_line_for_trip(transfer_hub, destination_hub)

        passenger = PassengerAgent(
            self._next_passenger_id,
            self,
            origin_node,
            transfer_hub,
            destination_hub,
            line_id,
        )
        self._next_passenger_id += 1
        self.spawned_passengers += 1
        self.schedule.add(passenger)
        self.grid.place_agent(passenger, origin_node)
        self.metrics.record_actual_spawn(self.current_step, hour, transfer_hub)

    def _maybe_spawn_from_predictor(self) -> None:
        if self.spawned_passengers >= self.num_passengers:
            return
        if self.spawn_mode != "predictor" or self.predictor is None:
            return

        hour = (self.current_step // 10) % 24
        if self.current_step % 10 != 0:
            return

        target = self.predictor.spawn_count(
            hour,
            scale=self.num_passengers / max(self.predictor.mean_demand * len(self.hub_nodes), 1.0),
        )
        to_spawn = min(target // 8, self.num_passengers - self.spawned_passengers)
        for _ in range(max(to_spawn, 1)):
            if self.spawned_passengers >= self.num_passengers:
                break
            self._spawn_passenger()

    def _assign_drt(self) -> None:
        waiting = [
            agent
            for agent in self.schedule.agents
            if isinstance(agent, PassengerAgent) and agent.state == PassengerState.WAITING
        ]
        idle_vehicles = [agent for agent in self.schedule.agents if isinstance(agent, DRTVehicle) and agent.is_idle]

        for passenger in waiting:
            if not idle_vehicles:
                break
            vehicle = find_optimal_drt_pickup(
                passenger.pos,
                idle_vehicles,
                self.coords,
                self.drt_radius,
            )
            if vehicle is None:
                continue

            passenger.state = PassengerState.DRT_PICKUP
            passenger.assigned_drt = vehicle
            vehicle.passenger = passenger
            vehicle.target_node = passenger.pos
            vehicle.mode = "to_pickup"
            idle_vehicles.remove(vehicle)

    def step(self) -> None:
        self.current_step += 1
        self._maybe_spawn_from_predictor()
        self._assign_drt()
        self.schedule.step()

        self.metrics.record_step(
            step=self.current_step,
            waiting=self._count_passengers(PassengerState.WAITING),
            drt_busy=sum(1 for a in self.schedule.agents if isinstance(a, DRTVehicle) and not a.is_idle),
            main_line_load=self._count_on_main_line(),
            arrived=len(self.metrics.arrival_records),
            avg_t_total=0.0,
        )
        self.datacollector.collect(self)

    def network_summary(self) -> str:
        routes = ", ".join(
            f"{name} ({len(route)} przyst.)"
            for name, route in zip(self.line_names, self.main_line_routes)
        )
        return (
            f"Typ: {self.network_data.network_kind} | "
            f"Skrzyżowania: {self.G.number_of_nodes()} | "
            f"DRT: {self.count_drt()} | Linie: {self.count_main_lines()} | "
            f"Stacje główne: {len(self.hub_nodes)} | Osiedla: {len(self.spoke_nodes)} | {routes}"
        )
