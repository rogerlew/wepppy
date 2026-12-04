const get = (id) => document.getElementById(id);
const archive = get("archive");
const format = get("format");
const crs = get("crs");
const status = get("status");
const summary = get("summary");
const base = new URL(get("shape-form").dataset.serviceMount.replace(/\/?$/, "/"), location.origin);
let revision = 0;
let pending;

function invalidate() {
  revision++;
  pending?.abort();
  status.textContent = "";
  summary.replaceChildren();
}
archive.addEventListener("change", () => {
  invalidate();
  const parquet = /\.(geo)?parquet$/i.test(archive.files[0]?.name || "");
  format.disabled = crs.disabled = parquet;
  if (parquet) {
    format.value = "geojson";
    crs.value = "wgs84";
  }
});
format.addEventListener("change", invalidate);
crs.addEventListener("change", invalidate);
get("shape-form").addEventListener("submit", event => event.preventDefault());

function section(heading, content) {
  const title = document.createElement("h3");
  title.textContent = heading;
  summary.append(title, content);
}

function showSummary(data) {
  const info = document.createElement("p");
  const projection = data.output_crs || data.detected_crs;
  const crsName = projection?.name || projection?.authority || data.projection_status || "Unknown CRS";
  info.textContent = [crsName, (data.geometry_types || []).join(", "), (data.feature_count ?? 0) + " features"].filter(Boolean).join(" · ");
  section("Projection and geometry", info);
  if (data.bbox) {
    const bounds = document.createElement("p");
    bounds.textContent = "Extent: " + data.bbox.join(", ");
    summary.append(bounds);
  }
  if (data.attribute_schema?.length) {
    const wrapper = document.createElement("div");
    wrapper.className = "utility-table";
    const table = document.createElement("table");
    table.className = "pure-table";
    const row = table.createTHead().insertRow();
    for (const label of ["Field", "Type", "Width", "Precision"]) {
      const heading = document.createElement("th");
      heading.textContent = label;
      row.append(heading);
    }
    const body = table.createTBody();
    for (const field of data.attribute_schema) {
      const cells = body.insertRow();
      for (const key of ["name", "type", "width", "precision"]) cells.insertCell().textContent = field[key] ?? "—";
    }
    wrapper.append(table);
    section("Attributes", wrapper);
  }
  if (data.warnings?.length) {
    const list = document.createElement("ul");
    for (const warning of data.warnings) {
      const item = document.createElement("li");
      item.textContent = warning;
      list.append(item);
    }
    section("Warnings", list);
  }
}

function metadataUrl(path) {
  // Accept only the exact mounted resource emitted by the converter.
  const prefix = base.pathname + "v1/convert/metadata/";
  if (!path?.startsWith(prefix) || !/^[0-9a-f]{32}$/.test(path.slice(prefix.length))) {
    throw new Error("Unavailable metadata path");
  }
  return new URL(path, base.origin);
}

function download(blob, disposition) {
  const encoded = /filename\*=UTF-8''([^;]+)/i.exec(disposition);
  const name = encoded ? decodeURIComponent(encoded[1]) : /filename="([^"]+)"/i.exec(disposition)?.[1];
  if (!name) throw new Error("The service returned no filename. Try again.");
  const link = document.createElement("a");
  link.download = name;
  link.href = URL.createObjectURL(blob);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

async function submit(action) {
  invalidate();
  const file = archive.files[0];
  if (!file) {
    status.textContent = "Choose a zipped shapefile or a GeoParquet file.";
    return;
  }
  if (base.origin !== location.origin) {
    status.textContent = "The Shape Converter mount must be on this site.";
    return;
  }
  const submission = revision;
  pending = new AbortController();
  const options = {credentials: "omit", redirect: "error", referrerPolicy: "no-referrer", signal: pending.signal};
  const fields = new FormData();
  fields.append("archive", file);
  if (action === "convert") {
    fields.append("output_format", format.value);
    fields.append("target_crs", crs.value);
    fields.append("response_mode", "download");
  }
  status.textContent = action === "inspect" ? "Inspecting…" : "Converting…";
  let downloaded = false;
  try {
    const response = await fetch(new URL("v1/" + action, base), {...options, method: "POST", body: fields});
    if (!response.ok) {
      const jsonError = response.headers.get("Content-Type")?.includes("application/json");
      const error = jsonError ? await response.json() : {};
      const retryable = response.status === 408 || response.status === 429 || response.status >= 500;
      const recovery = retryable ? "Retry with the same file." :
        (format.disabled ? "Check the GeoParquet profile and source CRS." : "Check the ZIP includes matching .shp, .shx and .dbf files.");
      throw new Error((error.error?.message || "Request failed.") + " " + recovery);
    }
    let result;
    if (action === "inspect") {
      result = await response.json();
    } else {
      const blob = await response.blob();
      if (submission !== revision) return;
      download(blob, response.headers.get("Content-Disposition"));
      downloaded = true;
      const metadata = await fetch(metadataUrl(response.headers.get("X-Shape-Converter-Metadata-Path")), options);
      if (!metadata.ok) throw new Error("Metadata unavailable");
      result = await metadata.json();
    }
    if (submission !== revision) return;
    showSummary(result);
    status.textContent = downloaded ? "Download started." : "Inspection complete.";
  } catch (error) {
    if (submission !== revision) return;
    status.textContent = downloaded ? "Download started. File metadata is unavailable." :
      (error instanceof TypeError ? "Service unavailable. Retry with the same file." : error.message);
  }
}
get("inspect").addEventListener("click", () => submit("inspect"));
get("convert").addEventListener("click", () => submit("convert"));
