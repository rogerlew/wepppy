import { createShearPlot } from "./channel-critical-shear-plot.js";

// Preserve the original Fitting_curve worksheet's sampling and row order.
const slopes = [
  0, 0.0002, 0.0004, 0.0006, 0.0008, 0.001, 0.003, 0.005, 0.007, 0.009,
  0.01, 0.03, 0.05, 0.07, 0.09, 0.1, 0.3, 0.5, 0.7, 0.9, 1,
];

function criticalShear(slope, { taumin, taumax, kch, nch }) {
  // Keep the base at most one, even for steep curves where k^n would overflow.
  const power = (Math.min(slope, kch) / Math.max(slope, kch)) ** nch;
  const part = power / (1 + power);
  const fraction = slope < kch ? part : 1 - part;
  return taumin + (taumax - taumin) * fraction;
}

const controls = document.querySelector("#coefficients");
const error = document.querySelector("#fit-error");
const body = document.querySelector("#shear-values");
const download = document.querySelector("#download");
const plot = createShearPlot(criticalShear);
let rows = [];

function readCurve(group) {
  const curve = {};
  for (const field of group.querySelectorAll("input")) {
    const value = field.valueAsNumber;
    let message = "";
    if (!Number.isFinite(value)) {
      message = "Enter a number.";
    } else if (field.name === "kch" || field.name === "nch") {
      if (value <= 0) message = "Enter a value greater than zero.";
    } else if (value < 0) {
      message = "Enter a nonnegative stress.";
    } else if (field.name === "taumax" && value < curve.taumin) {
      message = "Enter a maximum at least as large as the minimum.";
    }
    if (message) {
      field.setAttribute("aria-invalid", "true");
      if (!error.textContent) error.textContent = field.getAttribute("aria-label") + ". " + message;
    } else {
      field.removeAttribute("aria-invalid");
    }
    curve[field.name] = value;
  }
  return curve;
}

function update() {
  error.textContent = "";
  const curves = Array.from(controls.querySelectorAll(".shear-curve"), readCurve);
  const invalid = Boolean(error.textContent);
  document.querySelector("#plot").hidden = invalid;
  download.disabled = invalid;
  body.replaceChildren();
  rows = [];
  if (invalid) return;

  rows = slopes.map(slope => [
    slope, slope * 100, Math.atan(slope) * 180 / Math.PI,
    ...curves.map(curve => criticalShear(slope, curve)),
  ]);
  for (const row of rows) {
    const tr = body.insertRow();
    row.forEach((value, i) => {
      const cell = tr.insertCell();
      cell.className = "wc-text-right";
      cell.textContent = i === 0 ? String(value) : value.toFixed(i < 3 ? 2 : 1);
    });
  }
  plot(curves, rows.slice(1));
}

controls.addEventListener("input", update);
const reset = document.querySelector("#reset");
reset.disabled = false;
reset.addEventListener("click", () => {
  for (const input of controls.querySelectorAll("input")) input.value = input.defaultValue;
  update();
});

download.addEventListener("click", () => {
  const headings = Array.from(body.closest("table").querySelectorAll("th"), th => th.textContent);
  const csv = [headings, ...rows].map(row => row.join(",")).join("\r\n") + "\r\n";
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  link.download = "channel-critical-shear.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});

update();
