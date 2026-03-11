const MAP_URL = "/static/maps/world_map_clean.svg";

function parseGameData() {
  const node = document.getElementById("game-data");
  if (!node) {
    return null;
  }
  try {
    return JSON.parse(node.textContent || "{}");
  } catch (error) {
    console.error("Failed to parse game data", error);
    return null;
  }
}

function updateMapFromState(state) {
  if (!state) {
    return;
  }
  const svg = document.querySelector("#map-container svg");
  if (!svg) {
    return;
  }

  const selection = state.selection || {};
  const territories = state.territories || {};
  const players = state.players || [];
  const playerColors = Object.fromEntries(players.map((player) => [player.id, player.color]));

  Object.values(territories).forEach((territory) => {
    const path = svg.getElementById(territory.id);
    if (!path) {
      return;
    }
    const ownerColor = playerColors[territory.owner] || "#d1c9c1";
    // Inline style overrides the SVG's .country { fill: none; } rule.
    path.style.fill = ownerColor;
    path.style.fillOpacity = "0.9";
    path.style.stroke = "#ffffff";
    path.classList.toggle("is-selected", territory.id === selection.source || territory.id === selection.target);
  });

  let labels = svg.querySelector("#troop-labels");
  if (!labels) {
    labels = document.createElementNS("http://www.w3.org/2000/svg", "g");
    labels.setAttribute("id", "troop-labels");
    svg.appendChild(labels);
  }

  labels.innerHTML = "";
  Object.values(territories).forEach((territory) => {
    const path = svg.getElementById(territory.id);
    if (!path) {
      return;
    }
    const bbox = path.getBBox();
    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("x", `${bbox.x + bbox.width / 2}`);
    text.setAttribute("y", `${bbox.y + bbox.height / 2}`);
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("dominant-baseline", "central");
    text.setAttribute("class", "troop-label");
    text.textContent = `${territory.troops}`;
    labels.appendChild(text);
  });
}

function selectTerritoryPaths(svg) {
  let paths = svg.querySelectorAll("path.territory");
  if (paths.length === 0) {
    const layer = svg.querySelector("g#layer4");
    if (layer) {
      paths = layer.querySelectorAll("path[id]");
    }
  }
  if (paths.length === 0) {
    paths = svg.querySelectorAll("path[id]");
  }
  return paths;
}

function enhanceTerritories(svg) {
  const paths = selectTerritoryPaths(svg);
  paths.forEach((path) => {
    const territoryId = path.getAttribute("id");
    if (!territoryId) {
      return;
    }
    path.classList.add("territory");
    path.setAttribute("hx-post", "/select-territory");
    path.setAttribute("hx-trigger", "click");
    path.setAttribute("hx-target", "#game-panel");
    path.setAttribute("hx-swap", "outerHTML");
    path.setAttribute("hx-vals", JSON.stringify({ territory_id: territoryId }));
  });
  if (window.htmx) {
    window.htmx.process(svg);
  }
}

async function loadMap() {
  const container = document.getElementById("map-container");
  if (!container) {
    return;
  }
  const response = await fetch(MAP_URL);
  const svgText = await response.text();
  container.innerHTML = svgText;
  const svg = container.querySelector("svg");
  if (svg) {
    svg.setAttribute("role", "img");
  }
  enhanceTerritories(container);
  updateMapFromState(parseGameData());
}

function initZoomControls() {
  const zoomIn = document.getElementById("zoom-in");
  const zoomOut = document.getElementById("zoom-out");
  const zoomReset = document.getElementById("zoom-reset");
  const container = document.getElementById("map-container");
  if (!zoomIn || !zoomOut || !zoomReset || !container) {
    return;
  }

  let scale = 1;
  const applyZoom = () => {
    const svg = container.querySelector("svg");
    if (!svg) {
      return;
    }
    svg.style.transform = `scale(${scale})`;
  };

  zoomIn.addEventListener("click", () => {
    scale = Math.min(2.5, Math.round((scale + 0.1) * 10) / 10);
    applyZoom();
  });

  zoomOut.addEventListener("click", () => {
    scale = Math.max(0.6, Math.round((scale - 0.1) * 10) / 10);
    applyZoom();
  });

  zoomReset.addEventListener("click", () => {
    scale = 1;
    applyZoom();
  });
}

document.addEventListener("DOMContentLoaded", () => {
  loadMap();
  initZoomControls();
});

document.body.addEventListener("htmx:afterSwap", (event) => {
  if (event.target && event.target.id === "game-panel") {
    updateMapFromState(parseGameData());
  }
});
