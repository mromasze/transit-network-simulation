from __future__ import annotations

import logging
import math
import random
from dataclasses import dataclass, field

import networkx as nx
import numpy as np

logger = logging.getLogger(__name__)

HIGHWAY_SCORES = {
    "motorway": 10,
    "trunk": 9,
    "primary": 8,
    "secondary": 6,
    "tertiary": 4,
    "residential": 2,
    "living_street": 2,
    "unclassified": 1,
    "service": 1,
}


@dataclass
class NetworkData:
    graph: nx.Graph
    coords: dict[int, tuple[float, float]]
    hub_nodes: list[int]
    spoke_nodes: list[int]
    spoke_home_hub: dict[int, int] = field(default_factory=dict)
    main_line_routes: list[list[int]] = field(default_factory=list)
    main_line_paths: list[list[int]] = field(default_factory=list)
    route_edge_sets: list[set[tuple[int, int]]] = field(default_factory=list)
    line_names: list[str] = field(default_factory=list)
    network_kind: str = "city"

    @property
    def ring_size(self) -> int:
        return len(self.hub_nodes)

    @property
    def map_scale(self) -> float:
        xs = [c[0] for c in self.coords.values()]
        ys = [c[1] for c in self.coords.values()]
        return max(max(xs) - min(xs), max(ys) - min(ys), 1.0)


def _edge_key(u: int, v: int) -> tuple[int, int]:
    return (u, v) if u < v else (v, u)


def _assign_coords(G: nx.Graph, coords: dict[int, tuple[float, float]]) -> None:
    for node, (x, y) in coords.items():
        G.nodes[node]["x"] = x
        G.nodes[node]["y"] = y


def nearest_station(
    graph: nx.Graph,
    coords: dict[int, tuple[float, float]],
    node: int,
    station_nodes: list[int],
) -> int:
    """Najbliższy przystanek linii głównej (po sieci ulic)."""
    best = station_nodes[0]
    best_dist = float("inf")
    for station in station_nodes:
        try:
            dist = nx.shortest_path_length(graph, node, station, weight="weight")
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            dist = math.hypot(coords[node][0] - coords[station][0], coords[node][1] - coords[station][1])
        if dist < best_dist:
            best_dist = dist
            best = station
    return best


def _path_to_edge_set(path: list[int]) -> set[tuple[int, int]]:
    return {_edge_key(path[i], path[i + 1]) for i in range(len(path) - 1)}


def _dedupe_path(path: list[int]) -> list[int]:
    if not path:
        return path
    result = [path[0]]
    for node in path[1:]:
        if node != result[-1]:
            result.append(node)
    return result


def _is_turn(prev: int, current: int, nxt: int, coords: dict[int, tuple[float, float]], min_angle_deg: float = 25) -> bool:
    ax, ay = coords[prev]
    bx, by = coords[current]
    cx, cy = coords[nxt]
    v1 = (bx - ax, by - ay)
    v2 = (cx - bx, cy - by)
    len1 = math.hypot(*v1)
    len2 = math.hypot(*v2)
    if len1 < 1e-6 or len2 < 1e-6:
        return False
    dot = (v1[0] * v2[0] + v1[1] * v2[1]) / (len1 * len2)
    dot = max(-1.0, min(1.0, dot))
    angle = math.degrees(math.acos(dot))
    return angle >= min_angle_deg


def _stations_from_path(path: list[int], coords: dict[int, tuple[float, float]]) -> list[int]:
    """Przystanki na zakrętach i na końcach trasy — nie prosta linia punktów."""
    if len(path) <= 2:
        return path
    stations = [path[0]]
    for i in range(1, len(path) - 1):
        if _is_turn(path[i - 1], path[i], path[i + 1], coords):
            stations.append(path[i])
    stations.append(path[-1])
    return _dedupe_path(stations)


def _concat_paths(paths: list[list[int]]) -> list[int]:
    full: list[int] = []
    for segment in paths:
        segment = _dedupe_path(segment)
        if not full:
            full.extend(segment)
        else:
            full.extend(segment[1:])
    return full


def _route_overlap_ratio(route_a: list[int], route_b: list[int]) -> float:
    edges_a = _path_to_edge_set(route_a)
    edges_b = _path_to_edge_set(route_b)
    if not edges_a:
        return 0.0
    return len(edges_a & edges_b) / len(edges_a)


def _grid_node(row: int, col: int, grid_cols: int) -> int:
    return row * grid_cols + col


def _extend_path_to_node(G: nx.Graph, path: list[int], target: int) -> None:
    if target not in G:
        return
    if not path:
        path.append(target)
        return
    if path[-1] == target:
        return
    if G.has_edge(path[-1], target):
        path.append(target)
        return
    try:
        bridge = nx.shortest_path(G, path[-1], target, weight="weight")
        path.extend(bridge[1:])
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return


def _line_along_row(
    G: nx.Graph,
    row: int,
    col_from: int,
    col_to: int,
    grid_cols: int,
) -> list[int]:
    path: list[int] = []
    step = 1 if col_from <= col_to else -1
    for col in range(col_from, col_to + step, step):
        _extend_path_to_node(G, path, _grid_node(row, col, grid_cols))
    return _dedupe_path(path)


def _line_along_col(
    G: nx.Graph,
    col: int,
    row_from: int,
    row_to: int,
    grid_cols: int,
) -> list[int]:
    path: list[int] = []
    step = 1 if row_from <= row_to else -1
    for row in range(row_from, row_to + step, step):
        _extend_path_to_node(G, path, _grid_node(row, col, grid_cols))
    return _dedupe_path(path)


def _line_l_shape(
    G: nx.Graph,
    row: int,
    col_turn: int,
    grid_rows: int,
    grid_cols: int,
    vertical_to: str = "down",
) -> list[int]:
    """Proste L: odcinek poziomy, jeden zakręt, odcinek pionowy."""
    path = _line_along_row(G, row, 0, col_turn, grid_cols)
    if not path:
        return []
    row_end = grid_rows - 1 if vertical_to == "down" else 0
    tail = _line_along_col(G, col_turn, row, row_end, grid_cols)
    if not tail:
        return path
    if tail[0] == path[-1]:
        path.extend(tail[1:])
    else:
        path = _concat_paths([path, tail])
    return _dedupe_path(path)


def _build_simple_arterial_route(
    G: nx.Graph,
    coords: dict[int, tuple[float, float]],
    existing_paths: list[list[int]],
    arterial_rows: list[int],
    arterial_cols: list[int],
    grid_rows: int,
    grid_cols: int,
    line_index: int,
) -> tuple[list[int], list[int], str] | None:
    """Trasy miejskie: arteria pozioma, pionowa lub proste L (max 1 zakręt)."""
    if not arterial_rows and not arterial_cols:
        return None

    h_count = len(arterial_rows)
    v_count = len(arterial_cols)
    l_count = min(h_count, v_count) if h_count and v_count else 0
    pattern_count = h_count + v_count + l_count
    if pattern_count == 0:
        return None

    slot = line_index % pattern_count

    if slot < h_count:
        row = arterial_rows[slot]
        full_path = _line_along_row(G, row, 0, grid_cols - 1, grid_cols)
        name = f"Linia E–W {slot + 1}"
    elif slot < h_count + v_count:
        col = arterial_cols[slot - h_count]
        full_path = _line_along_col(G, col, 0, grid_rows - 1, grid_cols)
        name = f"Linia N–S {slot - h_count + 1}"
    else:
        li = slot - h_count - v_count
        row = arterial_rows[li % h_count]
        col = arterial_cols[(li + 1) % v_count]
        vertical_to = "down" if row < grid_rows // 2 else "up"
        full_path = _line_l_shape(G, row, col, grid_rows, grid_cols, vertical_to=vertical_to)
        name = f"Linia łuk {li + 1}"

    if len(full_path) < 4:
        return None
    if any(_route_overlap_ratio(full_path, existing) > 0.45 for existing in existing_paths):
        return None

    stations = _stations_from_path(full_path, coords)
    if len(stations) < 3:
        step = max(1, len(full_path) // 4)
        stations = _dedupe_path([full_path[0], *full_path[step::step], full_path[-1]])

    return full_path, stations, name


def _build_main_line_routes_city(
    G: nx.Graph,
    coords: dict[int, tuple[float, float]],
    num_main_lines: int,
    grid_rows: int,
    grid_cols: int,
    arterial_rows: list[int],
    arterial_cols: list[int],
    rng: random.Random,
) -> tuple[list[list[int]], list[list[int]], list[str]]:
    """Zwraca (pełne ciągłe ścieżki, przystanki, nazwy)."""
    station_routes: list[list[int]] = []
    full_paths: list[list[int]] = []
    names: list[str] = []

    for line_idx in range(num_main_lines):
        result = _build_simple_arterial_route(
            G, coords, full_paths, arterial_rows, arterial_cols, grid_rows, grid_cols, line_idx
        )
        if result is None:
            continue
        full_path, stations, name = result
        full_paths.append(full_path)
        station_routes.append(stations)
        names.append(name)

    while len(full_paths) < num_main_lines and arterial_rows:
        row = arterial_rows[len(full_paths) % len(arterial_rows)]
        full = _line_along_row(G, row, 0, grid_cols - 1, grid_cols)
        if len(full) < 3:
            break
        if any(_route_overlap_ratio(full, existing) > 0.45 for existing in full_paths):
            break
        full_paths.append(full)
        station_routes.append(_stations_from_path(full, coords))
        names.append(f"Linia zapasowa {len(full_paths)}")

    _ = rng
    return full_paths, station_routes, names


def _finalize_network(
    G: nx.Graph,
    coords: dict[int, tuple[float, float]],
    main_line_paths: list[list[int]],
    main_line_stations: list[list[int]],
    line_names: list[str],
    network_kind: str,
) -> NetworkData:
    station_set: set[int] = set()
    for stations in main_line_stations:
        station_set.update(stations)

    hub_nodes = sorted(station_set)
    spoke_nodes = sorted(n for n in G.nodes if n not in station_set)

    for node in hub_nodes:
        G.nodes[node]["node_type"] = "hub"
    for node in spoke_nodes:
        G.nodes[node]["node_type"] = "residential"

    spoke_home_hub = {
        node: nearest_station(G, coords, node, hub_nodes) for node in spoke_nodes
    }
    for node, station in spoke_home_hub.items():
        G.nodes[node]["home_hub"] = station

    route_edge_sets = [_path_to_edge_set(path) for path in main_line_paths]
    all_main_edges: set[tuple[int, int]] = set()
    for edge_set in route_edge_sets:
        all_main_edges.update(edge_set)

    for u, v, data in G.edges(data=True):
        key = _edge_key(u, v)
        if key in all_main_edges:
            data["edge_type"] = "main_line"
            line_ids = [i for i, edges in enumerate(route_edge_sets) if key in edges]
            data["line_ids"] = line_ids
        else:
            data["edge_type"] = "local"
            data["line_ids"] = []

    _assign_coords(G, coords)
    return NetworkData(
        graph=G,
        coords=coords,
        hub_nodes=hub_nodes,
        spoke_nodes=spoke_nodes,
        spoke_home_hub=spoke_home_hub,
        main_line_routes=main_line_stations,
        main_line_paths=main_line_paths,
        route_edge_sets=route_edge_sets,
        line_names=line_names,
        network_kind=network_kind,
    )


def reachable_destinations(network: NetworkData, transfer_hub: int) -> list[int]:
    destinations: set[int] = set()
    for route in network.main_line_routes:
        if transfer_hub in route:
            destinations.update(hub for hub in route if hub != transfer_hub)
    if destinations:
        return sorted(destinations)
    return [hub for hub in network.hub_nodes if hub != transfer_hub]


def route_serves_trip(path: list[int], transfer_hub: int, destination_hub: int) -> bool:
    if transfer_hub not in path or destination_hub not in path:
        return False
    return transfer_hub != destination_hub


def build_city_street_network(
    grid_rows: int = 12,
    grid_cols: int = 12,
    num_main_lines: int = 4,
    arterial_spacing: int = 3,
    block_skip_chance: float = 0.1,
    seed: int = 42,
) -> NetworkData:
    """Siatka ulic z czytelnymi trasami linii głównych wzdłuż arterii."""
    rng = random.Random(seed)
    G = nx.Graph()
    coords: dict[int, tuple[float, float]] = {}

    def node_id(row: int, col: int) -> int:
        return row * grid_cols + col

    for row in range(grid_rows):
        for col in range(grid_cols):
            nid = node_id(row, col)
            jitter_x = rng.uniform(-0.12, 0.12)
            jitter_y = rng.uniform(-0.12, 0.12)
            G.add_node(nid, row=row, col=col)
            coords[nid] = (col + jitter_x, row + jitter_y)

    arterial_rows = sorted(range(0, grid_rows, max(1, arterial_spacing)))
    arterial_cols = sorted(range(0, grid_cols, max(1, arterial_spacing)))
    arterial_row_set = set(arterial_rows)
    arterial_col_set = set(arterial_cols)

    for row in range(grid_rows):
        for col in range(grid_cols):
            u = node_id(row, col)
            if col + 1 < grid_cols:
                v = node_id(row, col + 1)
                is_arterial = row in arterial_row_set
                if is_arterial or rng.random() > block_skip_chance:
                    G.add_edge(u, v, weight=0.85 if is_arterial else 1.0)
            if row + 1 < grid_rows:
                v = node_id(row + 1, col)
                is_arterial = col in arterial_col_set
                if is_arterial or rng.random() > block_skip_chance:
                    G.add_edge(u, v, weight=0.85 if is_arterial else 1.0)

    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()

    paths, stations, names = _build_main_line_routes_city(
        G, coords, num_main_lines, grid_rows, grid_cols, arterial_rows, arterial_cols, rng
    )

    if not paths:
        nodes = list(G.nodes)
        fallback = nodes[: max(4, min(8, len(nodes)))]
        paths = [fallback]
        stations = [_stations_from_path(fallback, coords)]
        names = ["Linia 1"]

    return _finalize_network(G, coords, paths, stations, names, "city")


def _edge_importance(data: dict) -> float:
    hw = data.get("highway", "unclassified")
    if isinstance(hw, list):
        hw = hw[0] if hw else "unclassified"
    base = HIGHWAY_SCORES.get(str(hw), 1)
    length = float(data.get("length", 100.0))
    return base * 1000.0 / max(length, 1.0)


def _extract_corridor_path(G: nx.Graph, coords: dict[int, tuple[float, float]], start: int, end: int) -> list[int]:
    def weight_fn(u, v, data):
        importance = _edge_importance(data)
        ux, uy = coords[u]
        vx, vy = coords[v]
        geo = math.hypot(ux - vx, uy - vy)
        return geo / max(importance, 0.1)

    try:
        return nx.shortest_path(G, start, end, weight=weight_fn)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return [start, end] if start != end else [start]


def build_osmnx_network(
    place: str,
    dist_m: int,
    num_main_lines: int = 4,
    seed: int = 42,
) -> NetworkData:
    import osmnx as ox

    logger.info("Pobieranie mapy ulic OSM: %s", place)
    G_directed = ox.graph_from_address(place, dist=dist_m, network_type="drive", simplify=True)
    G = ox.convert.to_undirected(G_directed)
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()

    coords: dict[int, tuple[float, float]] = {}
    for node in G.nodes:
        data = G.nodes[node]
        coords[node] = (float(data["x"]), float(data["y"]))

    for u, v, data in G.edges(data=True):
        ux, uy = coords[u]
        vx, vy = coords[v]
        geo_km = max(math.hypot(ux - vx, uy - vy) / 1000.0, 0.01)
        data["weight"] = geo_km / max(_edge_importance(data), 0.1)

    rng = random.Random(seed)
    node_scores = nx.betweenness_centrality(G, weight="weight")
    ranked_nodes = sorted(G.nodes, key=lambda n: node_scores[n], reverse=True)
    candidates = ranked_nodes[: max(40, num_main_lines * 10)]

    main_line_paths: list[list[int]] = []
    main_line_stations: list[list[int]] = []
    line_names: list[str] = []

    for line_idx in range(num_main_lines):
        available = [n for n in candidates if n not in {p[0] for p in main_line_paths} | {p[-1] for p in main_line_paths}]
        if len(available) < 2:
            available = candidates
        start = available[line_idx % len(available)]

        if line_idx % 2 == 0:
            end = max(
                available,
                key=lambda n: abs(coords[n][0] - coords[start][0]) - 0.6 * abs(coords[n][1] - coords[start][1]),
            )
            line_name = f"Linia E–W {line_idx + 1}"
        else:
            end = max(
                available,
                key=lambda n: abs(coords[n][1] - coords[start][1]) - 0.6 * abs(coords[n][0] - coords[start][0]),
            )
            line_name = f"Linia N–S {line_idx + 1}"

        full = _extract_corridor_path(G, coords, start, end)
        if len(full) < 2:
            continue
        if any(_route_overlap_ratio(full, existing) > 0.5 for existing in main_line_paths):
            continue
        stations = _stations_from_path(full, coords)
        if len(stations) < 3:
            continue
        main_line_paths.append(full)
        main_line_stations.append(stations)
        line_names.append(line_name)

    while len(main_line_paths) < num_main_lines:
        nodes = list(G.nodes)
        rng.shuffle(nodes)
        if len(nodes) < 2:
            break
        full = _extract_corridor_path(G, coords, nodes[0], nodes[-1])
        stations = _stations_from_path(full, coords)
        if len(stations) < 3:
            break
        main_line_paths.append(full)
        main_line_stations.append(stations)
        line_names.append(f"Linia OSM {len(main_line_paths)}")

    return _finalize_network(G, coords, main_line_paths, main_line_stations, line_names, "osmnx")


def build_synthetic_ring_radial(
    ring_size: int = 8,
    num_spokes: int = 8,
    nodes_per_spoke: int = 1,
    num_main_lines: int = 3,
) -> NetworkData:
    G = nx.Graph()
    coords: dict[int, tuple[float, float]] = {}
    spoke_home_hub: dict[int, int] = {}

    for i in range(ring_size):
        angle = 2 * math.pi * i / ring_size
        G.add_node(i, node_type="hub")
        coords[i] = (math.cos(angle), math.sin(angle))

    for i in range(ring_size):
        G.add_edge(i, (i + 1) % ring_size, weight=1.0)

    node_id = ring_size
    spoke_nodes: list[int] = []
    for spoke_idx in range(num_spokes):
        home_hub = spoke_idx % ring_size
        angle = 2 * math.pi * home_hub / ring_size
        for depth in range(1, nodes_per_spoke + 1):
            radius = 1.0 + 0.55 * depth
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            parent = home_hub if depth == 1 else node_id - 1
            G.add_node(node_id, node_type="residential", home_hub=home_hub)
            coords[node_id] = (x, y)
            spoke_home_hub[node_id] = home_hub
            G.add_edge(parent, node_id, weight=1.2)
            spoke_nodes.append(node_id)
            node_id += 1

    hub_nodes = list(range(ring_size))
    n = len(hub_nodes)
    arc = max(2, math.ceil(n / num_main_lines) + 1)
    paths, station_routes, names = [], [], []
    for line_idx in range(num_main_lines):
        start = (line_idx * max(1, n // num_main_lines)) % n
        path = [hub_nodes[(start + o) % n] for o in range(arc)]
        seen: set[int] = set()
        unique = [h for h in path if not (h in seen or seen.add(h))]  # type: ignore[func-returns-value]
        if len(unique) >= 2:
            paths.append(unique)
            station_routes.append(unique)
            names.append(f"Łuk {line_idx + 1}")

    if not paths:
        paths = [hub_nodes[: max(2, n)]]
        station_routes = [paths[0]]
        names = ["Łuk 1"]

    _assign_coords(G, coords)
    data = _finalize_network(G, coords, paths, station_routes, names, "ring")
    data.spoke_home_hub = spoke_home_hub
    return data


def build_network(
    network_type: str = "city",
    grid_rows: int = 12,
    grid_cols: int = 12,
    arterial_spacing: int = 3,
    ring_size: int = 8,
    num_spokes: int = 8,
    nodes_per_spoke: int = 1,
    num_main_lines: int = 4,
    osmnx_place: str = "Krakow, Poland",
    osmnx_dist_m: int = 4000,
    seed: int = 42,
) -> NetworkData:
    network_type = str(network_type).strip().lower()
    if network_type not in ("city", "osmnx", "ring"):
        network_type = "city"

    if network_type == "osmnx":
        try:
            return build_osmnx_network(osmnx_place, osmnx_dist_m, num_main_lines=num_main_lines, seed=seed)
        except Exception as exc:
            logger.warning("OSMnx niedostępne (%s). Używam siatki miejskiej.", exc)

    if network_type == "ring":
        return build_synthetic_ring_radial(
            ring_size=ring_size,
            num_spokes=num_spokes,
            nodes_per_spoke=nodes_per_spoke,
            num_main_lines=num_main_lines,
        )

    return build_city_street_network(
        grid_rows=grid_rows,
        grid_cols=grid_cols,
        num_main_lines=num_main_lines,
        arterial_spacing=arterial_spacing,
        seed=seed,
    )
