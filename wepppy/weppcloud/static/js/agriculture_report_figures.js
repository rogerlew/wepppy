import {
  graphTheme,
  renderGroupedBars,
} from "./gl-dashboard/graphs/grouped-bars.js";
import { scenarioColor } from "./gl-dashboard/graphs/graph-loaders.js";

export function createReportFigures(root, report, order, client, metric) {
  const phases = Object.keys(report.phase_coverage);
  const phaseLabels = phases.map((crop) => report.phase_labels?.[crop] ?? crop);
  const plots = {
    annual: [["$/ha", "currency-area", ["Material cost"], ["cost"]]],
    phase: [["kg/ha", "sm-surface-density", phaseLabels, phases]],
    physical: [
      ["mm/yr", "xs-distance-annual", ["Runoff depth"], ["runoff"]],
      [
        "kg/ha/yr",
        "sm-surface-density-annual",
        ["Sediment yield"],
        ["sediment"],
      ],
    ],
  };
  for (const [name, nutrient] of [
    ["nitrogen", "n"],
    ["phosphorus", "p"],
  ]) {
    plots[name] = [
      [
        "kg/ha/yr",
        "sm-surface-density-annual",
        ["Surface runoff", "Carried by sediment", "Below soil profile"],
        ["runoff_", "sediment_", "vertical_"].map(
          (prefix) => prefix + nutrient,
        ),
      ],
    ];
  }
  const colors = report.targets.map((t) =>
    scenarioColor(order.indexOf(t.id), t.id),
  );
  const draw = [];
  for (const figure of root.querySelectorAll("figure[data-chart]")) {
    const key = figure.dataset.chart;
    const legend = figure.querySelector("ul");
    for (const [i, target] of report.targets.entries()) {
      const item = document.createElement("li");
      item.textContent = target.label;
      item.style.setProperty(
        "--series-color",
        "rgb(" + colors[i].slice(0, 3).join(",") + ")",
      );
      legend.append(item);
    }
    for (const [unit, category, categories, keys] of plots[key]) {
      const canvas = document.createElement("canvas");
      canvas.setAttribute("aria-hidden", "true"); // The adjacent table contains every plotted value.
      const empty = document.createElement("p");
      empty.textContent = categories.join(", ") + " — no comparable values.";
      const plot = figure.querySelector(".ag-plot");
      plot.append(canvas, empty);
      draw.push(() => {
        const display = client.getPreferencePayload()[category] || unit;
        const series = report.targets.map((t, i) => ({
          label: t.label,
          color: colors[i],
          values: keys.map((k) => {
            const v = key === "phase" ? t.phase_n_kg_ha[k] : metric(t, k);
            return Number.isFinite(v) ? client.convert(v, unit, display) : null;
          }),
        }));
        const hasData = series.some((s) => s.values.some(Number.isFinite));
        empty.hidden = hasData;
        canvas.hidden = !hasData;
        if (!hasData) return;
        const width = Math.max(
          plot.clientWidth,
          75 + categories.length * Math.max(135, series.length * 14),
        );
        const height = 200;
        const dpr = window.devicePixelRatio || 1;
        canvas.width = width * dpr;
        canvas.height = height * dpr;
        canvas.style.width = width + "px";
        canvas.style.height = height + "px";
        const ctx = canvas.getContext("2d");
        ctx.scale(dpr, dpr);
        renderGroupedBars(
          ctx,
          { categories, series, yLabel: display },
          { left: 68, right: 8, top: 12, bottom: 32 },
          graphTheme(),
          true,
        );
      });
    }
  }
  function render() {
    for (const plot of draw) plot();
  }
  let lastWidth;
  new ResizeObserver(([entry]) => {
    if (entry.contentRect.width !== lastWidth) {
      lastWidth = entry.contentRect.width;
      render();
    }
  }).observe(root);
  new MutationObserver(render).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
  window.addEventListener("beforeprint", render);
  return render;
}
