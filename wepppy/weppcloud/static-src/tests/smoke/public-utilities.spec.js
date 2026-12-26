import { test, expect } from "@playwright/test";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { mkdir, readFile } from "node:fs/promises";

const artifacts = fileURLToPath(new URL("../../../../../docs/work-packages/20261204_interfaces_utilities/artifacts/", import.meta.url));
const root = "/weppcloud/utilities/";
const qrText = "https://example.org/creek?a=1&b=2\nÉrosion 🌿";
const header = {alg: "none", typ: "JWT"};
const payload = {site: "Río 🌿", exp: 1, note: "<example>", description: "Watershed observations. ".repeat(18)};
const encode = object => Buffer.from(JSON.stringify(object)).toString("base64url");
const token = [encode(header), encode(payload), ""].join(".");
const markdown = "**Field notes**\n\n- First reach\n- Second reach\n\n[Survey map](https://example.org/map)\n\n| Reach | Depth |\n|---|---|\n| Upper | 2 m |\n\n![Stream](relative-image.png)";
const captureDir = process.env.UTILITIES_CAPTURES;

async function capture(page, name, fullPage = false) {
  if (!captureDir) return;
  await mkdir(captureDir, {recursive: true});
  await page.screenshot({path: path.join(captureDir, name + ".png"), animations: "disabled"});
  if (fullPage) {
    await page.screenshot({path: path.join(captureDir, name + "-full.png"), fullPage: true, animations: "disabled"});
  }
}

for (const viewport of [{width: 1440, height: 900}, {width: 390, height: 844}, {width: 320, height: 844}]) {
  test("Public Utilities menus and populated tools at " + viewport.width, async ({page, context}) => {
    await page.setViewportSize(viewport);
    const phone = viewport.width !== 1440;
    await page.goto("/weppcloud/interfaces/");
    const theme = phone ? "dark-modern" : "default";
    await page.getByLabel("Interface theme").selectOption(theme);
    const menus = page.locator('details[name="interfaces-navigation"]');
    const names = await menus.locator("summary").allTextContents();
    const role = names.includes("Admin") ? "dual" : "anon";
    expect(names).toEqual(role === "dual" ? ["Utilities","More","Admin"] : ["Utilities","More"]);
    const id = [role, viewport.width, theme].join("-");
    for (const from of names) {
      for (const to of names.filter(name => name !== from)) {
        for (const name of [from, to]) {
          const trigger = menus.locator("summary").getByText(name, {exact:true});
          await trigger.focus();
          await trigger.press("Enter");
        }
        await expect(menus.locator("summary").getByText(to, {exact:true}).locator("..")).toHaveAttribute("open", "");
        expect(await menus.evaluateAll(nodes => nodes.filter(node => node.open).length)).toBe(1);
        await capture(page, id + "-menu-" + to);
        const box = await page.locator('details[name="interfaces-navigation"][open] .wc-nav__menu-content').boundingBox();
        const insets = await page.locator('details[name="interfaces-navigation"][open] .wc-nav__menu-content').evaluate(panel => {
          const bounds = panel.getBoundingClientRect();
          return Array.from(panel.querySelectorAll(":scope > a"), link => {
            const row = link.getBoundingClientRect();
            return Math.abs((row.left - bounds.left) - (bounds.right - row.right));
          });
        });
        expect(Math.max(...insets)).toBeLessThan(1);
        expect(box.x).toBeGreaterThanOrEqual(0);
        expect(box.x + box.width).toBeLessThanOrEqual(viewport.width + 1);
        await page.keyboard.press("Escape");
        await expect(menus.locator("summary").getByText(to, {exact:true})).toBeFocused();
      }
    }
    for (const tool of ["qr-code","jwt-decoder","shapefile-converter","md-to-html"]) {
      await page.goto(root + tool + "/");
      await expect(page.locator(".wc-brand")).toHaveText("WEPPcloud Utilities");
      await expect(page.locator(".utility-notice")).toBeInViewport();
      await expect(page.locator("[data-theme-select]")).toHaveValue(theme);
      if (tool === "qr-code") {
        await context.setOffline(true);
        await page.locator("#input").fill(qrText);
        await page.getByText("Generate", {exact:true}).click();
        const saved = page.waitForEvent("download");
        await page.locator("#download").click();
        const download = await saved;
        if (captureDir) await download.saveAs(path.join(captureDir, "generated-qr.png"));
        await context.setOffline(false);
      } else if (tool === "jwt-decoder") {
        await context.setOffline(true);
        await page.locator("#input").fill(token);
        await page.locator("#decode").click();
        expect(JSON.parse(await page.locator("#payload").textContent())).toEqual(payload);
        expect(JSON.parse(await page.locator("#header").textContent())).toEqual(header);
        await context.setOffline(false);
      } else if (tool === "shapefile-converter") {
        await page.locator("#archive").setInputFiles(path.join(artifacts, "shape/known.zip"));
        await page.locator("#inspect").click();
        await expect(page.locator("#status")).toHaveText("Inspection complete.");
        await expect(page.locator("#summary")).toContainText("geometry_1");
      } else {
        await page.locator("#input").fill(markdown);
        await page.getByRole("button", {name:"Convert",exact:true}).click();
        await expect(page.locator("#preview strong")).toHaveText("Field notes");
        await expect(page.locator("#preview img")).toHaveCount(0);
      }
      await page.evaluate(() => window.scrollTo(0,0));
      await capture(page, id + "-" + tool, phone);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(viewport.width);
    }
  });
}

test("Markdown stays local and renders safe HTML online and offline", async ({page, context}) => {
  const requests = [];
  const logs = [];
  page.on("console", message => logs.push(message.text()));
  await page.goto(root + "md-to-html/");
  const convert = page.getByRole("button", {name:"Convert", exact:true});
  await expect(convert).toBeEnabled();
  const credit = page.getByRole("link", {name:"comrak-wasm"});
  await expect(credit).toHaveAttribute("href", "https://github.com/jeremy-code/comrak-wasm");
  await expect(credit).toHaveAttribute("rel", /noreferrer/);
  await expect(page.locator("#input")).toHaveAttribute("spellcheck", "false");
  await expect(page.locator("#copy-source")).toBeDisabled();
  await expect(page.locator("#preview")).toBeEmpty();
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const sentinel = "private-🌿-notes";
  const text = sentinel + " {{ runid }}\n\n- [x] ~~done~~\n\nwww.example.org\n\n" +
    "![Remote](https://example.invalid/pixel.png) ![Local](relative-image.png)\n\n" +
    "<script>document.title = 'unexpected'</script>";
  context.on("request", request => requests.push(request.url()));
  for (const offline of [false, true]) {
    await context.setOffline(offline);
    await page.locator("#input").fill(text);
    await convert.click();
    await expect(page.locator("#preview")).toContainText(sentinel + " {{ runid }}");
    await expect(page.locator("#preview")).toContainText("Remote Local");
    await expect(page.locator("#preview img, #preview script")).toHaveCount(0);
    await expect(page.locator("#preview del")).toHaveText("done");
    await expect(page.locator("#preview input")).toBeChecked();
    await expect(page.locator("#preview a")).toHaveAttribute("href", "http://www.example.org");
    await expect(page.locator("#source")).toContainText("<!-- raw HTML omitted -->");
    await expect(page.locator("#source")).toContainText('src="https://example.invalid/pixel.png"');
    await page.locator("#copy-formatted").click();
    await expect(page.locator("#status")).toHaveText("Copied to clipboard.");
    await page.getByRole("tab", {name:"HTML source"}).click();
    await page.locator("#copy-source").click();
    const html = await page.locator("#source").textContent();
    await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe(html);
    await page.getByRole("tab", {name:"Preview"}).click();
    await page.locator("#input").fill("Revised notes");
    await expect(page.locator("#preview")).toBeEmpty();
    await expect(page.locator("#source")).toBeEmpty();
    await expect(page.locator("#copy-formatted")).toBeDisabled();
    await expect(page.locator("#copy-source")).toBeDisabled();
  }
  expect(requests).toEqual([]);
  expect(page.url()).toMatch(/\/utilities\/md-to-html\/$/);
  expect(logs.join(" ")).not.toContain(sentinel);
  expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).not.toContain(sentinel);
});

test("Markdown limits count UTF-8 bytes and allow recovery", async ({page}) => {
  await page.goto(root + "md-to-html/");
  const convert = page.getByRole("button", {name:"Convert",exact:true});
  await convert.click();
  await expect(page.locator("#status")).toHaveText("HTML ready.");
  await expect(page.locator("#source")).toBeEmpty();
  await page.locator("#input").fill("🌿".repeat(262145));
  await convert.click();
  await expect(page.locator("#status")).toContainText("Markdown exceeds 1 MiB");
  await page.locator("#input").fill("&".repeat(210000));
  await convert.click();
  await expect(page.locator("#status")).toContainText("Rendered HTML exceeds 1 MiB");
  await expect(page.locator("#copy-formatted")).toBeDisabled();
  await page.locator("#input").fill("**Ready**");
  await convert.click();
  expect(await page.locator("#source").textContent()).toBe("<p><strong>Ready</strong></p>\n");
});

test("Markdown load failure keeps the editor available without upload", async ({page}) => {
  const posts = [];
  page.on("request", request => {
    if (request.method() !== "POST") return;
    if (request.url().endsWith("/api/auth/session-heartbeat") && !request.postData()) return;
    posts.push(request.url());
  });
  await page.route("**/comrak_wasm_bg.wasm", route => route.abort());
  await page.goto(root + "md-to-html/");
  await expect(page.locator("#status")).toContainText("could not load");
  await page.locator("#input").fill("Still editable");
  await expect(page.locator("#status")).toContainText("could not load");
  await expect(page.locator("#input")).toHaveValue("Still editable");
  await expect(page.getByRole("button", {name:"Convert",exact:true})).toBeDisabled();
  await expect(page.locator("#copy-source")).toBeDisabled();
  await expect(page.getByRole("link", {name:"Interfaces",exact:true})).toBeVisible();
  expect(posts).toEqual([]);
});

test("Public Utilities copies the same conversion into rich and plain editors", async ({page, context}) => {
  await context.grantPermissions(["clipboard-read","clipboard-write"]);
  let posts = 0;
  let images = 0;
  page.on("request", request => {
    if (request.url().endsWith("/convert")) posts++;
    if (request.url().includes("relative-image.png")) images++;
  });
  await page.goto(root + "md-to-html/");
  await page.locator("#input").fill(markdown);
  await page.getByRole("button", {name:"Convert",exact:true}).click();
  await expect(page.locator("#preview td").first()).toHaveText("Upper");
  const html = await page.locator("#source").textContent();
  expect(html).toContain("<p><strong>Field notes</strong></p>");
  await page.locator("#copy-formatted").click();
  await expect(page.locator("#status")).toHaveText("Copied to clipboard.");
  const item = await page.evaluate(async () => {
    const [item] = await navigator.clipboard.read();
    return {types:item.types, text: await (await item.getType("text/plain")).text(), html:await (await item.getType("text/html")).text()};
  });
  expect(item.types.sort()).toEqual(["text/html","text/plain"]);
  expect(item.text).toContain("Field notes\n\n");
  expect(item.html).toContain("relative-image.png");
  expect(images).toBe(0);
  const editor = await context.newPage();
  await editor.goto(root + "md-to-html/");
  await editor.setContent('<div contenteditable="true"></div><textarea></textarea>');
  await editor.locator("[contenteditable]").focus();
  await editor.keyboard.press("Control+v");
  await expect(editor.locator("strong,b").first()).toHaveText("Field notes");
  await expect(editor.locator("li")).toHaveCount(2);
  await expect(editor.locator("a")).toHaveAttribute("href","https://example.org/map");
  await editor.locator("textarea").focus();
  await editor.keyboard.press("Control+v");
  await expect(editor.locator("textarea")).toHaveValue(item.text);
  await page.bringToFront();
  await page.getByRole("tab", {name:"HTML source"}).click();
  await page.locator("#copy-source").click();
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe(html);
  await editor.bringToFront();
  await editor.locator("textarea").fill("");
  await editor.keyboard.press("Control+v");
  await expect(editor.locator("textarea")).toHaveValue(html);
  await page.bringToFront();
  await page.evaluate(() => Object.defineProperty(navigator, "clipboard", {value:{writeText:() => Promise.reject(new Error("denied"))}}));
  await page.locator("#copy-source").click();
  await expect(page.locator("#status")).toContainText("copy it manually");
  await expect(page.locator("#source")).toHaveText(html);
  expect(posts).toBe(0);
  expect(images).toBe(0);
});

test("Public Utilities discard superseded work and recover after invalid inputs", async ({page}) => {
  await page.goto(root + "qr-code/");
  await page.locator("#generate").click();
  await expect(page.locator("#status")).toContainText("Enter text");
  await page.locator("#input").fill("long".repeat(3000));
  await page.locator("#generate").click();
  await expect(page.locator("#download")).toBeDisabled();
  await expect(page.locator("#status")).toContainText("capacity");
  await page.goto(root + "jwt-decoder/");
  for (const invalid of ["a.b.c.d.e", encode([]) + "." + encode(payload) + ".", "x.y.z"]) {
    await page.locator("#input").fill(invalid);
    await page.locator("#decode").click();
    await expect(page.locator("#status")).not.toBeEmpty();
    await expect(page.locator("#payload")).toBeEmpty();
  }
  await page.locator("#input").fill(token);
  await page.locator("#decode").click();
  await expect(page.locator("#header")).toContainText("typ");
  await page.locator("#input").fill("");
  await expect(page.locator("#header")).toBeEmpty();

  await page.goto(root + "shapefile-converter/");
  await page.locator("#archive").setInputFiles(path.join(artifacts, "shape/known.zip"));
  let finishInspect;
  const paused = new Promise(resolve => { finishInspect = resolve; });
  await page.route("**/v1/inspect", async route => {
    await paused;
    await route.fulfill({json:{feature_count:99, geometry_types:["stale"]}});
  });
  const inspected = page.waitForRequest("**/v1/inspect");
  await page.locator("#inspect").click();
  await inspected;
  await page.locator("#format").selectOption("geoparquet");
  await page.locator("#archive").setInputFiles(path.join(artifacts, "shape/known.geoparquet"));
  finishInspect();
  await expect(page.locator("#format")).toBeDisabled();
  await expect(page.locator("#crs")).toHaveValue("wgs84");
  await expect(page.locator("#summary")).toBeEmpty();
  await page.unrouteAll({behavior:"wait"});
  const realDownload = page.waitForEvent("download");
  await page.locator("#convert").click();
  const geojson = await (await realDownload).path();
  await expect(page.locator("#status")).toHaveText("Download started.");
  await page.route("**/v1/convert", route => route.fulfill({
    path:geojson, contentType:"application/geo+json",
    headers:{"Content-Disposition": 'attachment; filename="known.geojson"'},
  }));
  const downloading = page.waitForEvent("download");
  await page.locator("#convert").click();
  expect((await downloading).suggestedFilename()).toMatch(/\.geojson$/);
  await expect(page.locator("#status")).toHaveText("Download started. File metadata is unavailable.");
  await page.unrouteAll();
  await page.locator("#archive").setInputFiles(path.join(artifacts, "shape/unknown.geoparquet"));
  await page.locator("#convert").click();
  await expect(page.locator("#status")).toContainText("source CRS");
});

test("Public Utilities downloads can be reopened through all three conversion paths", async ({page}, testInfo) => {
  await page.goto(root + "shapefile-converter/");
  async function saveResult(expectedExtension) {
    const pending = page.waitForEvent("download");
    await page.getByRole("button", {name:"Convert and Download"}).click();
    const download = await pending;
    expect(download.suggestedFilename()).toMatch(expectedExtension);
    const saved = testInfo.outputPath(download.suggestedFilename());
    await download.saveAs(saved);
    await expect(page.locator("#status")).toHaveText("Download started.");
    return saved;
  }
  await page.locator("#archive").setInputFiles(path.join(artifacts, "shape/known.zip"));
  await page.locator("#crs").selectOption("wgs84");
  const direct = JSON.parse(await readFile(await saveResult(/\.geojson$/), "utf8"));
  await page.locator("#format").selectOption("geoparquet");
  await page.locator("#crs").selectOption("same_as_shapefile");
  const parquet = await saveResult(/\.geoparquet$/);
  await page.locator("#archive").setInputFiles(parquet);
  await expect(page.locator("#crs")).toHaveValue("wgs84");
  const roundtrip = JSON.parse(await readFile(await saveResult(/\.geojson$/), "utf8"));
  expect(roundtrip).toEqual(direct);
  expect(roundtrip.features[0].geometry.coordinates).toHaveLength(3);
  expect(roundtrip.features[0].properties.geometry).toContain("survey");
  expect(roundtrip.features[1].geometry).toBeNull();
});

test("Public Utilities tab selection and UTC claims", async ({page, context}) => {
  await page.goto(root + "jwt-decoder/");
  await context.setOffline(true);
  const fields = {iat:0, exp:1.25, nbf:-1, auth_time:10, count:100, other:"<b>literal</b>", sub:"subject"};
  await page.locator("#input").fill([encode(header), encode(fields), ""].join("."));
  await page.locator("#decode").click();
  const list = page.getByRole("tablist", {name:"Decoded payload"});
  const json = list.getByRole("tab", {name:"JSON"});
  const claims = list.getByRole("tab", {name:"Claims Breakdown"});
  await json.focus();
  await json.press("End");
  await expect(claims).toBeFocused();
  await expect(claims).toHaveAttribute("aria-selected","true");
  await expect(claims).toHaveCSS("border-bottom-width","3px");
  await expect(page.locator("#payload-json")).toBeHidden();
  await expect(page.locator("#header-json")).toBeVisible();
  await expect(page.locator("#payload-claims time")).toHaveText([
    "1970-01-01 00:00:00 UTC", "1970-01-01 00:00:01.250 UTC",
    "1969-12-31 23:59:59 UTC", "1970-01-01 00:00:10 UTC",
  ]);
  await expect(page.locator("#payload-claims")).toContainText("<b>literal</b>");
  await expect(page.locator("#payload-claims b")).toHaveCount(0);
  await claims.press("ArrowRight");
  await expect(json).toBeFocused();
  expect(JSON.parse(await page.locator("#payload").textContent())).toEqual(fields);
  await page.locator("#input").fill("edited");
  await expect(page.locator("#payload-claims dt")).toHaveCount(0);
  await context.setOffline(false);
  await page.goto(root + "md-to-html/");
  const preview = page.getByRole("tab", {name:"Preview"});
  const source = page.getByRole("tab", {name:"HTML source"});
  await preview.press("ArrowLeft");
  await expect(source).toBeFocused();
  await expect(source).toHaveCSS("border-bottom-width","3px");
  await expect(page.locator("#preview-view")).toBeHidden();
  await source.press("Home");
  await expect(preview).toHaveAttribute("aria-selected","true");
});
