export function graphTheme() {
  const root = getComputedStyle(document.documentElement);
  const text = root.getPropertyValue("--wc-color-text").trim() || "#e5e7eb";
  const muted =
    root.getPropertyValue("--wc-color-text-muted").trim() || "#94a3b8";
  const axis = root.getPropertyValue("--wc-color-border").trim() || "#334155";
  const grid =
    root.getPropertyValue("--wc-color-border-muted").trim() ||
    "rgba(148, 163, 184, 0.35)";
  const highlight =
    root.getPropertyValue("--wc-color-accent").trim() || "#ffcc00";
  return { text, muted, axis, grid, highlight };
}

export function renderGroupedBars(
  ctx,
  data,
  pad,
  theme,
  externalLegend = false,
) {
  const categories = data.categories;
  const series = data.series;
  if (!Array.isArray(categories) || !categories.length || !Array.isArray(series) || !series.length) return;

  const dpr = window.devicePixelRatio || 1;
  const width = ctx.canvas.width / dpr;
  const height = ctx.canvas.height / dpr;
  const plotWidth = width - pad.left - pad.right - (externalLegend ? 0 : 80);
  const plotHeight = height - pad.top - pad.bottom;

  ctx.clearRect(0, 0, width, height);

  let yMax = 0;
  for (const s of series) {
    for (const v of s.values) {
      if (v != null && isFinite(v)) {
        if (v > yMax) yMax = v;
      }
    }
  }
  yMax = yMax || 1;
  const yPad = yMax * 0.1;
  const yScale = (v) => pad.top + plotHeight - (v / (yMax + yPad)) * plotHeight;

  ctx.strokeStyle = theme.axis;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pad.left, pad.top);
  ctx.lineTo(pad.left, height - pad.bottom);
  ctx.lineTo(pad.left + plotWidth, height - pad.bottom);
  ctx.stroke();

  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  ctx.fillStyle = theme.muted;
  ctx.font = "13px sans-serif";
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((fraction) => fraction * yMax);
  for (const tick of yTicks) {
    const y = yScale(tick);
    ctx.beginPath();
    ctx.moveTo(pad.left - 4, y);
    ctx.lineTo(pad.left, y);
    ctx.stroke();
    ctx.fillText(
      externalLegend ? String(Number(tick.toPrecision(3))) : tick.toFixed(1),
      pad.left - 6,
      y,
    );
    ctx.strokeStyle = theme.grid;
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(pad.left + plotWidth, y);
    ctx.stroke();
    ctx.strokeStyle = theme.axis;
  }

  const groupWidth = plotWidth / Math.max(categories.length, 1);
  const barWidth = Math.max(
    6,
    Math.min(24, groupWidth / Math.max(series.length, 1) - 4),
  );

  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  ctx.fillStyle = theme.text;
  ctx.font = "13px sans-serif";

  categories.forEach((cat, idx) => {
    const groupOffset = externalLegend
      ? (groupWidth - (barWidth + 4) * series.length) / 2
      : groupWidth * 0.1;
    const groupStart = pad.left + groupWidth * idx + groupOffset;
    series.forEach((s, sIdx) => {
      const val = s.values[idx];
      if (val == null || !isFinite(val)) return;
      const color = s.color || [99, 179, 237];
      const x = groupStart + sIdx * (barWidth + 4);
      const y = yScale(val);
      const h = height - pad.bottom - y;
      ctx.fillStyle = `rgba(${color[0]}, ${color[1]}, ${color[2]}, 0.8)`;
      ctx.fillRect(x, y, barWidth, h);
    });
    ctx.fillStyle = theme.text;
    ctx.fillText(
      String(cat),
      groupStart + ((barWidth + 4) * series.length) / 2,
      height - pad.bottom + 6,
    );
  });

  if (!externalLegend) {
    const legendX = pad.left + plotWidth + 10;
    let legendY = pad.top;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.font = "13px sans-serif";
    series.forEach((s) => {
      const color = s.color || [99, 179, 237];
      ctx.fillStyle = `rgba(${color[0]}, ${color[1]}, ${color[2]}, 0.9)`;
      ctx.fillRect(legendX, legendY, 14, 14);
      ctx.fillStyle = theme.text;
      ctx.fillText(s.label || "Series", legendX + 18, legendY + 7);
      legendY += 18;
    });
  }

  if (data.yLabel) {
    ctx.save();
    ctx.translate(12, pad.top + plotHeight / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillStyle = theme.muted;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText(data.yLabel, 0, 0);
    ctx.restore();
  }
}
