/* Project pollutant drafts. WEPP Run and Prep own validation and submission. */
(function () {
    "use strict";

    function invalid(field, message) {
        for (let p = field.parentElement; p; p = p.parentElement) {
            if (p.tagName === "DETAILS") { p.open = true; }
        }
        field.setCustomValidity(message);
        field.focus();
        field.reportValidity();
        field.setCustomValidity("");
        return null;
    }

    function editor(card, dom) {
        const list = dom.qs("[data-pollutant-list]", card);
        const template = dom.qs("[data-pollutant-template]", card);
        const enabled = dom.qs("#checkbox_run_pollutants", card);
        const hourly = dom.qs("#checkbox_hourly_seepage");
        const add = dom.qs("[data-pollutant-add]", card);
        const removeSelected = dom.qs("[data-pollutant-delete]", card);
        const inherited = list.dataset.readonly === "true";
        const initial = JSON.parse(list.dataset.pollutantList);
        let sequence = 0;

        function refresh() {
            const choices = Array.from(list.querySelectorAll("select"), select => select.value);
            dom.qs("[data-pollutant-phosphate]", card).hidden = !(choices.includes("TP") && choices.includes("PO4_P"));
            dom.qs("[data-pollutant-soil]", card).hidden = !list.querySelector("option[data-soil]:checked");
            for (const field of list.querySelectorAll("input[type=number]")) {
                field.min = enabled.checked ? "0" : "";
            }
            removeSelected.disabled = inherited || add.disabled || !list.querySelector("input[type=checkbox]:checked");
        }

        function append(entry) {
            const row = template.content.firstElementChild.cloneNode(true);
            const number = ++sequence;
            for (const field of row.querySelectorAll("[id]")) {
                const id = "wepp_pollutant_" + number + "_" + field.id;
                const label = row.querySelector('label[for="' + field.id + '"]');
                if (label) { label.htmlFor = id; }
                field.id = id;
                // No individual form keys. Collect all rows in one structured object.
                if (field.name) {
                    field.dataset.field = field.name;
                    field.removeAttribute("name");
                }
            }
            const select = row.querySelector("select");
            const fields = Array.from(row.querySelectorAll("[data-field]"));
            const drafts = new Map();
            let previous = "";
            function choose() {
                if (previous) { drafts.set(previous, fields.map(field => field.value)); }
                previous = select.value;
                const [name, ...numbers] = JSON.parse(select.selectedOptions[0].dataset.values || "[]");
                const values = drafts.get(previous) || (name ? [previous, name, ...numbers] : []);
                fields.forEach((field, i) => { field.value = values[i] ?? ""; });
                row.querySelector("[data-custom]").hidden = previous !== "custom";
                row.querySelector(".scenario-item__filters").hidden = !previous;
            }
            if (entry) {
                select.value = entry.example || "custom";
                drafts.set(select.value, fields.map(field => entry[field.dataset.field]));
            }
            choose();
            select.addEventListener("change", choose);
            list.append(row);
            return select;
        }

        function remove(rows) {
            for (const row of rows) { row.remove(); }
            refresh();
            add.focus();
        }

        enabled.checked = initial.enabled;
        initial.constituents.forEach(append);
        if (inherited || dom.qs('[data-project-toggle="readonly"]:checked')) {
            card.querySelectorAll("select, input, button").forEach(control => {
                if (inherited) {
                    control.classList.remove("disable-readonly");
                    control.disabled = true;
                } else if (control.matches("input[type=number], input[type=text]")) {
                    control.readOnly = true;
                } else {
                    control.disabled = true;
                }
            });
        }
        refresh();
        dom.delegate(card, "click", "[data-pollutant-add]", function () {
            append().focus();
            refresh();
        });
        dom.delegate(card, "click", "[data-pollutant-remove]", function () {
            remove([this.closest(".scenario-item")]);
        });
        dom.delegate(card, "click", "[data-pollutant-delete]", function () {
            remove(Array.from(list.querySelectorAll("input[type=checkbox]:checked"), field => field.closest(".scenario-item")));
        });
        list.addEventListener("change", refresh);
        enabled.addEventListener("change", refresh);

        function collect(validate) {
            const active = validate && enabled.checked;
            if (active && hourly && !hourly.checked) {
                return invalid(hourly, "Select hourly seepage under WEPP UI or turn off Run pollutants.");
            }
            if (active && !list.children.length) {
                return invalid(enabled, "Add a constituent or turn off Run pollutants.");
            }
            const ids = new Set();
            const constituents = [];
            for (const row of list.children) {
                const select = row.querySelector("select");
                if (active && !select.value) {
                    return invalid(select, "Select a constituent or Custom.");
                }
                const item = {example: select.value === "custom" ? null : select.value || null};
                for (const field of row.querySelectorAll("[data-field]")) {
                    const key = field.dataset.field;
                    if (field.type === "number") {
                        if (active && (!Number.isFinite(field.valueAsNumber) || field.valueAsNumber < 0)) {
                            return invalid(field, "Enter a nonnegative concentration. Enter zero to exclude this pathway.");
                        }
                        item[key] = field.value === "" ? null : field.valueAsNumber;
                    } else {
                        item[key] = field.value.trim();
                        if (active && !item[key]) { return invalid(field, "Enter a constituent " + key + "."); }
                    }
                }
                if (active && ids.has(item.id)) {
                    const target = item.example ? select : row.querySelector('[data-field="id"]');
                    return invalid(target, "Choose a unique constituent ID.");
                }
                ids.add(item.id);
                constituents.push(item);
            }
            return {enabled: enabled.checked, constituents};
        }

        let accepted = JSON.stringify(collect(false));
        return {
            enabled, inherited, collect, refresh,
            changed: () => accepted !== JSON.stringify(collect(false)),
            saved: panel => { accepted = JSON.stringify(panel); }
        };
    }

    window.WeppPollutants = function (form, dom) {
        const notice = dom.qs("[data-pollutant-modes]", form);
        const modes = JSON.parse(notice.dataset.pollutantModes);
        const binary = dom.qs("#wepp_bin", form);
        const legacy = dom.qs("#wepp_phosphorus_options", form);
        const card = dom.qs("#wepp_pollutants_options", form);
        const panel = card && editor(card, dom);
        let mode;
        let legacyEpoch = 0;
        let switched = false;
        function sync() {
            const next = modes[binary.value] || "unavailable";
            if (next === mode) { return; }
            mode = next;
            legacyEpoch++;
            if (legacy) { legacy.hidden = mode !== "legacy"; }
            if (card) {
                card.hidden = mode !== "v1";
                if (card.hidden && panel.enabled.checked) {
                    panel.enabled.checked = false;
                    panel.refresh();
                    switched = true;
                }
            }
            const messages = [];
            if (mode === "unavailable") { messages.push("Pollutant support could not be verified for the selected WEPP Exec."); }
            if (switched) { messages.push("Pollutants are inactive. Select a supported WEPP Exec and check Run pollutants to enable them again."); }
            notice.textContent = messages.join(" ");
            notice.hidden = !messages.length;
        }
        if (legacy) { legacy.addEventListener("input", () => { legacyEpoch++; }); }
        binary.addEventListener("change", sync);
        if (panel) {
            panel.enabled.addEventListener("change", () => {
                if (panel.enabled.checked) { switched = false; notice.hidden = true; }
            });
        }
        sync();
        return {
            legacyVersion: () => mode === "legacy" ? legacyEpoch : null,
            saved: payload => { if (payload.pollutants) { panel.saved(payload.pollutants); } },
            build(payload, action) {
                sync();
                delete payload.checkbox_run_pollutants;
                if (mode !== "legacy") {
                    for (const key of ["surf_runoff", "lateral_flow", "baseflow", "sediment"]) {
                        delete payload[key];
                        delete payload["phosphorus_opts_" + key];
                    }
                }
                if (mode === "v1" && panel && !panel.inherited) {
                    if (action === "prepare") {
                        payload.pollutants = panel.collect(true);
                        if (!payload.pollutants) { return null; }
                    } else if (action === "checkout" && panel.changed() &&
                        !window.confirm("Run without prep uses the checked-out Bootstrap inputs and ignores unsaved pollutant edits. Continue?")) {
                        return null;
                    }
                }
                return payload;
            }
        };
    };
})();
