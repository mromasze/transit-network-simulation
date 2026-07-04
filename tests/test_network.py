import pytest

from src.network import (
    build_city_street_network,
    build_network,
    nearest_station,
    route_serves_trip,
)


def test_exact_number_of_main_lines():
    network = build_city_street_network(grid_rows=12, grid_cols=12, num_main_lines=6, seed=5)
    assert len(network.main_line_paths) == 6
    assert len(network.main_line_routes) == 6


def test_main_line_path_is_continuous_on_graph():
    network = build_city_street_network(grid_rows=10, grid_cols=10, num_main_lines=3, seed=2)
    for path in network.main_line_paths:
        assert len(path) >= 4
        for i in range(len(path) - 1):
            assert network.graph.has_edge(path[i], path[i + 1]), f"gap between {path[i]} and {path[i+1]}"


def test_main_line_edges_match_full_path():
    network = build_city_street_network(grid_rows=10, grid_cols=10, num_main_lines=2, seed=3)
    for path, edge_set in zip(network.main_line_paths, network.route_edge_sets):
        expected = {(path[i], path[i + 1]) if path[i] < path[i + 1] else (path[i + 1], path[i]) for i in range(len(path) - 1)}
        assert edge_set == expected


def test_stations_are_subset_of_path():
    network = build_city_street_network(grid_rows=10, grid_cols=10, num_main_lines=3, seed=4)
    for path, stations in zip(network.main_line_paths, network.main_line_routes):
        assert set(stations).issubset(set(path))


def test_drt_goes_to_nearest_main_station():
    network = build_city_street_network(grid_rows=10, grid_cols=10, seed=3)
    residential = network.spoke_nodes[0]
    station = nearest_station(network.graph, network.coords, residential, network.hub_nodes)
    assert station in network.hub_nodes


def test_route_serves_trip_on_same_path():
    network = build_city_street_network(grid_rows=10, grid_cols=10, num_main_lines=2, seed=4)
    path = network.main_line_paths[0]
    assert route_serves_trip(path, path[0], path[-1])


def test_build_network_types():
    city = build_network(network_type="city", grid_rows=10, grid_cols=10, num_main_lines=3)
    ring = build_network(network_type="ring", ring_size=6, num_spokes=6, num_main_lines=2)
    assert city.network_kind == "city"
    assert ring.network_kind == "ring"
    assert len(city.main_line_paths) == 3
