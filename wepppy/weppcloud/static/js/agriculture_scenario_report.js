import {createReportFigures} from './agriculture_report_figures.js';

/* Report values are canonical SI. Display units and the chosen reference are local to this view. */
(function () {
    "use strict";

    const priceKey = "nitrogen_fertilizer_price_usd_per_kg_n";
    const dollars = new Intl.NumberFormat(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2});
    const quantity = new Intl.NumberFormat(undefined, {maximumSignificantDigits: 4});
    const unavailable = "Unavailable";

    function yearRanges(years) {
        const ranges = [];
        for (const year of years) {
            const last = ranges[ranges.length - 1];
            if (last && year === last[1] + 1) {
                last[1] = year;
            } else {
                ranges.push([year, year]);
            }
        }
        return ranges.map(([a, b]) => a === b ? String(a) : a + "–" + b).join(", ");
    }

    function wheatComparisons(targets, reference) {
        const pairs = [];
        for (const target of targets) {
            if (target === reference) continue;
            for (const [crop, baseRate] of Object.entries(reference.phase_n_kg_ha)) {
                const rate = target.phase_n_kg_ha[crop];
                const referenceIdentity = reference.phase_management_ids[crop];
                if (!referenceIdentity || referenceIdentity !== target.phase_management_ids[crop] ||
                    !/\bwheat\b/i.test(crop) || !Number.isFinite(baseRate) ||
                    !Number.isFinite(rate) || baseRate === rate) continue;
                pairs.push({
                    crop,
                    higher: rate > baseRate ? target.label : reference.label,
                    lower: rate > baseRate ? reference.label : target.label,
                    extraN: Math.abs(rate - baseRate)
                });
            }
        }
        return pairs;
    }

    async function init(root) {
        const byId = id => document.getElementById(id);
        const seed = JSON.parse(byId("ag-report-data").textContent);
        const report = seed.report;
        const targetForm = byId("ag-target-form");
        if (targetForm) {
            const boxes = [...targetForm.querySelectorAll('[name="omni_scenario"]')];
            const update = () => {
                const changed = boxes.some(box => box.checked !== box.defaultChecked);
                targetForm.querySelector("button").disabled = !changed || !boxes.some(box => box.checked);
            };
            targetForm.addEventListener("change", update);
            update();
        }
        if (report.reference === null) return;
        const client = await window.UnitizerClient.ready();
        client.syncPreferencesFromDom(document);
        const targets = new Map(report.targets.map(target => [target.id, target]));
        let reference = targets.get(report.reference);
        const paired = Object.keys(report.coverage).some(key =>
            report.targets.filter(target => Number.isFinite(target.values[key])).length >= 2);
        byId("ag-unmatched").hidden = report.targets.length < 2 || paired;
        let savedPrice = seed.price;
        let price = savedPrice;
        let busy = false;
        let uncertain = false;
        const priceField = byId("ag-price");
        const save = byId("ag-save");
        const status = byId("ag-price-status");
        const wheat = byId("ag-wheat-price");
        const preferred = (category, unit) => client.getPreferencePayload()[category] || unit;
        const priceUnit = () => preferred("currency-mass", "$/kg");

        function formattedPrice() {
            if (price === null) return "";
            const value = client.convert(price, "$/kg", priceUnit());
            return price === seed.default_price ? value.toFixed(2) : String(Number(value.toPrecision(8)));
        }

        function coverageText(cov, phase) {
            if (!cov || !cov.hillslopes || !cov.years.length) return "No matched area and complete years.";
            const unit = preferred("area", "ha");
            const area = quantity.format(client.convert(cov.area_ha, "ha", unit));
            const count = cov.hillslopes;
            let text = yearRanges(cov.years) + " · " + area + " " + unit + " · " + count +
                (count === 1 ? " matched hillslope" : " matched hillslopes");
            if (phase && Number.isFinite(cov.occurrence_area_ha)) {
                text += " · " + quantity.format(client.convert(cov.occurrence_area_ha, "ha", unit)) +
                    " " + unit + " across crop occurrences";
            }
            if (cov.excluded_hillslopes) text += " · " + cov.excluded_hillslopes +
                (cov.excluded_hillslopes === 1 ? " hillslope excluded" : " hillslopes excluded");
            return text;
        }

        function displayBasis() {
            const top = [report.coverage.applied_n, ...Object.values(report.coverage)].find(c => c && c.hillslopes);
            const common = coverageText(top);
            byId("ag-common").textContent = "Comparison coverage: " + common;
            for (const el of root.querySelectorAll("[data-coverage]")) {
                const text = coverageText(report.coverage[el.dataset.coverage]);
                el.textContent = text === common ? "" : " " + text;
                el.hidden = text === common;
            }
            for (const el of root.querySelectorAll("[data-phase-coverage]")) {
                el.textContent = " " + coverageText(report.phase_coverage[el.dataset.phaseCoverage], true);
            }
        }

        function renderBreakEven() {
            const pairs = wheatComparisons(report.targets, reference);
            const section = byId("ag-break-even");
            section.hidden = price === null || pairs.length === 0;
            const list = byId("ag-break-even-results");
            list.replaceChildren();
            const wheatPrice = wheat.valueAsNumber;
            const valid = Number.isFinite(wheatPrice) && wheatPrice > 0;
            wheat.setCustomValidity(wheat.value && !valid ? "Enter a wheat price greater than zero." : "");
            byId("ag-wheat-price-text").textContent = valid ? "Wheat price: $" + wheatPrice + "/bu." : "";
            if (section.hidden || !valid) return;
            for (const pair of pairs) {
                const extraCost = client.convert(pair.extraN * price, "$/ha", "$/acre");
                const row = document.createElement("li");
                row.textContent = pair.higher + " needs " + dollars.format(extraCost / wheatPrice) +
                    " bu/treated acre more " + pair.crop + " than " + pair.lower + " to cover its additional fertilizer.";
                list.append(row);
            }
        }

        function metric(target, key) {
            if (key === "cost") {
                return price !== null && Number.isFinite(target.values.applied_n) ? price * target.values.applied_n : null;
            }
            return target.values[key];
        }

        const renderFigures = createReportFigures(root, report, seed.scenario_order, client, metric);

        function renderCells() {
            const prefs = client.getPreferencePayload();
            for (const el of root.querySelectorAll("[data-unit]")) {
                const {unit, category, target: id, phase, metric: key} = el.dataset;
                const display = prefs[category] || unit;
                if (!el.hasAttribute("data-target")) {
                    el.textContent = display;
                    continue;
                }
                const target = targets.get(id);
                let value;
                if (phase !== undefined) {
                    value = target.phase_n_kg_ha[phase];
                    if (unit === "$/ha") value = Number.isFinite(value) && price !== null ? value * price : null;
                } else {
                    value = metric(target, key);
                    if (el.hasAttribute("data-reduction")) {
                        if (target === reference) {
                            el.textContent = "—";
                            continue;
                        }
                        const baseline = metric(reference, key);
                        value = Number.isFinite(baseline) && Number.isFinite(value) ? baseline - value : null;
                    }
                }
                const formatter = unit === "$/ha" ? dollars : quantity;
                el.textContent = Number.isFinite(value) ? formatter.format(client.convert(value, unit, display)) : unavailable;
            }
        }

        function render() {
            byId("ag-reference-text").textContent = "Reference scenario: " + reference.label;
            for (const cell of root.querySelectorAll("[data-comparison]")) {
                const target = targets.get(cell.dataset.comparison);
                let description = "";
                if (target !== reference) {
                    if (!target.management_id || !reference.management_id) description = "Management comparison unavailable.";
                    else if (target.management_id !== reference.management_id) description = "Other management differs.";
                    else if (Number.isFinite(target.values.applied_n) && Number.isFinite(reference.values.applied_n) &&
                        target.values.applied_n !== reference.values.applied_n) description = "Nitrogen rate differs under the same management.";
                }
                cell.textContent = description ? " " + description : "";
            }
            renderCells();
            renderFigures();
            displayBasis();
            renderBreakEven();
            const text = byId("ag-price-text");
            if (text) {
                const amount = price === null ? unavailable : formattedPrice() + " " + priceUnit() + " N";
                text.textContent = "Nitrogen fertilizer price: " + amount +
                    (price !== savedPrice ? " (unsaved preview)." : ".");
            }
            if (save) save.disabled = busy || uncertain || price === null || price === savedPrice;
        }

        function syncPriceField() {
            if (!priceField) return;
            priceField.closest(".wc-field").querySelector(".wc-field__unit").textContent = priceUnit() + " N";
            priceField.value = formattedPrice();
        }

        async function readPrice(response) {
            if (!response.ok) throw new Error("Price request failed.");
            const body = await response.json();
            const amount = body[priceKey];
            if (!Number.isFinite(amount) || amount < 0) throw new Error("Project price unavailable.");
            return amount;
        }

        async function savePrice(event) {
            event.preventDefault();
            if (save.disabled || !priceField.reportValidity()) return;
            busy = true;
            priceField.disabled = true;
            render();
            status.textContent = "Saving project price…";
            try {
                savedPrice = await readPrice(await fetch(root.dataset.priceSave, {
                    method: "POST", credentials: "same-origin",
                    headers: {"Content-Type": "application/json", "Accept": "application/json"},
                    body: JSON.stringify({[priceKey]: price})
                }));
                price = savedPrice;
                status.textContent = "Project price saved.";
            } catch (_saveError) {
                try {
                    savedPrice = await readPrice(await fetch(root.dataset.priceRead, {
                        cache: "no-store", credentials: "same-origin", headers: {"Accept": "application/json"}
                    }));
                    status.textContent = savedPrice === price ? "Project price confirmed." :
                        "Price was not saved. Showing your unsaved preview. Try Save price again.";
                } catch (_readError) {
                    uncertain = true;
                    status.textContent = "Could not confirm the saved price. Reload this report before trying again.";
                }
            } finally {
                busy = false;
                priceField.disabled = uncertain;
                syncPriceField();
                render();
            }
        }

        byId("ag-reference")?.addEventListener("change", event => {
            reference = targets.get(event.target.value);
            render();
        });
        priceField?.addEventListener("input", () => {
            const value = priceField.valueAsNumber;
            price = Number.isFinite(value) && value >= 0 ? client.convert(value, priceUnit(), "$/kg") : null;
            status.textContent = price === null ? "Enter a price of zero or more." : price !== savedPrice ? "Unsaved price preview." : "";
            render();
        });
        byId("ag-price-form")?.addEventListener("submit", savePrice);
        wheat.addEventListener("input", () => {
            renderBreakEven();
            if (wheat.value && !wheat.validity.valid) wheat.reportValidity();
        });
        document.addEventListener("unitizer:preferences-changed", () => {
            syncPriceField();
            render();
        });
        syncPriceField();
        byId("ag-results").hidden = false;
        render();
        byId("ag-load").hidden = true;
    }

    document.addEventListener("DOMContentLoaded", () => {
        const root = document.getElementById("ag-report");
        if (root) init(root).catch(error => {
            console.error("Agriculture scenario report could not render", error);
            const status = document.getElementById("ag-load");
            if (status) status.textContent = "Could not display scenario results. Reload this report to try again.";
        });
    });
})();
