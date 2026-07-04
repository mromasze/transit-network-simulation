import math

import mesa

from src.agents import DRTVehicle, MainLineVehicle
from src.model import TransportModel
from src.viz.fixed_network import FixedNetworkModule

CANVAS = 720
MARGIN = 35

ROUTE_COLORS = ["#c0392b", "#8e44ad", "#d35400", "#16a085", "#2980b9", "#2c3e50", "#7d3c98", "#ba4a00"]


def _scale_coords(coords: dict, width: int = CANVAS, height: int = CANVAS, margin: int = MARGIN):
    xs = [coords[n][0] for n in coords]
    ys = [coords[n][1] for n in coords]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max(max_x - min_x, 0.01)
    span_y = max(max_y - min_y, 0.01)
    usable_w = width - 2 * margin
    usable_h = height - 2 * margin
    scaled = {}
    for node, (x, y) in coords.items():
        sx = margin + ((x - min_x) / span_x) * usable_w
        sy = margin + ((y - min_y) / span_y) * usable_h
        scaled[node] = (sx, sy)
    return scaled


def _node_visual(
    node_type: str,
    waiting: int,
    awaiting_pickup: int,
    at_hub: int,
    in_drt: int,
    has_train: bool,
):
    if node_type == "hub":
        base_color, base_size = "#e74c3c", 9
    else:
        base_color, base_size = "#bdc3c7", 4

    visible = waiting + awaiting_pickup + at_hub + in_drt
    if waiting > 0 or awaiting_pickup > 0:
        color = "#2ecc71"
    elif at_hub > 0:
        color = "#f39c12"
    elif in_drt > 0:
        color = "#85c1e9"
    elif has_train:
        color = "#8e44ad"
    else:
        color = base_color

    size = base_size + min(visible * 2, 14)
    if has_train:
        size = max(size, 14)
    return color, size


def network_portrayal(model: TransportModel):
    graph = model.G
    portrayal = {"nodes": [], "edges": [], "drt_vehicles": []}
    coords = {
        node: (graph.nodes[node].get("x", 0.0), graph.nodes[node].get("y", 0.0))
        for node in graph.nodes
    }
    scaled = _scale_coords(coords)
    occupancy = model.node_occupancy()

    for node in graph.nodes:
        node_type = graph.nodes[node].get("node_type", "residential")
        sx, sy = scaled[node]
        counts = occupancy.get(node, {"waiting": 0, "awaiting_pickup": 0, "at_hub": 0, "in_drt": 0})

        agents = graph.nodes[node].get("agent", [])
        drt_labels: list[str] = []
        train_labels: list[str] = []
        for agent in agents:
            if isinstance(agent, DRTVehicle):
                mode = {"idle": "postój", "to_pickup": "→ odbiór", "to_hub": "→ stacja"}.get(agent.mode, agent.mode)
                drt_labels.append(f"{getattr(agent, 'label', 'DRT')} ({mode})")
            elif isinstance(agent, MainLineVehicle):
                onboard = len(agent.passengers)
                train_labels.append(f"{getattr(agent, 'label', 'Linia')} — {onboard} os. w pociągu")

        color, size = _node_visual(
            node_type,
            counts["waiting"],
            counts["awaiting_pickup"],
            counts["at_hub"],
            counts["in_drt"],
            bool(train_labels),
        )

        if node_type == "hub":
            type_label = "przystanek linii głównej"
        else:
            type_label = "przystanek lokalny / osiedle"

        home_hub = graph.nodes[node].get("home_hub", "")
        tooltip_parts = [f"<b>Węzeł {node}</b> — {type_label}"]
        if home_hub != "":
            tooltip_parts.append(f"najbliższa stacja główna: <b>{home_hub}</b>")
        tooltip_parts.append("<hr style='margin:4px 0'>")
        tooltip_parts.append(f"🟢 czeka na DRT: <b>{counts['waiting']}</b>")
        if counts["awaiting_pickup"]:
            tooltip_parts.append(f"⏳ bus jedzie po odbiór: <b>{counts['awaiting_pickup']}</b>")
        tooltip_parts.append(f"🔵 w busie DRT (jazda): <b>{counts['in_drt']}</b>")
        tooltip_parts.append(f"🟠 czeka na linię główną: <b>{counts['at_hub']}</b>")
        if drt_labels:
            tooltip_parts.append("🚌 " + "; ".join(drt_labels))
        if train_labels:
            tooltip_parts.append("🚃 " + "; ".join(train_labels))

        badge_parts: list[str] = []
        if counts["waiting"]:
            badge_parts.append(f"{counts['waiting']}🟢")
        if counts["awaiting_pickup"]:
            badge_parts.append(f"{counts['awaiting_pickup']}⏳")
        if counts["at_hub"]:
            badge_parts.append(f"{counts['at_hub']}🟠")
        if counts["in_drt"]:
            badge_parts.append(f"{counts['in_drt']}🔵")

        portrayal["nodes"].append({
            "id": node,
            "x": sx,
            "y": sy,
            "color": color,
            "size": size,
            "badge": " ".join(badge_parts),
            "tooltip": "<br>".join(tooltip_parts),
        })

    for source, target, data in graph.edges(data=True):
        edge_type = data.get("edge_type", "local")
        line_ids = data.get("line_ids", [])
        if edge_type == "main_line" and line_ids:
            color = ROUTE_COLORS[line_ids[0] % len(ROUTE_COLORS)]
            width = 5 if len(line_ids) == 1 else 7
        elif edge_type == "main_line":
            color = "#c0392b"
            width = 4
        else:
            color = "#d5d8dc"
            width = 1
        portrayal["edges"].append({
            "source": source,
            "target": target,
            "color": color,
            "width": width,
        })

    drt_by_node: dict[int, list[DRTVehicle]] = {}
    for agent in model.schedule.agents:
        if isinstance(agent, DRTVehicle) and agent.pos is not None:
            drt_by_node.setdefault(agent.pos, []).append(agent)

    for node, vehicles in drt_by_node.items():
        sx, sy = scaled[node]
        count = len(vehicles)
        for index, vehicle in enumerate(sorted(vehicles, key=lambda v: v.unique_id)):
            mode = {"idle": "postój", "to_pickup": "→ odbiór", "to_hub": "→ stacja"}.get(
                vehicle.mode, vehicle.mode
            )
            if count > 1:
                angle = (2 * math.pi * index) / count
                offset = 11
                vx = sx + offset * math.cos(angle)
                vy = sy + offset * math.sin(angle)
            else:
                vx, vy = sx, sy
            label = getattr(vehicle, "label", "DRT")
            portrayal["drt_vehicles"].append({
                "id": vehicle.unique_id,
                "x": vx,
                "y": vy,
                "label": label.replace("DRT-", ""),
                "tooltip": f"<b>{label}</b><br>węzeł {node}<br>tryb: {mode}",
            })

    return portrayal


class LegendPanel(mesa.visualization.TextElement):
    def render(self, model: TransportModel) -> str:
        route_chips = "".join(
            "<span class='route-chip'>"
            f"<span class='route-swatch' style='background:{ROUTE_COLORS[i % len(ROUTE_COLORS)]}'></span>"
            f"<span>{model.line_names[i] if i < len(model.line_names) else f'Linia {i + 1}'}</span>"
            f"<b>{len(model.main_line_routes[i])}</b>"
            "</span>"
            for i, path in enumerate(model.main_line_paths)
        )
        routes = "<br>".join(
            f"<span style='color:{ROUTE_COLORS[i % len(ROUTE_COLORS)]}'>━━</span> "
            f"<b>{model.line_names[i] if i < len(model.line_names) else f'Linia {i + 1}'}</b> — "
            f"{len(path)} odcinków, {len(model.main_line_routes[i])} przystanków"
            for i, path in enumerate(model.main_line_paths)
        )
        network_stats = (
            f"<span><b>{model.G.number_of_nodes()}</b> węzłów</span>"
            f"<span><b>{len(model.hub_nodes)}</b> stacji</span>"
            f"<span><b>{len(model.spoke_nodes)}</b> osiedli</span>"
            f"<span><b>{model.count_drt()}</b> DRT</span>"
            f"<span><b>{model.count_main_lines()}</b> linii</span>"
        )
        return (
            "<section class='sim-overview'>"
            "<div class='sim-overview-main'>"
            "<div><span class='sim-kicker'>Mapa</span>"
            f"<strong>{model.network_data.network_kind}</strong></div>"
            f"<div class='sim-stat-row'>{network_stats}</div>"
            "</div>"
            f"<div class='route-strip'>{route_chips}</div>"
            "<details class='sim-details'>"
            "<summary>Legenda i trasy</summary>"
            "<div class='legend-grid'>"
            "<span><i class='dot dot-waiting'></i>czeka na DRT</span>"
            "<span><i class='dot dot-pickup'></i>bus jedzie po odbiór</span>"
            "<span><i class='dot dot-hub'></i>czeka na linii głównej</span>"
            "<span><i class='dot dot-drt'></i>w busie DRT</span>"
            "<span><i class='vehicle-sample'></i>autobus DRT</span>"
            "</div>"
            "<p class='sim-muted'>Przepływ: przystanek lokalny -> DRT -> najbliższa stacja -> pojazd linii głównej.</p>"
            f"<p class='sim-muted'><b>{model.network_summary()}</b></p>"
            f"<div class='route-details'>{routes}</div>"
            "<p class='sim-warning'>Po zmianie parametru kliknij Reset, aby przebudować symulację i wyczyścić wykresy.</p>"
            "</details>"
            "</section>"
        )


class OccupancyPanel(mesa.visualization.TextElement):
    def render(self, model: TransportModel) -> str:
        flow = model.passenger_flow_summary()
        by_state = model.passengers_by_state()
        state_cards = [
            ("Czeka DRT", by_state.get("waiting", 0), "waiting"),
            ("Odbiór", by_state.get("drt_pickup", 0), "pickup"),
            ("W DRT", by_state.get("drt_travel", 0), "drt"),
            ("Na stacji", by_state.get("at_hub", 0), "hub"),
            ("W linii", by_state.get("main_line_travel", 0), "train"),
            ("Ukończone", flow["arrived"], "done"),
        ]
        state_html = "".join(
            f"<div class='state-card state-{state}'><span>{label}</span><b>{count}</b></div>"
            for label, count, state in state_cards
        )
        spawn_progress = min(100, round((flow["spawned"] / max(flow["limit"], 1)) * 100))

        if model.spawn_mode == "predictor":
            spawn_note = (
                f"Popyt predictor: start ~{max(model.num_passengers // 4, 5)} os., potem dopływ co 10 kroków."
            )
        else:
            spawn_note = f"Popyt fixed: wszystkie {flow['limit']} osób trafiają na mapę od początku."

        node_lines: list[str] = []
        for node, counts in sorted(
            model.node_occupancy().items(),
            key=lambda item: sum(item[1].values()),
            reverse=True,
        ):
            total = counts["waiting"] + counts["awaiting_pickup"] + counts["at_hub"] + counts["in_drt"]
            if total == 0:
                continue
            parts = []
            if counts["waiting"]:
                parts.append(f"{counts['waiting']}🟢")
            if counts["awaiting_pickup"]:
                parts.append(f"{counts['awaiting_pickup']}⏳")
            if counts["at_hub"]:
                parts.append(f"{counts['at_hub']}🟠")
            if counts["in_drt"]:
                parts.append(f"{counts['in_drt']}🔵")
            node_lines.append(f"węzeł <b>{node}</b>: {' '.join(parts)}")
            if len(node_lines) >= 8:
                break

        trains = model.main_line_occupancy()
        train_line = "<span class='empty-note'>Brak pojazdów linii głównej.</span>"
        if trains:
            train_line = "".join(
                f"<span class='fleet-pill'><b>{name}</b> {onboard} os. / wolne {free}</span>"
                for name, onboard, free in trains
            )

        drt_fleet = model.drt_fleet_summary()
        drt_line = "".join(
            f"<span class='fleet-pill'><b>{label}</b> węzeł {pos}, {mode}</span>"
            for label, pos, mode in drt_fleet
        )

        hotspots = "<span class='empty-note'>Brak zajętych węzłów.</span>"
        if node_lines:
            hotspots = "".join(f"<span class='fleet-pill'>{line}</span>" for line in node_lines)

        return (
            "<section class='sim-ops'>"
            "<div class='flow-header'>"
            "<span>Wygenerowano "
            f"<b>{flow['spawned']}/{flow['limit']}</b></span>"
            f"<span>Aktywni <b>{flow['active']}</b></span>"
            f"<span>Węzły <b>{flow['on_nodes']}</b></span>"
            f"<span>Linie <b>{flow['in_trains']}</b></span>"
            "</div>"
            "<div class='progress-track'>"
            f"<span style='width:{spawn_progress}%'></span>"
            "</div>"
            f"<p class='sim-muted'>{spawn_note}</p>"
            f"<div class='state-grid'>{state_html}</div>"
            "<details class='sim-details'>"
            "<summary>Flota DRT</summary>"
            f"<div class='pill-list'>{drt_line}</div>"
            "</details>"
            "<details class='sim-details'>"
            "<summary>Linie i węzły</summary>"
            "<h5>Pojazdy linii głównej</h5>"
            f"<div class='pill-list'>{train_line}</div>"
            "<h5>Najbardziej zajęte węzły</h5>"
            f"<div class='pill-list'>{hotspots}</div>"
            "</details>"
            "</section>"
        )


model_params = {
    "_hint": mesa.visualization.StaticText(
        "Zmiana parametru wymaga kliknięcia Reset — wykresy i model startują od nowa."
    ),
    "num_passengers": mesa.visualization.Slider("Limit podróży (łącznie w symulacji)", 50, 10, 200, 5),
    "num_drt": mesa.visualization.Slider("Busy DRT (dowóz z przystanku lokalnego)", 5, 1, 20, 1),
    "num_main_line": mesa.visualization.Slider("Linie główne (osobne trasy miejskie)", 4, 1, 8, 1),
    "main_line_capacity": mesa.visualization.Slider("Pojemność pojazdu linii głównej", 20, 5, 50, 5),
    "alpha": mesa.visualization.Slider("α — waga czasu OCZEKIWANIA", 1.5, 0.5, 3.0, 0.1),
    "beta": mesa.visualization.Slider("β — waga czasu JAZDY", 1.0, 0.5, 3.0, 0.1),
    "gamma": mesa.visualization.Slider("γ — kara za PRZESIADKĘ", 5.0, 1.0, 15.0, 0.5),
    "max_radius_euclidean": mesa.visualization.Slider("Zasięg DRT", 2.5, 0.5, 8.0, 0.1),
    "use_predictor": mesa.visualization.Checkbox("Predykcja popytu (PyTorch)", True),
    "spawn_mode": mesa.visualization.Choice(
        "Popyt",
        "predictor",
        ["predictor", "fixed"],
        description="fixed = wszyscy na mapie od razu | predictor = stopniowy napływ",
    ),
    "network_type": mesa.visualization.Choice(
        "Typ mapy",
        "city",
        ["city", "osmnx", "ring"],
    ),
    "grid_rows": mesa.visualization.Slider("Mapa — wiersze (city)", 12, 6, 20, 1),
    "grid_cols": mesa.visualization.Slider("Mapa — kolumny (city)", 12, 6, 20, 1),
    "arterial_spacing": mesa.visualization.Slider("Gęstość arterii (city)", 3, 2, 6, 1),
    "ring_size": mesa.visualization.Slider("Stacje (tryb ring)", 8, 4, 16, 1),
    "num_spokes": mesa.visualization.Slider("Osiedla (tryb ring)", 8, 2, 20, 1),
}

network_canvas = FixedNetworkModule(network_portrayal, CANVAS, CANVAS)
active_chart = mesa.visualization.ChartModule(
    [
        {"Label": "Oczekujacy_DRT", "Color": "#2ecc71"},
        {"Label": "W_DRT", "Color": "#2980b9"},
        {"Label": "Na_wezle", "Color": "#f39c12"},
        {"Label": "W_pociagu", "Color": "#8e44ad"},
    ],
    data_collector_name="datacollector",
    canvas_height=220,
)
completed_chart = mesa.visualization.ChartModule(
    [{"Label": "Ukonczone", "Color": "#7f8c8d"}],
    data_collector_name="datacollector",
    canvas_height=140,
)
legend = LegendPanel()
occupancy = OccupancyPanel()

server = mesa.visualization.ModularServer(
    TransportModel,
    [legend, occupancy, network_canvas, active_chart, completed_chart],
    "Symulacja transportu — mapa miejska + DRT + linie główne",
    model_params,
)
server.port = 8521
