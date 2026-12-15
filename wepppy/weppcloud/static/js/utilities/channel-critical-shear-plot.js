const decades = [0.0001, 0.001, 0.01, 0.1, 1];
const dashPatterns = [[], [10, 5], [2, 5]];

export function createShearPlot(criticalShear) {
  const canvas = document.querySelector("#shear-chart");
  const ctx = canvas.getContext("2d");
  const legend = document.querySelector("#readout");
  if (!ctx) {
    canvas.hidden = true;
    legend.hidden = true;
    document.querySelector("#plot-help").textContent =
      "This browser cannot draw the plot. Compare the curves in Calculated values below.";
    return () => {};
  }

  const keys = [...legend.querySelectorAll(".shear-key")];
  let curves;
  let rows;
  let index = 0;
  let x;

  function draw() {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!rows || !width || !height) return;
    const scale = window.devicePixelRatio || 1;
    if (canvas.width !== Math.round(width * scale) || canvas.height !== Math.round(height * scale)) {
      canvas.width = Math.round(width * scale);
      canvas.height = Math.round(height * scale);
    }
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.clearRect(0, 0, width, height);
    const style = getComputedStyle(canvas);
    const colors = keys.map(key => getComputedStyle(key, "::before").borderTopColor);
    const grid = style.getPropertyValue("--wc-color-border").trim();
    const left = 64;
    const right = width - 12;
    const bottom = height - 48;
    const top = 16;
    const max = Math.max(...curves.map(curve => curve.taumax)) || 1;
    x = slope => left + (Math.log10(slope) + 4) * (right - left) / 4;
    const y = stress => bottom - (stress / max) * (bottom - top);

    ctx.font = "12px " + style.fontFamily;
    ctx.fillStyle = style.color;
    ctx.strokeStyle = grid;
    ctx.lineWidth = 1;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.beginPath();
    for (let i = 0; i <= 5; i++) {
      const value = max * (i / 5);
      const tick = String(Number(value.toPrecision(4)));
      const py = bottom - i * (bottom - top) / 5;
      ctx.fillText(tick, left - 8, py, left - 30);
      ctx.moveTo(left, py);
      ctx.lineTo(right, py);
    }
    ctx.textAlign = "center";
    for (const slope of decades) {
      ctx.fillText(String(slope), x(slope), bottom + 15);
      ctx.moveTo(x(slope), top);
      ctx.lineTo(x(slope), bottom);
    }
    ctx.stroke();
    ctx.fillText("Channel slope (m/m)", (left + right) / 2, height - 9);
    ctx.save();
    ctx.translate(10, (bottom + top) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText("Critical shear (N/m²)", 0, 0);
    ctx.restore();

    const point = rows[index];
    const px = x(point[0]);
    ctx.strokeStyle = style.color;
    ctx.beginPath();
    ctx.moveTo(px, top);
    ctx.lineTo(px, bottom);
    ctx.stroke();

    const slopeLabel = "Slope " + point[0] + " m/m (" + point[1].toFixed(2) + "%)";
    legend.firstElementChild.textContent = slopeLabel;
    curves.forEach((curve, i) => {
      ctx.strokeStyle = colors[i];
      ctx.lineWidth = 2.5;
      ctx.setLineDash(dashPatterns[i]);
      ctx.beginPath();
      // Sample uniformly in log space. Markers use the actual workbook slopes.
      for (let j = 0; j <= 400; j++) {
        const slope = 10 ** (j / 100 - 4);
        ctx.lineTo(x(slope), y(criticalShear(slope, curve)));
      }
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = colors[i];
      for (const row of rows) {
        ctx.beginPath();
        ctx.arc(x(row[0]), y(row[i + 3]), row === point ? 5 : 2, 0, Math.PI * 2);
        ctx.fill();
      }
      keys[i].querySelector("strong").textContent = point[i + 3].toFixed(1) + " N/m²";
    });
    canvas.setAttribute("aria-valuenow", index + 1);
    canvas.setAttribute("aria-valuetext", [slopeLabel, ...keys.map(key => key.textContent)].join(", "));
  }

  function select(next) {
    if (next === index) return;
    index = next;
    draw();
  }
  function pointAt(event) {
    const px = event.clientX - canvas.getBoundingClientRect().left;
    let nearest = 0;
    for (let i = 1; i < rows.length; i++) {
      if (Math.abs(x(rows[i][0]) - px) < Math.abs(x(rows[nearest][0]) - px)) nearest = i;
    }
    select(nearest);
  }
  canvas.addEventListener("pointerdown", pointAt);
  canvas.addEventListener("pointermove", pointAt);
  canvas.addEventListener("keydown", event => {
    const last = rows.length - 1;
    const positions = {
      Home: 0, End: last, ArrowRight: index + 1, ArrowUp: index + 1,
      ArrowLeft: index - 1, ArrowDown: index - 1,
    };
    if (!Object.hasOwn(positions, event.key)) return;
    event.preventDefault();
    select(Math.max(0, Math.min(last, positions[event.key])));
  });
  new ResizeObserver(draw).observe(canvas);
  document.addEventListener("wc-theme:change", draw);
  return (coefficients, samples) => {
    if (!rows) index = samples.findIndex(row => row[0] === 0.01);
    curves = coefficients;
    rows = samples;
    draw();
  };
}
