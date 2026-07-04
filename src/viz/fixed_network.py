from __future__ import annotations

import os

from mesa_viz_tornado.ModularVisualization import D3_JS_FILE, VisualizationElement


class FixedNetworkModule(VisualizationElement):
    """Mapa sieci bez symulacji sił D3 — węzły pozostają na ustalonych współrzędnych."""

    local_dir = os.path.dirname(__file__)
    local_includes = ["FixedNetworkModule.js"]
    package_includes = [D3_JS_FILE]

    def __init__(self, portrayal_method, canvas_height=500, canvas_width=500):
        self.portrayal_method = portrayal_method
        self.canvas_height = canvas_height
        self.canvas_width = canvas_width
        new_element = f"new FixedNetworkModule({self.canvas_width}, {self.canvas_height})"
        self.js_code = "elements.push(" + new_element + ");"

    def render(self, model):
        return self.portrayal_method(model)
