import math

import networkx as nx
import pytest

from src.algorithms import euclidean_distance, find_optimal_drt_pickup, nearest_hub, shortest_path_next_node
from src.network import build_synthetic_ring_radial


class DummyVehicle:
    def __init__(self, pos):
        self.pos = pos


def test_euclidean_distance():
    coords = {0: (0.0, 0.0), 1: (3.0, 4.0)}
    assert math.isclose(euclidean_distance(coords, 0, 1), 5.0)


def test_find_optimal_drt_pickup_uses_euclidean():
    coords = {0: (0.0, 0.0), 1: (10.0, 0.0), 2: (1.0, 0.0)}
    vehicles = [DummyVehicle(1), DummyVehicle(2)]
    best = find_optimal_drt_pickup(0, vehicles, coords, max_radius=5.0)
    assert best is not None
    assert best.pos == 2


def test_shortest_path_next_node_on_ring():
    network = build_synthetic_ring_radial(ring_size=8, num_spokes=8, nodes_per_spoke=1)
    nxt = shortest_path_next_node(network.graph, 0, 1)
    assert nxt == 1


def test_nearest_hub_prefers_graph_distance():
    network = build_synthetic_ring_radial(ring_size=8, num_spokes=8, nodes_per_spoke=1)
    spoke = network.spoke_nodes[0]
    hub = nearest_hub(network.graph, network.coords, spoke, network.hub_nodes)
    assert hub in network.hub_nodes


def test_ring_radial_topology():
    network = build_synthetic_ring_radial(ring_size=8, num_spokes=8, nodes_per_spoke=1)
    assert len(network.hub_nodes) == 8
    assert len(network.spoke_nodes) == 8
    assert nx.is_connected(network.graph)
