import { jwtDecode } from "../../vendor/jwt-decode/index.js";

import "../pure-tabs.js";

const headerNames = new Map(Object.entries({alg: "Algorithm", typ: "Token type", kid: "Key ID", cty: "Content type"}));
const claimNames = new Map(Object.entries({
  iss: "Issuer", sub: "Subject", aud: "Audience", exp: "Expiration time",
  nbf: "Not before", iat: "Issued at", jti: "JWT ID", auth_time: "Authentication time",
}));
const dateClaims = new Set(["exp", "nbf", "iat", "auth_time"]);

function renderClaims(list, fields, names) {
  for (const [key, value] of Object.entries(fields)) {
    const term = document.createElement("dt");
    term.textContent = names.has(key) ? key + " — " + names.get(key) : key;
    const definition = document.createElement("dd");
    const raw = document.createElement("code");
    raw.textContent = JSON.stringify(value, null, 2);
    definition.append(raw);
    if (names === claimNames && dateClaims.has(key) && typeof value === "number") {
      const date = new Date(value * 1000);
      if (Number.isFinite(date.getTime())) {
        const time = document.createElement("time");
        time.dateTime = date.toISOString();
        time.textContent = time.dateTime.replace("T", " ").replace(".000Z", "Z").replace("Z", " UTC");
        definition.append(time);
      }
    }
    list.append(term, definition);
  }
}

const input = document.querySelector("#input");
const status = document.querySelector("#status");
const header = document.querySelector("#header");
const payload = document.querySelector("#payload");
const headerClaims = document.querySelector("#header-claims");
const payloadClaims = document.querySelector("#payload-claims");

function clear() {
  headerClaims.replaceChildren();
  payloadClaims.replaceChildren();
  header.textContent = "";
  payload.textContent = "";
  status.textContent = "";
}
input.addEventListener("input", clear);
document.querySelector("#decode").addEventListener("click", () => {
  clear();
  const token = input.value.trim();
  if (!/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$/.test(token)) {
    status.textContent = "Enter a three-part JWT. Encrypted tokens are unsupported.";
    return;
  }
  try {
    const fields = [jwtDecode(token, { header: true }), jwtDecode(token)];
    if (fields.some(value => !value || typeof value !== "object" || Array.isArray(value))) {
      throw new TypeError("Expected JSON objects");
    }
    [header.textContent, payload.textContent] = fields.map(value => JSON.stringify(value, null, 2));
    renderClaims(headerClaims, fields[0], headerNames);
    renderClaims(payloadClaims, fields[1], claimNames);
    status.textContent = "Token decoded.";
  } catch {
    status.textContent = "The token must contain a JSON object in both header and payload.";
  }
});
