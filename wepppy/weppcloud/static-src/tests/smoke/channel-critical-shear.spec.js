import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

const path = "/weppcloud/utilities/channel-critical-shear/";

test("Channel shear examples and CSV agree with the workbook grid offline", async ({ page, context }) => {
  await page.goto("/weppcloud/interfaces/");
  await page.locator("summary").getByText("Utilities", { exact: true }).click();
  await page.getByRole("link", { name: "Variable Channel Critical Shear Calculator" }).click();
  await expect(page).toHaveURL(new RegExp(path + "$"));
  const rows = page.locator("#shear-values tr");
  await expect(rows).toHaveCount(21);
  await expect(rows.nth(11).locator("td").nth(3)).toHaveText("63.8");
  const canvas = page.getByRole("slider");
  await expect(canvas).toHaveAttribute("aria-valuetext", /Slope 0.01 .*52.5 N.*45.0 N.*28.0 N/);
  await canvas.press("Home");
  await expect(canvas).toHaveAttribute("aria-valuetext", /^Slope 0.0002 /);
  await canvas.press("ArrowRight");
  await expect(canvas).toHaveAttribute("aria-valuetext", /^Slope 0.0004 /);
  await canvas.press("End");
  await expect(canvas).toHaveAttribute("aria-valuetext", /^Slope 1 m/);

  await context.setOffline(true);
  const requests = [];
  page.on("request", request => requests.push(request.url()));
  const download = page.getByRole("button", { name: "Download CSV" });
  const k = page.getByLabel("Curve 1 k (m/m)");
  const n = page.getByLabel("Curve 1 n (exponent)");
  const max = page.getByLabel("Curve 1 Maximum (N/m²)");
  for (const [input, bad] of [[k, ""], [k, "0"], [n, "-1"], [max, "29"]]) {
    await input.fill(bad);
    await expect(input).toHaveAttribute("aria-invalid", "true");
    await expect(page.getByRole("alert")).toContainText("Curve 1");
    await expect(rows).toHaveCount(0);
    await expect(canvas).toBeHidden();
    await expect(download).toBeDisabled();
    await page.getByRole("button", { name: "Reset to examples" }).click();
    await expect(rows).toHaveCount(21);
  }
  await k.fill("");
  await n.fill("0");
  await expect(page.locator('[aria-invalid="true"]')).toHaveCount(2);
  await k.fill("0.01");
  await n.fill("1");
  await max.fill("30");
  await expect(rows.last().locator("td").nth(3)).toHaveText("30.0");
  await max.fill("75");
  await n.fill("2");
  await expect(rows.nth(10).locator("td").nth(3)).toHaveText("52.5");
  await expect(rows.nth(11).locator("td").nth(3)).toHaveText("70.5");
  const saved = page.waitForEvent("download");
  await download.click();
  const file = await saved;
  expect(file.suggestedFilename()).toBe("channel-critical-shear.csv");
  const [header, ...data] = (await readFile(await file.path(), "utf8")).trim().split(/\r?\n/);
  expect(header).toContain("Curve 3 (N/m²)");
  const slopes = [0, 0.0002, 0.0004, 0.0006, 0.0008, 0.001, 0.003, 0.005, 0.007, 0.009, 0.01,
    0.03, 0.05, 0.07, 0.09, 0.1, 0.3, 0.5, 0.7, 0.9, 1];
  expect(data).toHaveLength(slopes.length);
  data.forEach((line, i) => {
    const s = slopes[i];
    const values = line.split(",").map(Number);
    const expected = [s, s * 100, Math.atan(s) * 180 / Math.PI,
      30 + 45 * s ** 2 / (0.01 ** 2 + s ** 2), 30 + 45 * s / (0.02 + s), 10 + 90 * s / (0.04 + s)];
    expect(values).toHaveLength(6);
    expected.forEach((v, j) => expect(values[j]).toBeCloseTo(v, 10));
  });
  expect(requests).toEqual([]);
});

test("A phone can reach all columns and use the table without canvas", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 844 });
  await page.addInitScript(() => { HTMLCanvasElement.prototype.getContext = () => null; });
  await page.goto(path);
  await expect(page.locator("#plot-help")).toContainText("cannot draw");
  await expect(page.locator("#shear-values tr")).toHaveCount(21);
  await expect(page.locator("#download")).toBeEnabled();
  await expect(page.locator(".wc-table-wrapper")).toHaveAttribute("tabindex", "0");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});
