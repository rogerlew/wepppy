const get = (id) => document.getElementById(id);
const input = get("input");
const preview = get("preview");
const source = get("source");
const status = get("status");
let revision = 0;

function invalidate() {
  revision++;
  preview.replaceChildren();
  source.textContent = "";
  get("copy-formatted").disabled = true;
  get("copy-source").disabled = true;
  status.textContent = "";
}
input.addEventListener("input", invalidate);
for (const view of ["preview", "source"]) {
  get("show-" + view).addEventListener("click", () => {
    for (const name of ["preview", "source"]) {
      get(name + "-view").hidden = name !== view;
      get("show-" + name).setAttribute("aria-pressed", String(name === view));
    }
  });
}

get("convert-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  invalidate();
  const submission = revision;
  status.textContent = "Converting…";
  try {
    const response = await fetch(event.currentTarget.action, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({markdown: input.value}),
      redirect: "error",
    });
    const result = await response.json();
    if (submission !== revision) return;
    if (!response.ok) throw new Error(result.error?.message || "Conversion failed.");
    // A template is inert. Remove image elements before attaching the preview.
    const template = document.createElement("template");
    template.innerHTML = result.html;
    for (const image of template.content.querySelectorAll("img")) image.replaceWith(image.alt);
    preview.replaceChildren(template.content);
    source.textContent = result.html;
    get("copy-formatted").disabled = false;
    get("copy-source").disabled = false;
    status.textContent = "HTML ready.";
  } catch (error) {
    if (submission === revision) status.textContent = error.message || "Conversion failed. Try again.";
  }
});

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
