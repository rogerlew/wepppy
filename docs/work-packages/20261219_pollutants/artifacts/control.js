// Offline exercise of the Advanced Options field and Omni scenario list.
const enabled = document.querySelector("#checkbox_run_pollutants");
const list = document.querySelector("#constituents");
const add = document.querySelector("#add");
const removeSelected = document.querySelector("#delete");
let sequence = 0;

function refresh() {
    const ids = new Set();
    const choices = Array.from(list.querySelectorAll("select"), select => select.value);
    document.querySelector("#phosphate-note").hidden = !(choices.includes("TP") && choices.includes("PO4_P"));
    document.querySelector("#soil-note").hidden = !list.querySelector("option[data-soil]:checked");
    removeSelected.disabled = !list.querySelector(":checked[type=checkbox]");
    enabled.setCustomValidity(enabled.checked && !list.children.length ? "Add a constituent." : "");
    for (const row of list.children) {
        const select = row.querySelector("select");
        const custom = select.value === "custom";
        const id = custom ? row.querySelector('[data-field="id"]').value.trim() : select.value;
        select.required = enabled.checked;
        select.setCustomValidity(enabled.checked && ids.has(id) ? "Choose a unique constituent ID." : "");
        if (id) ids.add(id);
        for (const field of row.querySelectorAll("[data-field]")) {
            if (field.type === "number") field.min = enabled.checked ? "0" : "";
            field.required = enabled.checked && (custom || field.type === "number");
            field.setCustomValidity(field.required && !field.value.trim() ? "Enter a value." : "");
        }
    }
}

add.onclick = () => {
    const row = document.querySelector("#constituent").content.firstElementChild.cloneNode(true);
    const index = ++sequence;
    for (const field of row.querySelectorAll("[id]")) {
        row.querySelector('label[for="' + field.id + '"]').htmlFor = field.id + "_" + index;
        if (field.name) {
            field.dataset.field = field.name;
            field.removeAttribute("name");
        }
        field.id += "_" + index;
    }
    const select = row.querySelector("select");
    const fields = Array.from(row.querySelectorAll("[data-field]"));
    const drafts = new Map();
    let previous = "";
    select.onchange = () => {
        if (previous) drafts.set(previous, fields.map(field => field.value));
        previous = select.value;
        const [name, ...numbers] = JSON.parse(select.selectedOptions[0].dataset.values || "[]");
        const values = drafts.get(previous) || (name ? [previous, name, ...numbers] : []);
        fields.forEach((field, i) => { field.value = values[i] ?? ""; });
        row.querySelector("[data-custom]").hidden = previous !== "custom";
        row.querySelector(".scenario-item__filters").hidden = !previous;
        refresh();
    };
    row.querySelector("button").onclick = () => {
        row.remove();
        refresh();
        add.focus();
    };
    list.append(row);
    refresh();
    select.focus();
};
removeSelected.onclick = () => {
    for (const field of list.querySelectorAll("input[type=checkbox]:checked")) {
        field.closest(".scenario-item").remove();
    }
    refresh();
    add.focus();
};
enabled.onchange = refresh;
list.oninput = refresh;
