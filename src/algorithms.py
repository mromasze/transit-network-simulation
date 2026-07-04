from __future__ import annotations

import math
from typing import TYPE_CHECKING

import networkx as nx

if TYPE_CHECKING:
    from src.agents import DRTVehicle


def euclidean_distance(
    coords: dict[int, tuple[float, float]],
    node_a: int,
    node_b: int,
) -> float:
    ax, ay = coords[node_a]
    bx, by = coords[node_b]
    return math.hypot(ax - bx, ay - by)


def find_optimal_drt_pickup(
    passenger_pos: int,
    active_vehicles: list[DRTVehicle],
    coords: dict[int, tuple[float, float]],
    max_radius: float,
) -> DRTVehicle | None:
    """Heurystyka odległości euklidesowej (Listing 1 z dokumentu)."""
    best_vehicle = None
    min_dist = max_radius

    for vehicle in active_vehicles:
        dist = euclidean_distance(coords, passenger_pos, vehicle.pos)
        if dist < min_dist:
            min_dist = dist
            best_vehicle = vehicle

    return best_vehicle


def shortest_path_next_node(
    graph: nx.Graph,
    source: int,
    target: int,
) -> int | None:
    """Krok po najkrótszej ścieżce (Dijkstra przez NetworkX)."""
    if source == target:
        return None
    try:
        path = nx.shortest_path(graph, source=source, target=target, weight="weight")
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None
    if len(path) < 2:
        return None
    return path[1]


def nearest_hub(
    graph: nx.Graph,
    coords: dict[int, tuple[float, float]],
    node: int,
    hub_nodes: list[int],
) -> int:
    best_hub = hub_nodes[0]
    best_dist = float("inf")
    for hub in hub_nodes:
        try:
            dist = nx.shortest_path_length(graph, source=node, target=hub, weight="weight")
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            dist = euclidean_distance(coords, node, hub)
        if dist < best_dist:
            best_dist = dist
            best_hub = hub
    return best_hub
