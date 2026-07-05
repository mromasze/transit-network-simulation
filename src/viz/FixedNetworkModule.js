const TRANSIT_DASHBOARD_CSS = `
body.transit-dashboard {
  margin: 0;
  overflow: hidden;
  background: #f3f6f7;
  color: #1d2b33;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
body.transit-dashboard .container {
  width: 100% !important;
  max-width: none !important;
  padding: 10px 14px 14px !important;
}
body.transit-dashboard .page-header {
  margin: 0 0 8px !important;
  padding: 0 250px 8px 0 !important;
  border-bottom: 1px solid #d8e0e5 !important;
}
body.transit-dashboard .page-header h1,
body.transit-dashboard h1 {
  margin: 0 !important;
  font-size: 20px !important;
  line-height: 1.25 !important;
  letter-spacing: 0 !important;
  color: #17252d;
}
body.transit-dashboard .row {
  margin: 0 !important;
}
body.transit-dashboard .transit-main-column {
  float: none !important;
  width: 100% !important;
  max-width: none !important;
  padding: 0 !important;
}
body.transit-dashboard #elements.transit-main-column {
  flex: 1 1 auto !important;
  width: 100% !important;
  max-width: none !important;
  margin: 0 !important;
}
body.transit-dashboard #elements {
  display: grid;
  grid-template-columns: minmax(420px, min(58vw, calc(100vh - 118px))) minmax(330px, 1fr);
  grid-template-rows: auto auto minmax(0, 1fr) minmax(118px, 0.28fr);
  grid-template-areas:
    "status status"
    "overview overview"
    "map side"
    "map chart";
  gap: 10px;
  height: calc(100vh - 78px);
  min-height: 0;
  overflow: hidden;
  align-items: stretch;
}
body.transit-dashboard #elements-topbar.sim-status-bar {
  grid-area: status;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
  min-width: 0;
  padding: 8px 10px;
  border: 1px solid #d7e0e5;
  border-radius: 8px;
  background: #ffffff;
  color: #40545e;
  font-size: 12px;
  line-height: 1.2;
  box-shadow: 0 8px 24px rgba(35, 49, 58, 0.06);
}
body.transit-dashboard #elements-topbar.sim-status-bar br {
  display: none;
}
body.transit-dashboard #elements-topbar.sim-status-bar .badge {
  font-size: 11px;
}
body.transit-dashboard .sim-legend-card {
  grid-area: overview;
  min-width: 0;
}
body.transit-dashboard .sim-occupancy-card {
  grid-area: side;
  min-width: 0;
  overflow: auto;
}
body.transit-dashboard .sim-overview,
body.transit-dashboard .sim-ops,
body.transit-dashboard .sim-map-shell,
body.transit-dashboard .sim-chart-active,
body.transit-dashboard .sim-chart-done {
  background: #ffffff;
  border: 1px solid #d7e0e5;
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(35, 49, 58, 0.08);
}
body.transit-dashboard .sim-overview,
body.transit-dashboard .sim-ops {
  padding: 10px 12px;
}
body.transit-dashboard .sim-overview-main {
  display: grid;
  grid-template-columns: minmax(150px, 0.22fr) 1fr;
  gap: 12px;
  align-items: center;
}
body.transit-dashboard .sim-kicker {
  display: block;
  color: #60717b;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: uppercase;
}
body.transit-dashboard .sim-overview strong {
  display: block;
  font-size: 18px;
  line-height: 1.2;
}
body.transit-dashboard .sim-stat-row,
body.transit-dashboard .flow-header {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 6px;
}
body.transit-dashboard .sim-stat-row span,
body.transit-dashboard .flow-header span {
  min-width: 0;
  padding: 7px 8px;
  border: 1px solid #e3e9ed;
  border-radius: 6px;
  background: #f7fafb;
  color: #445660;
  font-size: 12px;
  line-height: 1.15;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
body.transit-dashboard .sim-stat-row b,
body.transit-dashboard .flow-header b {
  color: #17252d;
}
body.transit-dashboard .route-strip {
  display: flex;
  gap: 6px;
  margin-top: 8px;
  padding-bottom: 2px;
  overflow-x: auto;
  scrollbar-width: thin;
}
body.transit-dashboard .route-chip {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 6px;
  min-height: 27px;
  padding: 4px 8px;
  border: 1px solid #dde5e9;
  border-radius: 999px;
  background: #fbfcfd;
  color: #24343d;
  font-size: 12px;
}
body.transit-dashboard .route-swatch {
  width: 18px;
  height: 4px;
  border-radius: 99px;
}
body.transit-dashboard .sim-details {
  margin-top: 8px;
  padding-top: 7px;
  border-top: 1px solid #e5ecef;
}
body.transit-dashboard .sim-details summary {
  cursor: pointer;
  color: #22333c;
  font-weight: 700;
  list-style: none;
}
body.transit-dashboard .sim-details summary::-webkit-details-marker {
  display: none;
}
body.transit-dashboard .sim-details summary::after {
  content: "+";
  float: right;
  color: #52656f;
  font-weight: 800;
}
body.transit-dashboard .sim-details[open] summary::after {
  content: "-";
}
body.transit-dashboard .legend-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 6px;
  margin-top: 8px;
}
body.transit-dashboard .legend-grid span,
body.transit-dashboard .fleet-pill,
body.transit-dashboard .empty-note {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  padding: 6px 8px;
  border: 1px solid #e1e8ec;
  border-radius: 6px;
  background: #f8fafb;
  color: #344851;
  font-size: 12px;
  line-height: 1.25;
}
body.transit-dashboard .dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 999px;
}
body.transit-dashboard .dot-waiting { background: #2ecc71; }
body.transit-dashboard .dot-pickup { background: #27ae60; }
body.transit-dashboard .dot-hub { background: #f39c12; }
body.transit-dashboard .dot-drt { background: #85c1e9; }
body.transit-dashboard .vehicle-sample {
  display: inline-block;
  width: 18px;
  height: 12px;
  border-radius: 2px;
  background: #1a5276;
}
body.transit-dashboard .sim-muted,
body.transit-dashboard .sim-warning,
body.transit-dashboard .route-details {
  margin: 8px 0 0;
  color: #536671;
  font-size: 12px;
  line-height: 1.4;
}
body.transit-dashboard .sim-warning {
  color: #8a5a10;
  font-weight: 700;
}
body.transit-dashboard .sim-map-shell {
  grid-area: map;
  position: relative;
  min-height: 0;
  overflow: hidden;
}
body.transit-dashboard svg.FixedNetworkModule {
  display: block;
  width: 100%;
  height: 100%;
  min-height: 0;
  background: linear-gradient(180deg, #ffffff 0%, #f7fafb 100%);
}
body.transit-dashboard .sim-map-toolbar {
  position: absolute;
  top: 10px;
  left: 10px;
  z-index: 4;
  display: flex;
  gap: 6px;
}
body.transit-dashboard .sim-map-toolbar button,
body.transit-dashboard #transit-top-actions button {
  height: 32px;
  border: 1px solid #cbd6dc;
  border-radius: 8px;
  background: #ffffff;
  color: #20313a;
  font-weight: 700;
  line-height: 1;
  box-shadow: 0 4px 12px rgba(24, 38, 46, 0.12);
}
body.transit-dashboard .sim-map-toolbar button {
  min-width: 32px;
  padding: 0 10px;
}
body.transit-dashboard #transit-top-actions {
  display: flex;
  flex: 0 1 auto;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  margin-left: auto;
  max-width: min(100%, 280px);
}
body.transit-dashboard #transit-top-actions button {
  flex: 0 0 auto;
  min-width: 96px;
  padding: 0 12px;
}
body.transit-dashboard.controls-open #transit-controls-toggle,
body.transit-dashboard.show-completed-chart #transit-chart-toggle {
  background: #20313a;
  color: #ffffff;
  border-color: #20313a;
}
body.transit-dashboard .progress-track {
  height: 8px;
  margin: 8px 0;
  overflow: hidden;
  border-radius: 99px;
  background: #e6edf0;
}
body.transit-dashboard .progress-track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #2ecc71 0%, #2980b9 100%);
}
body.transit-dashboard .state-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-top: 9px;
}
body.transit-dashboard .state-card {
  min-width: 0;
  padding: 8px 9px;
  border: 1px solid #e0e8ec;
  border-left-width: 4px;
  border-radius: 7px;
  background: #fbfcfd;
}
body.transit-dashboard .state-card span {
  display: block;
  color: #60717b;
  font-size: 11px;
  font-weight: 700;
  line-height: 1.15;
}
body.transit-dashboard .state-card b {
  display: block;
  margin-top: 4px;
  color: #17252d;
  font-size: 23px;
  line-height: 1;
}
body.transit-dashboard .state-waiting { border-left-color: #2ecc71; }
body.transit-dashboard .state-pickup { border-left-color: #27ae60; }
body.transit-dashboard .state-drt { border-left-color: #2980b9; }
body.transit-dashboard .state-hub { border-left-color: #f39c12; }
body.transit-dashboard .state-train { border-left-color: #8e44ad; }
body.transit-dashboard .state-done { border-left-color: #7f8c8d; }
body.transit-dashboard .pill-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}
body.transit-dashboard .sim-ops h5 {
  margin: 10px 0 0;
  color: #344851;
  font-size: 12px;
  font-weight: 800;
}
body.transit-dashboard .sim-chart-active {
  grid-area: chart;
  width: 100% !important;
  height: 100% !important;
  min-height: 0 !important;
  padding: 8px;
  box-sizing: border-box;
}
body.transit-dashboard .sim-chart-active canvas,
body.transit-dashboard .sim-chart-done canvas {
  width: 100% !important;
  height: 100% !important;
}
body.transit-dashboard .sim-chart-done {
  display: none !important;
  position: fixed !important;
  right: 14px;
  bottom: 14px;
  z-index: 205;
  width: min(600px, calc(100vw - 28px)) !important;
  height: 230px !important;
  padding: 10px;
  box-sizing: border-box;
}
body.transit-dashboard.show-completed-chart .sim-chart-done {
  display: block !important;
}
body.transit-dashboard .transit-controls-panel {
  position: fixed !important;
  top: 58px !important;
  left: 14px !important;
  bottom: 14px !important;
  z-index: 205 !important;
  width: min(348px, calc(100vw - 28px)) !important;
  max-width: none !important;
  padding: 14px !important;
  overflow: auto !important;
  transform: translateX(calc(-100% - 32px));
  transition: transform 180ms ease;
  border: 1px solid #ccd8de;
  border-radius: 8px;
  background: #ffffff;
  box-shadow: 0 18px 45px rgba(22, 35, 43, 0.2);
}
body.transit-dashboard.controls-open .transit-controls-panel {
  transform: translateX(0);
}
body.transit-dashboard .transit-controls-panel h3,
body.transit-dashboard .transit-controls-panel h4 {
  margin: 0 0 12px !important;
  font-size: 16px !important;
  line-height: 1.2 !important;
}
body.transit-dashboard .transit-controls-panel label {
  color: #33464f;
  font-size: 12px;
  line-height: 1.25;
}
body.transit-dashboard .transit-controls-panel input[type="range"],
body.transit-dashboard .transit-controls-panel select {
  width: 100%;
}
body.transit-dashboard .transit-controls-panel .form-group,
body.transit-dashboard .transit-controls-panel p {
  margin-bottom: 10px !important;
}
body.transit-dashboard #transit-scrim {
  display: none;
  position: fixed;
  inset: 0;
  z-index: 200;
  background: rgba(17, 28, 35, 0.22);
}
body.transit-dashboard.controls-open #transit-scrim {
  display: block;
}
body.transit-dashboard .d3tooltip {
  max-width: 280px;
  padding: 9px 10px;
  border: 1px solid rgba(24, 38, 46, 0.18);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.98);
  box-shadow: 0 12px 30px rgba(24, 38, 46, 0.18);
  color: #1d2b33;
  font-size: 12px;
  line-height: 1.35;
  pointer-events: none;
}
@media (max-width: 1050px) {
  body.transit-dashboard {
    overflow: auto;
  }
  body.transit-dashboard .page-header {
    padding-right: 0 !important;
  }
  body.transit-dashboard #elements {
    grid-template-columns: 1fr;
    grid-template-rows: auto;
    grid-template-areas:
      "overview"
      "map"
      "side"
      "chart";
    height: auto;
    min-height: 0;
    overflow: visible;
    padding-bottom: 52px;
  }
  body.transit-dashboard .sim-map-shell {
    min-height: 360px;
    height: min(72vh, 620px);
  }
  body.transit-dashboard .sim-chart-active {
    min-height: 210px !important;
    height: 210px !important;
  }
  body.transit-dashboard .sim-stat-row,
  body.transit-dashboard .legend-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 640px) {
  body.transit-dashboard .container {
    padding: 8px !important;
  }
  body.transit-dashboard #elements-topbar.sim-status-bar #transit-top-actions {
    flex: 1 1 100%;
    justify-content: stretch;
    margin-left: 0;
    max-width: none;
  }
  body.transit-dashboard #transit-top-actions button {
    flex: 1 1 0;
    min-width: 0;
  }
  body.transit-dashboard .sim-overview-main,
  body.transit-dashboard .flow-header,
  body.transit-dashboard .state-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
`;

function installTransitDashboardChrome() {
  if (!document.getElementById("transit-dashboard-css")) {
    const style = document.createElement("style");
    style.id = "transit-dashboard-css";
    style.textContent = TRANSIT_DASHBOARD_CSS;
    document.head.appendChild(style);
  }

  document.body.classList.add("transit-dashboard");

  const elements = document.getElementById("elements");
  if (!elements) {
    return;
  }

  const mainColumn = elements.closest("[class*='col-']");
  if (mainColumn) {
    mainColumn.classList.add("transit-main-column");
  }

  const topbar = document.getElementById("elements-topbar");
  if (topbar) {
    topbar.classList.add("sim-status-bar");
  }

  const children = Array.from(elements.children);
  const textPanels = children.filter((element) => {
    return element.tagName === "DIV" &&
      element.id !== "elements-topbar" &&
      !element.classList.contains("sim-map-shell") &&
      !element.querySelector("canvas");
  });
  if (textPanels[0]) {
    textPanels[0].classList.add("sim-legend-card");
  }
  if (textPanels[1]) {
    textPanels[1].classList.add("sim-occupancy-card");
  }

  const chartBlocks = children.filter((element) => {
    return element.tagName === "CANVAS" || element.querySelector("canvas");
  });
  if (chartBlocks[0]) {
    chartBlocks[0].classList.add("sim-chart-active");
  }
  if (chartBlocks[1]) {
    chartBlocks[1].classList.add("sim-chart-done");
  }

  const paramsPanel = findParamsPanel(elements);
  document.querySelectorAll(".transit-controls-panel").forEach((panel) => {
    if (panel !== paramsPanel) {
      panel.classList.remove("transit-controls-panel");
    }
  });
  if (paramsPanel) {
    paramsPanel.classList.add("transit-controls-panel");
  }

  ensureTopActions();
  ensureScrim();
}

function findParamsPanel(elements) {
  const sidebar = document.getElementById("sidebar");
  if (sidebar && !sidebar.contains(elements)) {
    return sidebar;
  }

  const candidates = Array.from(document.querySelectorAll(
    "#model-params, .model-params, .row > [class*='col-'], form, div"
  ));
  const rawPanel = candidates.find((element) => {
    if (element === elements || element.contains(elements)) {
      return false;
    }
    if (element.id === "transit-top-actions" || element.id === "transit-scrim" || element.closest("#transit-top-actions, nav, .navbar")) {
      return false;
    }
    const text = element.textContent || "";
    const hasControl = Boolean(element.querySelector("input, select, button"));
    return hasControl && /Limit podr|Busy DRT|Model Parameters|Parametry/i.test(text);
  });

  if (!rawPanel) {
    return null;
  }

  return rawPanel.closest("#sidebar, .col-sm-2, .col-sm-3, .col-md-2, .col-md-3, [class*='col-']") || rawPanel;
}


function ensureTopActions() {
  let actions = document.getElementById("transit-top-actions");
  const topbar = document.getElementById("elements-topbar");
  const target = topbar || document.body;
  if (!actions) {
    actions = document.createElement("div");
    actions.id = "transit-top-actions";
  }
  if (actions.parentElement !== target) {
    target.appendChild(actions);
  }

  ensureButton(actions, "transit-controls-toggle", "Parametry", () => {
    document.body.classList.toggle("controls-open");
    syncButtonStates();
  });
  ensureButton(actions, "transit-chart-toggle", "Ukończone", () => {
    document.body.classList.toggle("show-completed-chart");
    syncButtonStates();
  });
  syncButtonStates();
}

function ensureButton(parent, id, text, handler) {
  let button = document.getElementById(id);
  if (!button) {
    button = document.createElement("button");
    button.id = id;
    button.type = "button";
    button.textContent = text;
    parent.appendChild(button);
  }
  if (!button.dataset.ready) {
    button.addEventListener("click", handler);
    button.dataset.ready = "true";
  }
  return button;
}

function syncButtonStates() {
  const controlsButton = document.getElementById("transit-controls-toggle");
  const chartButton = document.getElementById("transit-chart-toggle");
  if (controlsButton) {
    controlsButton.setAttribute("aria-expanded", document.body.classList.contains("controls-open") ? "true" : "false");
  }
  if (chartButton) {
    chartButton.setAttribute("aria-expanded", document.body.classList.contains("show-completed-chart") ? "true" : "false");
  }
}

function ensureScrim() {
  let scrim = document.getElementById("transit-scrim");
  if (!scrim) {
    scrim = document.createElement("div");
    scrim.id = "transit-scrim";
    document.body.appendChild(scrim);
    scrim.addEventListener("click", () => {
      document.body.classList.remove("controls-open", "show-completed-chart");
      syncButtonStates();
    });
  }

  if (!document.body.dataset.transitEscReady) {
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        document.body.classList.remove("controls-open", "show-completed-chart");
        syncButtonStates();
      }
    });
    document.body.dataset.transitEscReady = "true";
  }
}

const FixedNetworkModule = function (svg_width, svg_height) {
  installTransitDashboardChrome();

  const mapShell = d3
    .select("#elements")
    .append("div")
    .attr("class", "sim-map-shell");

  const toolbar = mapShell
    .append("div")
    .attr("class", "sim-map-toolbar");

  const svg = mapShell
    .append("svg")
    .attr("class", "FixedNetworkModule")
    .attr("viewBox", `0 0 ${svg_width} ${svg_height}`)
    .attr("preserveAspectRatio", "xMidYMid meet");

  const width = svg_width;
  const height = svg_height;
  const g = svg.append("g").classed("network_root", true);

  const tooltip = d3
    .select("body")
    .append("div")
    .attr("class", "d3tooltip")
    .style("opacity", 0);

  const showTooltip = (event, html) => {
    const left = Math.min(event.pageX + 12, window.scrollX + window.innerWidth - 300);
    const top = Math.max(event.pageY - 12, window.scrollY + 8);
    tooltip.transition().duration(160).style("opacity", 0.96);
    tooltip
      .html(html)
      .style("left", left + "px")
      .style("top", top + "px");
  };

  const hideTooltip = () => {
    tooltip.transition().duration(220).style("opacity", 0);
  };

  const zoom = d3
    .zoom()
    .scaleExtent([0.45, 6])
    .translateExtent([[-90, -90], [width + 90, height + 90]])
    .on("zoom", (event) => {
      g.attr("transform", event.transform);
    });

  const resetZoom = () => {
    svg.transition().duration(220).call(zoom.transform, d3.zoomIdentity);
  };

  const zoomBy = (factor) => {
    svg.transition().duration(160).call(zoom.scaleBy, factor);
  };

  toolbar
    .append("button")
    .attr("type", "button")
    .attr("title", "Przybliż")
    .text("+")
    .on("click", () => zoomBy(1.25));

  toolbar
    .append("button")
    .attr("type", "button")
    .attr("title", "Oddal")
    .text("-")
    .on("click", () => zoomBy(0.8));

  toolbar
    .append("button")
    .attr("type", "button")
    .attr("title", "Wycentruj mapę")
    .text("Centruj")
    .on("click", resetZoom);

  svg.call(zoom);
  svg.call(zoom.transform, d3.zoomIdentity);

  const links = g.append("g").attr("class", "links");
  const nodes = g.append("g").attr("class", "nodes");
  const labels = g.append("g").attr("class", "labels");
  const drtLayer = g.append("g").attr("class", "drt-vehicles");
  const drtLabels = g.append("g").attr("class", "drt-labels");

  requestAnimationFrame(installTransitDashboardChrome);
  window.setTimeout(installTransitDashboardChrome, 200);
  window.setTimeout(installTransitDashboardChrome, 1000);

  this.render = (data) => {
    installTransitDashboardChrome();

    const graph = JSON.parse(JSON.stringify(data));
    const nodeById = new Map(graph.nodes.map((n) => [n.id, n]));

    const resolveNode = (ref) => (typeof ref === "object" ? ref : nodeById.get(ref));

    const linkData = graph.edges.map((edge) => {
      const source = resolveNode(edge.source);
      const target = resolveNode(edge.target);
      return { ...edge, source, target };
    });

    links
      .selectAll("line")
      .data(linkData, (d) => `${d.source.id}-${d.target.id}`)
      .join("line")
      .attr("x1", (d) => d.source.x)
      .attr("y1", (d) => d.source.y)
      .attr("x2", (d) => d.target.x)
      .attr("y2", (d) => d.target.y)
      .attr("stroke-width", (d) => d.width)
      .attr("stroke", (d) => d.color)
      .attr("stroke-linecap", "round");

    nodes
      .selectAll("circle")
      .data(graph.nodes, (d) => d.id)
      .join("circle")
      .attr("cx", (d) => d.x)
      .attr("cy", (d) => d.y)
      .attr("r", (d) => d.size)
      .attr("fill", (d) => d.color)
      .attr("stroke", "#ffffff")
      .attr("stroke-width", 1.5)
      .on("mouseover", function (event, d) {
        showTooltip(event, d.tooltip);
      })
      .on("mouseout", hideTooltip);

    labels
      .selectAll("text")
      .data(graph.nodes.filter((n) => n.badge), (d) => d.id)
      .join("text")
      .attr("x", (d) => d.x)
      .attr("y", (d) => d.y)
      .attr("text-anchor", "middle")
      .attr("dy", "0.35em")
      .attr("font-size", "10px")
      .attr("font-weight", "bold")
      .attr("fill", "#17252d")
      .attr("pointer-events", "none")
      .text((d) => d.badge);

    const drtVehicles = graph.drt_vehicles || [];

    drtLayer
      .selectAll("rect")
      .data(drtVehicles, (d) => d.id)
      .join("rect")
      .attr("x", (d) => d.x - 8)
      .attr("y", (d) => d.y - 6)
      .attr("width", 16)
      .attr("height", 12)
      .attr("rx", 2)
      .attr("fill", "#1a5276")
      .attr("stroke", "#ffffff")
      .attr("stroke-width", 2)
      .on("mouseover", function (event, d) {
        showTooltip(event, d.tooltip);
      })
      .on("mouseout", hideTooltip);

    drtLabels
      .selectAll("text")
      .data(drtVehicles, (d) => d.id)
      .join("text")
      .attr("x", (d) => d.x)
      .attr("y", (d) => d.y + 1)
      .attr("text-anchor", "middle")
      .attr("dy", "0.35em")
      .attr("font-size", "8px")
      .attr("font-weight", "bold")
      .attr("fill", "#ffffff")
      .attr("pointer-events", "none")
      .text((d) => d.label);
  };

  this.reset = () => {
    resetZoom();
  };
};
