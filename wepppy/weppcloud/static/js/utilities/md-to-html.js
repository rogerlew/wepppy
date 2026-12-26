import "../pure-tabs.js";

const get = (id) => document.getElementById(id);
const input = get("input");
const preview = get("preview");
const source = get("source");
const status = get("status");
const convert = get("convert");
const MAX_BYTES = 1_048_576;
const encoder = new TextEncoder();
let revision = 0;

function invalidate() {
  revision++;
  preview.replaceChildren();
  source.textContent = "";
  get("copy-formatted").disabled = true;
  get("copy-source").disabled = true;
  if (!convert.disabled) status.textContent = "";
}
input.addEventListener("input", invalidate);

async function loadConverter() {
  status.textContent = "Loading the converter…";
  try {
    const {default: init, markdownToHtml} = await import("../../vendor/comrak-wasm/comrak_wasm.js");
    await init();
    convert.addEventListener("click", () => render(markdownToHtml));
    convert.disabled = false;
    status.textContent = "Ready to convert offline.";
  } catch {
    status.textContent = "Your browser could not load the converter. Copy your Markdown before reloading the page.";
  }
}

function render(markdownToHtml) {
  invalidate();
  const markdown = input.value;
  if (encoder.encode(markdown).length > MAX_BYTES) {
    status.textContent = "Markdown exceeds 1 MiB. Shorten the input.";
    return;
  }
  let html;
  try {
    // Match wepppy.markdown_render.render_markdown's safe defaults.
    html = markdownToHtml(markdown, {
      extension: {table: true, tasklist: true, strikethrough: true, autolink: true},
      render: {githubPreLang: true, unsafe: false},
    });
  } catch {
    status.textContent = "Your browser could not convert this Markdown. Try a shorter section.";
    return;
  }
  if (encoder.encode(html).length > MAX_BYTES) {
    status.textContent = "Rendered HTML exceeds 1 MiB. Shorten the input.";
    return;
  }

  // Strip images while the fragment is inert so previewing never loads their URLs.
  const template = document.createElement("template");
  template.innerHTML = html;
  for (const image of template.content.querySelectorAll("img")) image.replaceWith(image.alt);
  preview.replaceChildren(template.content);
  source.textContent = html;
  get("copy-formatted").disabled = false;
  get("copy-source").disabled = false;
  status.textContent = "HTML ready.";
}

loadConverter();

for (const type of ["formatted", "source"]) {
  get("copy-" + type).addEventListener("click", async () => {
    const submission = revision;
    try {
      if (type === "source") {
        await navigator.clipboard.writeText(source.textContent);
      } else {
        const html = new Blob([source.textContent], {type: "text/html"});
        const text = new Blob([preview.innerText], {type: "text/plain"});
        await navigator.clipboard.write([new ClipboardItem({"text/html": html, "text/plain": text})]);
      }
      if (submission === revision) status.textContent = "Copied to clipboard.";
    } catch {
      if (submission === revision) status.textContent = "Clipboard unavailable. Select the result and copy it manually.";
    }
  });
}
