const FixedNetworkModule = function (svg_width, svg_height) {
  const svg = d3.create("svg");
  svg
    .attr("class", "FixedNetworkModule")
    .attr("width", svg_width)
    .attr("height", svg_height)
    .style("border", "1px dotted");

  document.getElementById("elements").appendChild(svg.node());

  const width = +svg.attr("width");
  const height = +svg.attr("height");
  const g = svg.append("g").classed("network_root", true);

  const tooltip = d3
    .select("body")
    .append("div")
    .attr("class", "d3tooltip")
    .style("opacity", 0);

  const showTooltip = (event, html) => {
    tooltip.transition().duration(200).style("opacity", 0.95);
    tooltip
      .html(html)
      .style("left", event.pageX + 12 + "px")
      .style("top", event.pageY - 12 + "px");
  };

  const hideTooltip = () => {
    tooltip.transition().duration(300).style("opacity", 0);
  };

  const zoom = d3.zoom().on("zoom", (event) => {
    g.attr("transform", event.transform);
  });

  svg.call(zoom);
  svg.call(zoom.transform, d3.zoomIdentity.translate(width / 2, height / 2));

  const links = g.append("g").attr("class", "links");
  const nodes = g.append("g").attr("class", "nodes");
  const labels = g.append("g").attr("class", "labels");
  const drtLayer = g.append("g").attr("class", "drt-vehicles");
  const drtLabels = g.append("g").attr("class", "drt-labels");

  this.render = (data) => {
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
      .attr("stroke", (d) => d.color);

    nodes
      .selectAll("circle")
      .data(graph.nodes, (d) => d.id)
      .join("circle")
      .attr("cx", (d) => d.x)
      .attr("cy", (d) => d.y)
      .attr("r", (d) => d.size)
      .attr("fill", (d) => d.color)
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
      .attr("fill", "#1a1a1a")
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

  this.reset = () => {};
};
