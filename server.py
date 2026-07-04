import math

import mesa

from src.agents import DRTVehicle, MainLineVehicle
from src.model import TransportModel
from src.viz.fixed_network import FixedNetworkModule

CANVAS = 750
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
        routes = "<br>".join(
            f"<span style='color:{ROUTE_COLORS[i % len(ROUTE_COLORS)]}'>━━</span> "
            f"<b>{model.line_names[i] if i < len(model.line_names) else f'Linia {i+1}'}</b> — "
            f"{len(path)} odcinków, {len(model.main_line_routes[i])} przystanków"
            for i, path in enumerate(model.main_line_paths)
        )
        return (
            "<b>Po zmianie suwaka kliknij <u>Reset</u>, aby przebudować symulację i wyczyścić wykresy.</b><br>"
            f"<b>Aktywnie:</b> {model.count_drt()} busów DRT, {model.count_main_lines()} linii głównych, "
            f"mapa: <b>{model.network_data.network_kind}</b><br><br>"
            "<b>Przepływ:</b> przystanek lokalny → DRT (po szarych ulicach) → najbliższa stacja linii głównej → "
            "pojazd linii (tylko po swojej trasie)<br><br>"
            "<b>Na mapie:</b> ciemnoniebieskie prostokąty = <b>autobusy DRT</b> (zawsze tyle, ile w suwaku). "
            "Kółka = przystanki i pasażerowie: 🟢 czeka, ⏳ odbiór, 🟠 stacja główna.<br><br>"
            f"<b>{model.network_summary()}</b><br>{routes}"
        )


class OccupancyPanel(mesa.visualization.TextElement):
    def render(self, model: TransportModel) -> str:
        flow = model.passenger_flow_summary()
        by_state = model.passengers_by_state()
        rows = [
            ("🟢 Czeka na DRT (na osiedlach)", by_state.get("waiting", 0)),
            ("⏳ Bus jedzie po odbiór", by_state.get("drt_pickup", 0)),
            ("🔵 W busie DRT (jazda)", by_state.get("drt_travel", 0)),
            ("🟠 Na stacji głównej (czeka na pociąg)", by_state.get("at_hub", 0)),
            ("🟣 W pociągu linii głównej", by_state.get("main_line_travel", 0)),
            ("✅ Ukończyło podróż", flow["arrived"]),
        ]
        summary = " &nbsp;|&nbsp; ".join(f"{label}: <b>{count}</b>" for label, count in rows)

        spawn_note = ""
        if model.spawn_mode == "predictor":
            spawn_note = (
                f"<br><i>Popyt „predictor”: na start pojawia się ~{max(model.num_passengers // 4, 5)} os., "
                f"reszta stopniowo (co 10 kroków), max <b>{flow['limit']}</b> podróży łącznie.</i>"
            )
        else:
            spawn_note = f"<br><i>Popyt „fixed”: wszystkie <b>{flow['limit']}</b> osób na mapie od początku.</i>"

        header = (
            f"<b>Limit podróży:</b> {flow['limit']} &nbsp;|&nbsp; "
            f"<b>Wygenerowano:</b> {flow['spawned']}/{flow['limit']} &nbsp;|&nbsp; "
            f"<b>Aktywnie teraz:</b> {flow['active']} "
            f"(na węzłach: {flow['on_nodes']}, w pociągach: {flow['in_trains']})"
            f"{spawn_note}"
        )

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
        train_line = ""
        if trains:
            train_line = "<br><b>W pociągach:</b> " + ", ".join(
                f"{name}: {onboard} os. (wolne miejsca: {free})" for name, onboard, free in trains
            )

        drt_fleet = model.drt_fleet_summary()
        drt_line = (
            f"<br><b>Flota DRT:</b> {model.count_drt()}/{model.num_drt} autobusów — "
            + ", ".join(f"{label}@węzeł{pos} ({mode})" for label, pos, mode in drt_fleet)
        )

        hotspots = ""
        if node_lines:
            hotspots = "<br><b>Najbardziej zajęte węzły:</b> " + " &nbsp;|&nbsp; ".join(node_lines)

        return f"{header}<br><b>Pasażerowie wg stanu:</b> {summary}{drt_line}{train_line}{hotspots}"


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
