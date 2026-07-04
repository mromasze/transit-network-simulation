from __future__ import annotations

from enum import Enum

import mesa

from src.algorithms import shortest_path_next_node
from src.network import route_serves_trip


class PassengerState(str, Enum):
    WAITING = "waiting"
    DRT_PICKUP = "drt_pickup"
    DRT_TRAVEL = "drt_travel"
    AT_HUB = "at_hub"
    MAIN_LINE_TRAVEL = "main_line_travel"
    ARRIVED = "arrived"


PASSENGER_STATE_LABELS = {
    PassengerState.WAITING: "Oczekiwanie na DRT (na osiedlu)",
    PassengerState.DRT_PICKUP: "Dojazd DRT po pasażera",
    PassengerState.DRT_TRAVEL: "Przejazd DRT do węzła przesiadkowego",
    PassengerState.AT_HUB: "Na węźle przesiadkowym – czeka na linię główną",
    PassengerState.MAIN_LINE_TRAVEL: "W pociągu linii głównej",
    PassengerState.ARRIVED: "Dotarł do celu",
}


class PassengerAgent(mesa.Agent):
    def __init__(self, unique_id, model, origin_node: int, transfer_hub: int, destination_hub: int, line_id: int):
        super().__init__(unique_id, model)
        self.origin_node = origin_node
        self.transfer_hub = transfer_hub
        self.destination_hub = destination_hub
        self.line_id = line_id
        self.state = PassengerState.WAITING
        self.t_wait = 0
        self.t_travel = 0
        self.transfers = 0
        self.t_total = 0.0
        self.assigned_drt = None
        self.assigned_main_line = None

    def update_total_cost(self) -> None:
        alpha = self.model.alpha
        beta = self.model.beta
        gamma = self.model.gamma
        self.t_total = (alpha * self.t_wait) + (beta * self.t_travel) + (self.transfers * gamma)

    def step(self) -> None:
        if self.state == PassengerState.WAITING:
            self.t_wait += 1
        elif self.state in (PassengerState.DRT_PICKUP, PassengerState.DRT_TRAVEL, PassengerState.MAIN_LINE_TRAVEL):
            self.t_travel += 1
        elif self.state == PassengerState.AT_HUB:
            self.t_wait += 1

        self.update_total_cost()


class DRTVehicle(mesa.Agent):
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)
        self.target_node: int | None = None
        self.passenger: PassengerAgent | None = None
        self.mode: str = "idle"
        self.label: str = "DRT"

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle" and self.target_node is None

    def step(self) -> None:
        if self.target_node is None:
            return

        passenger = self.passenger

        if self.pos != self.target_node:
            next_node = shortest_path_next_node(self.model.G, self.pos, self.target_node)
            if next_node is not None:
                self.model.grid.move_agent(self, next_node)
                if passenger is not None and passenger.state == PassengerState.DRT_TRAVEL:
                    self.model.grid.move_agent(passenger, next_node)
            return

        if passenger is None:
            self.target_node = None
            self.mode = "idle"
            return

        if self.mode == "to_pickup" and self.pos == passenger.pos:
            passenger.state = PassengerState.DRT_TRAVEL
            self.mode = "to_hub"
            self.target_node = passenger.transfer_hub
            return

        if self.mode == "to_hub" and self.pos == passenger.transfer_hub:
            self.model.grid.move_agent(passenger, self.pos)
            passenger.state = PassengerState.AT_HUB
            passenger.transfers += 1
            passenger.assigned_drt = None
            self.passenger = None
            self.target_node = None
            self.mode = "idle"
            self.model.metrics.record_transfer(passenger.unique_id)


class MainLineVehicle(mesa.Agent):
    def __init__(self, unique_id, model, path: list[int], stations: list[int], line_id: int):
        super().__init__(unique_id, model)
        self.path = path
        self.stations = set(stations)
        self.line_id = line_id
        self.path_index = 0
        self.direction = 1
        self.passengers: list[PassengerAgent] = []
        self.label: str = f"Linia {line_id + 1}"

    @property
    def available_capacity(self) -> int:
        return max(self.model.main_line_capacity - len(self.passengers), 0)

    def serves_trip(self, passenger: PassengerAgent) -> bool:
        return route_serves_trip(self.path, passenger.transfer_hub, passenger.destination_hub)

    def step(self) -> None:
        node = self.path[self.path_index]

        if self.pos != node:
            if self.model.G.has_edge(self.pos, node):
                self.model.grid.move_agent(self, node)
            else:
                nxt = shortest_path_next_node(self.model.G, self.pos, node)
                if nxt is not None:
                    self.model.grid.move_agent(self, nxt)
            return

        if node in self.stations:
            waiting = [
                agent
                for agent in self.model.grid.get_cell_list_contents([node])
                if isinstance(agent, PassengerAgent) and agent.state == PassengerState.AT_HUB
            ]
            for passenger in waiting:
                if self.available_capacity <= 0:
                    break
                if not self.serves_trip(passenger):
                    continue
                passenger.state = PassengerState.MAIN_LINE_TRAVEL
                passenger.assigned_main_line = self
                passenger.line_id = self.line_id
                self.passengers.append(passenger)

            arrived: list[PassengerAgent] = []
            for passenger in self.passengers:
                if passenger.destination_hub == node:
                    passenger.state = PassengerState.ARRIVED
                    arrived.append(passenger)

            for passenger in arrived:
                self.passengers.remove(passenger)
                self.model.metrics.record_arrival(passenger)
                self.model.grid.remove_agent(passenger)
                self.model.schedule.remove(passenger)

        next_index = self.path_index + self.direction
        if next_index < 0 or next_index >= len(self.path):
            self.direction *= -1
            next_index = self.path_index + self.direction

        if next_index != self.path_index:
            next_node = self.path[next_index]
            if self.model.G.has_edge(node, next_node):
                self.model.grid.move_agent(self, next_node)
                self.path_index = next_index
