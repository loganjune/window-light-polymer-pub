import {
  classifyPairedMaeChange,
  diameterChartDomain,
  formatPairedMaeChange,
  interpolateEvidence,
} from "./web_logic.mjs?v=__POLLY_ASSET_VERSION__";

const SVG_NS = "http://www.w3.org/2000/svg";
const ASSET_VERSION = "__POLLY_ASSET_VERSION__";

function versionedDataUrl(relativePath) {
  const url = new URL(relativePath, document.baseURI);
  url.searchParams.set("v", ASSET_VERSION);
  return url;
}

const MODEL_CARD_URL = versionedDataUrl("./data/polly-tg-model-card.json");
const PALS_EVIDENCE_URL = versionedDataUrl("./data/polly-pals-evidence.json");
const VALIDATION_STATUS_URL = versionedDataUrl("./data/scientific-validation-status.json");
const MD_OPENINGS_URL = versionedDataUrl("./data/md-full-ramp-openings.json");

const modes = {
  thermoplastic: {
    family: "Thermoplastic polyurethane",
    summary: "Mostly linear segmented chains, held together in places by reversible hard-domain associations.",
    architecture: "Segmented chains",
    junction: "Physical domains",
    heatResponse: "Mobility rises",
    reshaping: "Often possible",
    note: "Dashed lines mark reversible associations—not new covalent bonds between chains.",
    heatedNote: "Heat weakens physical associations and increases chain mobility. A real processing window is grade-specific.",
  },
  thermoset: {
    family: "Thermoset polyurethane",
    summary: "A three-dimensional network in which covalent junctions permanently connect the polymer chains.",
    architecture: "Crosslinked network",
    junction: "Covalent bonds",
    heatResponse: "Network remains",
    reshaping: "Not by melting",
    note: "Filled junctions mark covalent crosslinks created by multifunctional reactants.",
    heatedNote: "Heat can soften segments, but the covalent network does not melt apart; excessive heat causes degradation.",
  },
};

const segmentFamilies = {
  polyether: {
    label: "Polyether",
    motif: "—R—O—R—O—",
    copy: "Polyether soft segments place ether oxygens along a flexible backbone. They change segment behavior, but they do not by themselves decide whether the whole polyurethane is a thermoplastic or thermoset.",
  },
  polyester: {
    label: "Polyester",
    motif: "—R—C(=O)—O—R—",
    copy: "Polyester soft segments add ester groups to the flexible block. The segment chemistry changes intermolecular interactions and durability, while overall functionality still controls chain versus network topology.",
  },
  polycaprolactone: {
    label: "Polycaprolactone",
    motif: "—R—C(=O)—O—(CH₂)₅—",
    copy: "Polycaprolactone is a semicrystalline polyester soft segment. Its melting transition can produce a pronounced change in local free-volume behavior, so Polly keeps it separate from the broader polyester category.",
  },
  polycarbonate: {
    label: "Polycarbonate",
    motif: "—R—O—C(=O)—O—R—",
    copy: "Polycarbonate soft segments contain carbonate groups within the flexible block. This is a chemistry choice inside the architecture, not a synonym for thermoplastic or thermoset behavior.",
  },
};

const state = {
  mode: "thermoplastic",
  segment: "polyether",
  heated: false,
};

const THEME_STORAGE_KEY = "polly-color-profile";
const themeButtons = [...document.querySelectorAll("[data-theme-option]")];

function applyTheme(theme, persist = true) {
  const selectedTheme = theme === "blue-red" ? "blue-red" : "blue";
  document.documentElement.dataset.theme = selectedTheme;
  themeButtons.forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.themeOption === selectedTheme));
  });
  if (persist) {
    try {
      localStorage.setItem(THEME_STORAGE_KEY, selectedTheme);
    } catch (error) {
      // Theme selection still works for this page when storage is blocked.
    }
  }
}

applyTheme(document.documentElement.dataset.theme, false);
themeButtons.forEach((button) => {
  button.addEventListener("click", () => applyTheme(button.dataset.themeOption));
});

const canvas = document.querySelector("#polymer-canvas");
const modeButtons = [...document.querySelectorAll(".mode-button")];
const heatButton = document.querySelector("#heat-button");
const segmentSelect = document.querySelector("#soft-segment");
const temperatureSlider = document.querySelector("#temperature-slider");
const temperatureOutput = document.querySelector("#temperature-output");
const tgLabel = document.querySelector("#tg-label");
const tgAnchor = document.querySelector("#tg-anchor");
const additiveSizeInput = document.querySelector("#additive-size");
const additiveSizeOutput = document.querySelector("#additive-size-output");
const openingNow = document.querySelector("#opening-now");
const sizeCrossing = document.querySelector("#size-crossing");
const openingBand = document.querySelector("#opening-band");
const openingCurve = document.querySelector("#opening-curve");
const tgLine = document.querySelector("#tg-line");
const additiveLine = document.querySelector("#additive-line");
const additiveLineLabel = document.querySelector("#additive-line-label");
const temperatureCursor = document.querySelector("#temperature-cursor");
const temperaturePoint = document.querySelector("#temperature-point");
const evidencePoints = document.querySelector("#evidence-points");
const diameterTickLabels = [...document.querySelectorAll("[data-diameter-tick]")];
const temperatureMinLabel = document.querySelector("#temperature-min-label");
const temperatureTgLabel = document.querySelector("#temperature-tg-label");
const temperatureMaxLabel = document.querySelector("#temperature-max-label");
const openingLabel = document.querySelector("#opening-label");
const mapStatusTitle = document.querySelector("#map-status-title");
const mapStatusCopy = document.querySelector("#map-status-copy");
const thermalBoundaryCopy = document.querySelector("#thermal-boundary-copy");
const diameterYLabel = document.querySelector("#diameter-y-label");
const thermalSvgDescription = document.querySelector("#thermal-svg-description");
const mapSourceLinks = document.querySelector("#map-source-links");
const linkedPalsSelection = document.querySelector("#linked-pals-selection");
const curveSelectionTitle = document.querySelector("#curve-selection-title");
const curveSelectionDetail = document.querySelector("#curve-selection-detail");
const validationStatusBody = document.querySelector("#validation-status-body");
const mdOpeningPlot = document.querySelector("#md-opening-plot");
const mdChartDescription = document.querySelector("#md-chart-svg-description");
const mdChartSummary = document.querySelector("#md-chart-summary");
const mdProbeBars = document.querySelector("#md-probe-bars");
const mdResultHeading = document.querySelector("#md-result-heading");
const mdResultCopy = document.querySelector("#md-result-copy");
const mdFailureCopy = document.querySelector("#md-failure-copy");
const mdMethodCopy = document.querySelector("#md-method-copy");
const mdGridSensitivity = document.querySelector("#md-grid-sensitivity");
const mdReplication = document.querySelector("#md-replication");
const mdExternalComparison = document.querySelector("#md-external-comparison");

let polyurethaneTgAnchor = null;
let defaultTgAnchor = null;
let defaultTemperatureRange = { minimum: 200, maximum: 520 };
let palsProxyArtifact = null;

function svg(tag, attributes = {}, text = "") {
  const node = document.createElementNS(SVG_NS, tag);
  Object.entries(attributes).forEach(([name, value]) => node.setAttribute(name, value));
  if (text) node.textContent = text;
  return node;
}

function addLabel(group, x, y, label, className = "diagram-label") {
  group.append(svg("text", { x, y, class: className, "text-anchor": "middle" }, label));
}

function drawSegmentedChain(group, y, shift, reversed = false) {
  const direction = reversed ? -1 : 1;
  const xShift = state.heated ? shift : 0;
  const wave = state.heated ? 18 : 8;
  const path = `M 58 ${y} C 150 ${y - wave}, 210 ${y + wave}, 300 ${y} S 470 ${y - wave}, 702 ${y}`;
  group.append(svg("path", { d: path, class: "chain-backbone", transform: `translate(${xShift} 0)` }));

  const softBlocks = [88, 320, 558];
  const hardBlocks = [232, 480];
  softBlocks.forEach((x) => {
    const width = 112;
    group.append(svg("rect", {
      x: x + xShift,
      y: y - 17,
      width,
      height: 34,
      rx: 17,
      class: "soft-block",
    }));
  });
  hardBlocks.forEach((x) => {
    const adjustedX = x + xShift + direction * (state.heated ? 5 : 0);
    group.append(svg("rect", {
      x: adjustedX,
      y: y - 20,
      width: 62,
      height: 40,
      rx: 5,
      class: "hard-block",
    }));
    [adjustedX - 10, adjustedX + 72].forEach((linkX) => {
      group.append(svg("circle", { cx: linkX, cy: y, r: 7, class: "urethane-node" }));
    });
  });
}

function drawThermoplastic() {
  const group = svg("g", { class: `polymer-diagram ${state.heated ? "is-heated" : ""}` });
  const rows = [108, 215, 322];
  const shifts = [-18, 24, -12];
  rows.forEach((y, index) => drawSegmentedChain(group, y, shifts[index], index % 2 === 1));

  [264, 512].forEach((x) => {
    [128, 235].forEach((y) => {
      const bond = svg("line", {
        x1: x,
        y1: y,
        x2: x,
        y2: y + 67,
        class: "physical-bond",
      });
      if (state.heated) bond.classList.add("is-weakened");
      group.append(bond);
    });
  });

  addLabel(group, 145, 65, `${segmentFamilies[state.segment].label} soft segment`, "diagram-label emphasis");
  addLabel(group, 510, 65, "Hard segment domain", "diagram-label emphasis");
  addLabel(group, 380, 400, state.heated ? "physical associations loosen • chains gain mobility" : "dashed lines = reversible physical associations");
  canvas.append(group);
}

function drawNetworkEdge(group, from, to, index) {
  const midpoint = {
    x: (from.x + to.x) / 2,
    y: (from.y + to.y) / 2,
  };
  group.append(svg("line", {
    x1: from.x,
    y1: from.y,
    x2: to.x,
    y2: to.y,
    class: "network-edge",
  }));
  group.append(svg("circle", {
    cx: midpoint.x,
    cy: midpoint.y,
    r: 7,
    class: "urethane-node",
  }));
  if (index % 2 === 0) {
    group.append(svg("rect", {
      x: midpoint.x - 30,
      y: midpoint.y - 12,
      width: 22,
      height: 24,
      rx: 4,
      class: "hard-block",
      transform: `rotate(${Math.atan2(to.y - from.y, to.x - from.x) * 180 / Math.PI} ${midpoint.x - 19} ${midpoint.y})`,
    }));
  }
}

function drawThermoset() {
  const group = svg("g", { class: `polymer-diagram network ${state.heated ? "is-heated" : ""}` });
  const nodes = [
    { x: 105, y: 105 },
    { x: 350, y: 82 },
    { x: 630, y: 120 },
    { x: 195, y: 245 },
    { x: 470, y: 228 },
    { x: 675, y: 325 },
    { x: 320, y: 350 },
    { x: 75, y: 340 },
  ];
  const edges = [
    [0, 1], [1, 2], [0, 3], [1, 3], [1, 4], [2, 4], [2, 5], [3, 4], [3, 6], [3, 7], [4, 5], [4, 6], [5, 6], [6, 7],
  ];
  edges.forEach(([left, right], index) => drawNetworkEdge(group, nodes[left], nodes[right], index));
  nodes.forEach((node) => {
    group.append(svg("circle", { cx: node.x, cy: node.y, r: 14, class: "crosslink-node" }));
    group.append(svg("circle", { cx: node.x, cy: node.y, r: 4, class: "crosslink-core" }));
  });

  addLabel(group, 138, 65, `${segmentFamilies[state.segment].label} network strand`, "diagram-label emphasis");
  addLabel(group, 555, 65, "Covalent junction", "diagram-label emphasis");
  addLabel(group, 380, 405, state.heated ? "segments move more • covalent network remains" : "filled nodes = permanent covalent crosslinks");
  canvas.append(group);
}

function updateCanvas() {
  [...canvas.children].forEach((child) => {
    if (!child.matches("title, desc")) child.remove();
  });
  const title = canvas.querySelector("title");
  const description = canvas.querySelector("desc");
  if (state.mode === "thermoplastic") {
    title.textContent = "Thermoplastic polyurethane structure";
    description.textContent = state.heated
      ? "Three segmented chains with weakened physical associations and increased mobility."
      : "Three segmented chains connected by reversible physical associations.";
    drawThermoplastic();
  } else {
    title.textContent = "Thermoset polyurethane structure";
    description.textContent = state.heated
      ? "A heated covalently crosslinked polyurethane network whose junctions remain connected."
      : "A three-dimensional polyurethane network with permanent covalent junctions.";
    drawThermoset();
  }
}

function updateCopy() {
  const mode = modes[state.mode];
  document.querySelector("#family-name").textContent = mode.family;
  document.querySelector("#family-summary").textContent = mode.summary;
  document.querySelector("#architecture").textContent = mode.architecture;
  document.querySelector("#junction").textContent = mode.junction;
  document.querySelector("#heat-response").textContent = state.heated
    ? (state.mode === "thermoplastic" ? "Associations weaken" : "Crosslinks persist")
    : mode.heatResponse;
  document.querySelector("#reshaping").textContent = mode.reshaping;
  document.querySelector("#structure-note").textContent = state.heated ? mode.heatedNote : mode.note;
  document.querySelector("#segment-copy").textContent = segmentFamilies[state.segment].copy;

  const legend = document.querySelector("#junction-legend");
  legend.innerHTML = state.mode === "thermoplastic"
    ? '<i class="swatch physical" aria-hidden="true"></i>Physical association'
    : '<i class="swatch covalent" aria-hidden="true"></i>Covalent crosslink';

  heatButton.textContent = state.heated ? "Cool sample" : "Apply heat";
  heatButton.setAttribute("aria-pressed", String(state.heated));
}

function render() {
  updateCanvas();
  updateCopy();
}

function metricK(value) {
  return `${Number(value).toFixed(1)} K`;
}

function selectedProxyCurve() {
  if (!palsProxyArtifact) return null;
  return palsProxyArtifact.curves[`${state.mode}:${state.segment}`] || null;
}

function openingAt(temperature) {
  const curve = selectedProxyCurve();
  const observation = curve ? interpolateEvidence(curve, temperature) : null;
  return observation ? {
    diameter: observation.diameter_a,
    uncertainty: observation.diameter_uncertainty_a,
  } : null;
}

function configureThermalRange() {
  const curve = selectedProxyCurve();
  if (curve) {
    temperatureSlider.min = String(Math.floor(curve.temperature_range_k[0]));
    temperatureSlider.max = String(Math.ceil(curve.temperature_range_k[1]));
    polyurethaneTgAnchor = curve.tg_k === null ? null : Number(curve.tg_k);
    temperatureSlider.disabled = false;
  } else {
    temperatureSlider.min = String(defaultTemperatureRange.minimum);
    temperatureSlider.max = String(defaultTemperatureRange.maximum);
    polyurethaneTgAnchor = null;
    temperatureSlider.disabled = true;
  }
  const minimum = Number(temperatureSlider.min);
  const maximum = Number(temperatureSlider.max);
  const current = Number(temperatureSlider.value);
  temperatureSlider.value = String(curve?.display_mode === "observations_only"
    ? curve.points[0].temperature_k
    : current < minimum || current > maximum || !Number.isFinite(current)
      ? Math.round((minimum + maximum) / 2)
      : current);
}

function chartPath(points) {
  return points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x.toFixed(2)} ${point.y.toFixed(2)}`).join(" ");
}

function renderSourceLinks(curve) {
  mapSourceLinks.replaceChildren();
  if (!curve || !Array.isArray(curve.sources) || !curve.sources.length) {
    mapSourceLinks.textContent = "No matched source for this selection.";
    return;
  }
  mapSourceLinks.append("Source: ");
  curve.sources.forEach((source, index) => {
    if (index) mapSourceLinks.append(" · ");
    const link = document.createElement("a");
    link.href = source.doi ? `https://doi.org/${source.doi}` : source.url;
    link.target = "_blank";
    link.rel = "noreferrer";
    link.textContent = source.doi ? `DOI ${source.doi}` : source.source_id;
    link.title = source.citation;
    mapSourceLinks.append(link);
  });
}

function updateThermalProxy() {
  const temperature = Number(temperatureSlider.value);
  const additiveSize = Math.min(12, Math.max(2, Number(additiveSizeInput.value) || 5));
  const minimumTemperature = Number(temperatureSlider.min);
  const maximumTemperature = Number(temperatureSlider.max);
  const curve = selectedProxyCurve();
  const diameterDomain = diameterChartDomain(curve);
  const chart = {
    left: 78,
    right: 680,
    top: 40,
    bottom: 300,
    minimumOpening: diameterDomain.minimum,
    maximumOpening: diameterDomain.maximum,
  };
  const x = (value) => chart.left + (value - minimumTemperature) / (maximumTemperature - minimumTemperature) * (chart.right - chart.left);
  const y = (value) => chart.bottom - (value - chart.minimumOpening) / (chart.maximumOpening - chart.minimumOpening) * (chart.bottom - chart.top);
  const additiveY = y(additiveSize);
  const additiveBelowAxis = additiveSize < chart.minimumOpening;
  const additiveAboveAxis = additiveSize > chart.maximumOpening;
  const displayedAdditiveY = Math.max(chart.top, Math.min(chart.bottom, additiveY));
  const selectionTitle = `${modes[state.mode].family} · ${segmentFamilies[state.segment].label}`;
  linkedPalsSelection.textContent = selectionTitle;
  curveSelectionTitle.textContent = selectionTitle;
  curveSelectionDetail.textContent = curve
    ? `Matched literature series: ${curve.label}`
    : "No matched numeric PALS curve is available for this selection.";
  diameterTickLabels.forEach((label, index) => {
    const value = diameterDomain.ticks[index];
    label.textContent = `${value.toFixed(2).replace(/\.00$/, "").replace(/(\.\d)0$/, "$1")}${index === diameterTickLabels.length - 1 ? " Å" : ""}`;
  });
  additiveSizeOutput.textContent = `${additiveSize.toFixed(1)} Å`;
  additiveLine.setAttribute("y1", String(displayedAdditiveY));
  additiveLine.setAttribute("y2", String(displayedAdditiveY));
  additiveLine.classList.toggle("offscale", additiveBelowAxis || additiveAboveAxis);
  additiveLineLabel.setAttribute("y", String(Math.max(chart.top + 14, Math.min(chart.bottom - 8, displayedAdditiveY - 8))));
  additiveLineLabel.textContent = additiveBelowAxis
    ? `${additiveSize.toFixed(1)} Å reference ↓ below axis`
    : additiveAboveAxis
      ? `${additiveSize.toFixed(1)} Å reference ↑ above axis`
      : `${additiveSize.toFixed(1)} Å size reference`;

  if (!curve) {
    temperatureOutput.textContent = "No evidence";
    openingNow.textContent = "Not available";
    sizeCrossing.textContent = "Not available · no matched evidence";
    openingCurve.setAttribute("d", "");
    openingBand.setAttribute("d", "");
    evidencePoints.replaceChildren();
    tgLine.setAttribute("visibility", "hidden");
    temperatureCursor.setAttribute("visibility", "hidden");
    temperaturePoint.setAttribute("visibility", "hidden");
    temperatureMinLabel.textContent = "—";
    temperatureMaxLabel.textContent = "—";
    temperatureTgLabel.textContent = "No matched curve";
    tgLabel.textContent = "Tg for this selection";
    tgAnchor.textContent = "Not reported for this selection";
    openingLabel.textContent = "PALS local-cavity observation now";
    diameterYLabel.textContent = "diameter (Å) · adaptive axis";
    thermalSvgDescription.textContent = "No matched temperature-resolved PALS evidence is available for this selection.";
    mapStatusTitle.textContent = "No matched PALS evidence";
    mapStatusCopy.textContent = "Polly does not invent a fallback curve. Add a traceable matched series before making a temperature comparison.";
    thermalBoundaryCopy.textContent = "No opening or crossing is estimated without matched evidence.";
    renderSourceLinks(null);
    return;
  }

  const samples = curve.display_mode === "piecewise_linear"
    ? Array.from({ length: 81 }, (_, index) => minimumTemperature + (maximumTemperature - minimumTemperature) * index / 80)
    : [];
  const sampleOpenings = samples.map((value) => openingAt(value));
  const middle = samples.map((value, index) => ({ x: x(value), y: y(sampleOpenings[index].diameter) }));
  const hasCompleteUncertainty = sampleOpenings.length > 0
    && sampleOpenings.every((opening) => opening.uncertainty !== null);
  const upper = samples.map((value, index) => ({ x: x(value), y: y(sampleOpenings[index].diameter + sampleOpenings[index].uncertainty) }));
  const lower = [...samples].reverse().map((value, reverseIndex) => {
    const index = samples.length - 1 - reverseIndex;
    return { x: x(value), y: y(sampleOpenings[index].diameter - sampleOpenings[index].uncertainty) };
  });
  const currentOpening = openingAt(temperature);
  const cursorX = x(temperature);

  temperatureOutput.textContent = metricK(temperature);
  openingNow.textContent = currentOpening
    ? `${currentOpening.diameter.toFixed(2)} Å · ${curve.display_mode === "piecewise_linear" ? "PALS display interpolation" : "reported observation"}`
    : "Not observed at this temperature";
  sizeCrossing.textContent = "No transport threshold can be inferred from a local-cavity/size overlay";
  openingCurve.setAttribute("d", middle.length > 1 ? chartPath(middle) : "");
  openingBand.setAttribute("d", hasCompleteUncertainty ? `${chartPath(upper)} ${chartPath(lower).replace(/^M/, "L")} Z` : "");
  evidencePoints.replaceChildren(...curve.points.map((point) => svg("circle", {
    cx: x(point.temperature_k),
    cy: y(point.diameter_a),
    r: 5,
    class: "evidence-point",
  })));
  temperatureCursor.setAttribute("visibility", "visible");
  temperatureCursor.setAttribute("x1", String(cursorX));
  temperatureCursor.setAttribute("x2", String(cursorX));
  temperaturePoint.setAttribute("visibility", currentOpening ? "visible" : "hidden");
  if (currentOpening) {
    temperaturePoint.setAttribute("cx", String(cursorX));
    temperaturePoint.setAttribute("cy", String(y(currentOpening.diameter)));
  }
  if (polyurethaneTgAnchor === null) {
    tgLine.setAttribute("visibility", "hidden");
    temperatureTgLabel.textContent = "Tg not reported";
    temperatureTgLabel.setAttribute("x", String(x((minimumTemperature + maximumTemperature) / 2)));
    tgAnchor.textContent = "Not reported for this curve";
  } else {
    tgLine.setAttribute("visibility", "visible");
    tgLine.setAttribute("x1", String(x(polyurethaneTgAnchor)));
    tgLine.setAttribute("x2", String(x(polyurethaneTgAnchor)));
    temperatureTgLabel.setAttribute("x", String(x(polyurethaneTgAnchor)));
    temperatureTgLabel.textContent = `Tg ${Math.round(polyurethaneTgAnchor)} K`;
    tgAnchor.textContent = metricK(polyurethaneTgAnchor);
  }
  tgLabel.textContent = "Reported Tg for selected series";
  temperatureMinLabel.textContent = `${Math.round(minimumTemperature)} K`;
  temperatureMaxLabel.textContent = `${Math.round(maximumTemperature)} K`;
  openingLabel.textContent = "PALS local-cavity observation now";
  const evidence = palsProxyArtifact.data;
  const reproducibility = palsProxyArtifact.reproducibility;
  const excluded = Number(curve.excluded_observations_from_live_interpolation || 0);
  const seriesCount = Array.isArray(curve.available_series) ? curve.available_series.length : 1;
  diameterYLabel.textContent = "diameter (Å) · adaptive axis";
  thermalSvgDescription.textContent = "Literature PALS spherical-equivalent local-cavity observations and a user-supplied size reference on an adaptive shared diameter axis.";
  mapStatusTitle.textContent = "Literature PALS observations are shown";
  mapStatusCopy.textContent = `${curve.points.length} accepted observations · ${curve.label}. Evidence set: ${evidence.numeric_surrogate_points} numeric PALS observations, ${evidence.independent_polymer_series} polymer series, ${evidence.independent_surrogate_sources} independent papers. ${curve.display_mode === "observations_only" ? "The series is too sparse for interpolation, so only reported endpoints are drawn. " : "Lines between observations are display interpolation, not model predictions. "}${seriesCount > 1 ? `${seriesCount} matched series are kept separate; Polly displays the most temperature-resolved one and uses recorded curation priority only to break ties. ` : ""}${excluded ? `${excluded} higher-temperature observations are retained for audit but excluded under the authors' reliability warning. ` : ""}${reproducibility?.exact_independent_redigitization_ready ? "" : "Legacy digitized points retain locators and tolerances, but their pixel-calibration projects were not archived."}`;
  thermalBoundaryCopy.textContent = "A PALS spherical-equivalent local cavity and an additive effective diameter are not automatically comparable transport quantities. This visual comparison does not establish connectivity, diffusion, partitioning, migrated mass, leaching, or safety.";
  renderSourceLinks(curve);
}

function formatProbePercent(value) {
  const percent = Number(value) * 100;
  return `${Number.isInteger(percent) ? percent.toFixed(0) : percent.toFixed(1)}%`;
}

function renderMdOpeningChart(cl20, cl100) {
  const chart = { left: 76, right: 692, top: 34, bottom: 304, minimum: 0.5, maximum: 1.5 };
  const temperatures = cl20.temperature_points.map((point) => Number(point.temperature_k));
  const minimumTemperature = Math.min(...temperatures);
  const maximumTemperature = Math.max(...temperatures);
  const x = (value) => chart.left + (value - minimumTemperature) / (maximumTemperature - minimumTemperature) * (chart.right - chart.left);
  const y = (value) => chart.bottom - (value - chart.minimum) / (chart.maximum - chart.minimum) * (chart.bottom - chart.top);
  const nodes = [];

  [0.5, 0.75, 1.0, 1.25, 1.5].forEach((tick) => {
    nodes.push(svg("line", { x1: chart.left, y1: y(tick), x2: chart.right, y2: y(tick), class: "md-grid-line" }));
    nodes.push(svg("text", { x: chart.left - 12, y: y(tick) + 4, "text-anchor": "end" }, `${tick.toFixed(2).replace(/0+$/, "").replace(/\.$/, "")} Å`));
  });
  cl20.temperature_points.forEach((point, index) => {
    if (index % 4 !== 0 && index !== cl20.temperature_points.length - 1) return;
    const tickX = x(Number(point.temperature_k));
    nodes.push(svg("line", { x1: tickX, y1: chart.top, x2: tickX, y2: chart.bottom, class: "md-grid-line" }));
    nodes.push(svg("text", { x: tickX, y: chart.bottom + 24, "text-anchor": "middle" }, `${Math.round(point.temperature_k)} K`));
  });
  nodes.push(svg("line", { x1: chart.left, y1: chart.top, x2: chart.left, y2: chart.bottom, class: "md-axis-line" }));
  nodes.push(svg("line", { x1: chart.left, y1: chart.bottom, x2: chart.right, y2: chart.bottom, class: "md-axis-line" }));
  nodes.push(svg("text", { x: (chart.left + chart.right) / 2, y: 354, "text-anchor": "middle" }, "temperature (K)"));
  nodes.push(svg("text", { transform: "translate(18 170) rotate(-90)", "text-anchor": "middle" }, "minimum-axis lower bound (Å)"));

  const systemPoints = (system) => system.temperature_points.map((point) => ({
    x: x(Number(point.temperature_k)),
    y: y(Number(point.median_lower_bound_diameter_a)),
  }));
  const cl20Points = systemPoints(cl20);
  const cl100Points = systemPoints(cl100);
  nodes.push(svg("path", { d: chartPath(cl20Points), class: "md-cl20-path" }));
  nodes.push(svg("path", { d: chartPath(cl100Points), class: "md-cl100-path" }));
  cl20Points.forEach((point) => nodes.push(svg("circle", { cx: point.x, cy: point.y, r: 4, class: "md-cl20-point" })));
  cl100Points.forEach((point) => nodes.push(svg("circle", { cx: point.x, cy: point.y, r: 3.5, class: "md-cl100-point" })));
  mdOpeningPlot.replaceChildren(...nodes);
}

function renderMdOpenings(artifact) {
  const cl20 = artifact.systems.find((system) => Number(system.crosslink_density_percent) === 20);
  const cl100 = artifact.systems.find((system) => Number(system.crosslink_density_percent) === 100);
  if (!cl20 || !cl100) throw new Error("The MD artifact does not contain both CL20 and CL100 ramps.");
  renderMdOpeningChart(cl20, cl100);

  const cl20First = cl20.temperature_points[0];
  const cl20Last = cl20.temperature_points[cl20.temperature_points.length - 1];
  const cl100First = cl100.temperature_points[0];
  const cl100Last = cl100.temperature_points[cl100.temperature_points.length - 1];
  mdChartDescription.textContent = `CL20 and diagnostic CL100 median minimum-axis connected-opening lower bounds from ${cl20First.temperature_k.toFixed(2)} to ${cl20Last.temperature_k.toFixed(2)} kelvin.`;
  mdChartSummary.textContent = `CL20 rises from ${cl20First.median_lower_bound_diameter_a.toFixed(3)} Å at ${Math.round(cl20First.temperature_k)} K to ${cl20Last.median_lower_bound_diameter_a.toFixed(3)} Å at ${Math.round(cl20Last.temperature_k)} K. CL100 runs from ${cl100First.median_lower_bound_diameter_a.toFixed(3)} to ${cl100Last.median_lower_bound_diameter_a.toFixed(3)} Å, but remains diagnostic because its stability check failed.`;

  const probeFractions = Object.entries(cl20.overall_all_axis_percolating_frame_fraction_by_probe_diameter_a)
    .sort(([left], [right]) => Number(left) - Number(right));
  mdProbeBars.replaceChildren(...probeFractions.map(([diameter, fraction]) => {
    const row = document.createElement("div");
    const label = document.createElement("span");
    const track = document.createElement("div");
    const fill = document.createElement("i");
    const value = document.createElement("strong");
    row.className = "md-probe-row";
    label.textContent = `${Number(diameter).toFixed(2)} Å`;
    track.className = "md-probe-track";
    fill.className = "md-probe-fill";
    fill.style.width = `${Math.max(0, Math.min(100, Number(fraction) * 100))}%`;
    track.append(fill);
    value.textContent = formatProbePercent(fraction);
    row.append(label, track, value);
    return row;
  }));

  mdResultHeading.textContent = "The stable-eligible CL20 bound grew across the temperature ramp.";
  mdResultCopy.textContent = `The median conservative lower bound increased from ${cl20First.median_lower_bound_diameter_a.toFixed(3)} to ${cl20Last.median_lower_bound_diameter_a.toFixed(3)} Å between ${cl20First.temperature_k.toFixed(2)} and ${cl20Last.temperature_k.toFixed(2)} K. The line is a descriptive ramp in one simulated chemistry—not a trained cross-chemistry prediction. CL100 follows a similar descriptive trend, but no confirmatory crosslink-density inference is allowed.`;
  mdFailureCopy.textContent = artifact.physical_stability.finding;

  const grid = artifact.uncertainty.grid_resolution;
  const gridObservations = grid.observations
    .map((observation) => `${observation.requested_grid_spacing_nm.toFixed(3).replace(/0+$/, "").replace(/\.$/, "")} nm → ${observation.minimum_axis_lower_diameter_a.toFixed(3)} Å`)
    .join("; ");
  mdMethodCopy.textContent = `Atoms are represented by half their Lennard-Jones sigma on a periodic six-neighbour clearance grid. A path must cross x, y, and z; the reported scalar is the smallest axis-specific lower bound.`;
  mdGridSensitivity.textContent = `${gridObservations}. The ${grid.observed_lower_bound_range_a.toFixed(3)} Å spread is material, so the 0.05 nm production results are lower bounds—not converged pore diameters or confidence intervals.`;
  mdReplication.textContent = `${artifact.uncertainty.temporal} ${artifact.uncertainty.independent_cells}`;
  const literature = artifact.migration_literature_comparison;
  mdExternalComparison.textContent = `${literature.curated_observations} migration observations are curated, but matched quantitative validation is unavailable. ${literature.finding}`;
}

async function loadMdOpenings() {
  const response = await fetch(MD_OPENINGS_URL);
  if (!response.ok) throw new Error("Bundled MD connected-opening data are unavailable. Rebuild the static site.");
  renderMdOpenings(await response.json());
}

async function loadModelCard() {
  const response = await fetch(MODEL_CARD_URL);
  if (!response.ok) throw new Error("Bundled model data are unavailable. Rebuild the static site.");
  const card = await response.json();
  const polyurethane = card.evaluation.polyurethane_descriptor_tail_holdout;
  const general = card.evaluation.general_polymer_audit;
  const generalChange = Number(general.mae_change_k);

  document.querySelector("#pu-mae-base").textContent = metricK(polyurethane.base.mae_k);
  document.querySelector("#pu-mae-tuned").textContent = metricK(polyurethane.pu_weighted_refit.mae_k);
  document.querySelector("#general-mae-delta").textContent = `${generalChange >= 0 ? "+" : ""}${generalChange.toFixed(1)} K`;
  document.querySelector("#pu-test-count").textContent = `${polyurethane.base.records} unusual polyurethane records`;
  document.querySelector("#dataset-count").textContent = `${card.dataset.polyurethane_records} polyurethane records`;
  document.querySelector("#pu-result").textContent = formatPairedMaeChange(
    classifyPairedMaeChange(polyurethane),
  );

  const tgSummary = card.dataset.polyurethane_tg_k;
  defaultTgAnchor = Number(tgSummary.median);
  polyurethaneTgAnchor = defaultTgAnchor;
  defaultTemperatureRange = {
    minimum: Math.floor(tgSummary.minimum - 20),
    maximum: Math.ceil(tgSummary.maximum + 20),
  };
  temperatureSlider.min = String(defaultTemperatureRange.minimum);
  temperatureSlider.max = String(defaultTemperatureRange.maximum);
  temperatureSlider.value = String(Math.round(defaultTgAnchor));
  temperatureSlider.disabled = false;
}

async function loadMigrationProxy() {
  const response = await fetch(PALS_EVIDENCE_URL);
  if (!response.ok) throw new Error("Bundled PALS evidence is unavailable. Rebuild the static site.");
  palsProxyArtifact = await response.json();
}

function renderValidationStatus(status) {
  const labels = {
    pass: ["Pass", "yes"],
    partial: ["Partial", "partial"],
    failed: ["Failed", "no"],
    not_tested: ["Not tested", "no"],
  };
  validationStatusBody.replaceChildren(...status.checks.map((check) => {
    const row = document.createElement("tr");
    const question = document.createElement("td");
    const stateCell = document.createElement("td");
    const finding = document.createElement("td");
    const plainLanguage = document.createElement("p");
    const technicalFinding = document.createElement("p");
    const [label, className] = labels[check.status];
    const badge = document.createElement("span");
    question.textContent = check.question;
    badge.className = `evidence-status ${className}`;
    badge.textContent = label;
    stateCell.append(badge);
    plainLanguage.className = "evidence-plain-language";
    plainLanguage.textContent = check.plain_language;
    technicalFinding.className = "evidence-technical";
    technicalFinding.textContent = `Technical record: ${check.finding}`;
    finding.append(plainLanguage, technicalFinding);
    row.append(question, stateCell, finding);
    return row;
  }));
}

async function loadValidationStatus() {
  const response = await fetch(VALIDATION_STATUS_URL);
  if (!response.ok) throw new Error("Bundled scientific validation status is unavailable.");
  renderValidationStatus(await response.json());
}

modeButtons.forEach((button) => {
  button.addEventListener("click", () => {
    state.mode = button.dataset.mode;
    state.heated = false;
    modeButtons.forEach((candidate) => {
      const selected = candidate === button;
      candidate.classList.toggle("active", selected);
      candidate.setAttribute("aria-pressed", String(selected));
    });
    render();
    configureThermalRange();
    updateThermalProxy();
  });
});

heatButton.addEventListener("click", () => {
  state.heated = !state.heated;
  render();
});

segmentSelect.addEventListener("change", () => {
  state.segment = segmentSelect.value;
  render();
  configureThermalRange();
  updateThermalProxy();
});

temperatureSlider.addEventListener("input", updateThermalProxy);
additiveSizeInput.addEventListener("input", updateThermalProxy);

render();
async function initializeModels() {
  try {
    await loadModelCard();
  } catch (error) {
    document.querySelector("#pu-mae-base").textContent = "Unavailable";
    document.querySelector("#pu-mae-tuned").textContent = "Unavailable";
    document.querySelector("#general-mae-delta").textContent = "Unavailable";
    document.querySelector("#pu-result").textContent = error.message;
  }
  try {
    await loadMigrationProxy();
  } catch (error) {
    palsProxyArtifact = null;
    mapStatusCopy.textContent = error.message;
  }
  try {
    await loadValidationStatus();
  } catch (error) {
    validationStatusBody.replaceChildren();
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 3;
    cell.textContent = error.message;
    row.append(cell);
    validationStatusBody.append(row);
  }
  try {
    await loadMdOpenings();
  } catch (error) {
    mdChartSummary.textContent = error.message;
    mdProbeBars.textContent = error.message;
    mdResultHeading.textContent = "MD result unavailable";
    mdResultCopy.textContent = error.message;
    mdFailureCopy.textContent = error.message;
  }
  configureThermalRange();
  updateThermalProxy();
}

initializeModels();
