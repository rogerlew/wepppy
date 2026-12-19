const createControlBaseStub = require("./helpers/control_base_stub");
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const change = element => element.dispatchEvent(new Event("change", { bubbles: true }));
const query = selector => document.querySelector(selector);
const tp = {
    example: "TP", id: "TP", name: "Total phosphorus as P", surface_mg_l: 0.003,
    lateral_mg_l: 0.004, baseflow_mg_l: 0.005, sediment_mg_kg: 1000
};
let wepp, post, enabled, binary, hourly;

async function mount(panel = {enabled: true, constituents: [tp]}, readonly = false) {
    jest.resetModules();
    document.body.innerHTML = `
    <form id="wepp_form"><div id="status"></div><div id="stacktrace"></div>
    <select name="wepp_bin" id="wepp_bin"><option>native</option><option>legacy</option><option>none</option></select>
    <div data-wepp-anisotropy data-hourly="true"></div>
    <input type="checkbox" checked id="checkbox_hourly_seepage" name="checkbox_hourly_seepage" data-wepp-routine="wepp_ui">
    <p data-pollutant-modes='{"native":"v1","legacy":"legacy","none":"none"}'></p>
    <details id="wepp_phosphorus_options"><input id="surf_runoff" name="surf_runoff" value="3"></details>
    <details id="wepp_pollutants_options">
    <input type="checkbox" name="checkbox_run_pollutants" id="checkbox_run_pollutants">
    <span data-pollutant-soil></span><span data-pollutant-phosphate></span>
    <div data-pollutant-list></div>
    <button type="button" data-pollutant-add>Add</button>
    <template data-pollutant-template><div class="scenario-item">
      <label for="choice">Constituent</label>
      <select id="choice"><option value=""></option>
      <option value="TP" data-values='["Total phosphorus as P",0.003,0.004,0.005,1000]'>TP</option>
      <option value="custom">Custom</option></select>
      <div class="scenario-item__filters"><div data-custom>
      <label for="id">ID</label><input id="id" name="id">
      <label for="name">Name</label><input id="name" name="name"></div>
      ${Object.keys(tp).slice(3).map(k => `<label for="${k}">Value</label><input name="${k}" id="${k}" type="number" step="any">`).join("")}
      </div><button type="button" data-pollutant-remove>Remove</button>
    </div></template>
    </details></form>`;
    const list = query("[data-pollutant-list]");
    list.dataset.pollutantList = JSON.stringify(panel);
    list.dataset.readonly = String(readonly);
    enabled = query("#checkbox_run_pollutants");
    binary = query("#wepp_bin");
    hourly = query("#checkbox_hourly_seepage");
    await import("../dom.js");
    await import("../forms.js");
    await import("../events.js");
    const {base} = createControlBaseStub({pushResponseStacktrace: jest.fn(), set_rq_job_id: jest.fn()});
    global.controlBase = () => base;
    post = jest.fn().mockResolvedValue({body: {job_id: "ok"}});
    global.WCHttp = {request: post,postJsonWithSessionToken: post, requestWithSessionToken: post, postJson: post, getJson: jest.fn()};
    global.url_for_run = path => path;
    await import("../pollutants.js");
    await import("../wepp.js");
    wepp = window.Wepp.getInstance();
}

afterEach(() => {
    jest.restoreAllMocks();
    ["Wepp", "WeppPollutants", "controlBase", "WCDom", "WCForms", "WCEvents", "WCHttp", "url_for_run"].forEach(key => {
        delete window[key];
    });
});

test("collects a singleton on Run and Prep and excludes it from all other actions", async () => {
    await mount({enabled: false, constituents: []});
    query("[data-pollutant-add]").click();
    const select = query(".scenario-item select");
    select.value = "TP";
    change(select);
    wepp.prepWatershedOnly();
    expect(post.mock.calls[0][1].pollutants).toEqual({enabled: false, constituents: [tp]});
    enabled.click();
    wepp.run();
    const base = {wepp_bin: "native", checkbox_hourly_seepage: true};
    expect(post.mock.calls[1][1]).toEqual({...base, pollutants: {enabled: true, constituents: [tp]}});
    await tick();
    for (const action of ["runWatershed", "runNoPrep", "runWatershedNoPrep", "runSwat", "runSwatNoPrep"]) {
        const count = post.mock.calls.length;
        wepp[action]();
        expect(post).toHaveBeenCalledTimes(count + 1);
        expect(post.mock.calls.at(-1)[1]).toEqual(base);
    }
    binary.value = "legacy";
    change(binary);
    wepp.run();
    expect(post.mock.calls.at(-1)[1]).toEqual({...base, wepp_bin: "legacy", surf_runoff: "3"});
    binary.value = "native";
    change(binary);
    expect(enabled.checked).toBe(false);
    expect(select.value).toBe("TP");
    await tick();
});

test("restores edits, focuses invalid enabled field and allows a disabled draft", async () => {
    await mount();
    const field = query('[data-field="surface_mg_l"]');
    expect(field.value).toBe("0.003");
    field.value = "";
    wepp.run();
    expect(post).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(field);
    enabled.click();
    wepp.run();
    expect(post.mock.calls[0][1].pollutants.constituents[0].surface_mg_l).toBeNull();
    await tick();
});

test("waits for hourly changes and blocks daily seepage", async () => {
    await mount();
    hourly.checked = false;
    wepp.run();
    expect(post).not.toHaveBeenCalled();
    hourly.click();
    wepp.run();
    expect(post).toHaveBeenCalledTimes(1);
    await tick();
    expect(post.mock.calls.at(-1)[0]).toBe("run-wepp");
});

test.each([true, false])("spatial replacement requires explicit confirmation (%s)", async confirm => {
    await mount();
    jest.spyOn(window, "confirm").mockReturnValue(confirm);
    post.mockRejectedValueOnce({status: 409, body: {error: {
        code: "pollutants_spatial_confirmation_required", details: {replace_spatial: "fingerprint"}
    }}});
    wepp.run();
    await tick();
    expect(post).toHaveBeenCalledTimes(confirm ? 2 : 1);
    expect(post.mock.calls[0][1].pollutants).not.toHaveProperty("replace_spatial");
    expect(post.mock.calls.at(-1)[1].pollutants.replace_spatial).toBe(confirm ? "fingerprint" : undefined);
});
test("Omni inherited panel is read only", async () => {
    await mount(undefined, true);
    expect(query("[data-pollutant-add]").disabled).toBe(true);
    expect(query(".scenario-item select").disabled).toBe(true);
    wepp.run();
    expect(post.mock.calls[0][1]).not.toHaveProperty("pollutants");
    await tick();
});

test("legacy prep confirms outside the panel, never retries twice", async () => {
    await mount();
    binary.value = "legacy";
    change(binary);
    jest.spyOn(window, "confirm").mockReturnValue(true);
    post.mockRejectedValue({status: 409, body: {error: {
        code: "pollutants_spatial_confirmation_required", details: {replace_spatial: "first"}
    }}});
    wepp.prepWatershedOnly();
    await tick();
    expect(post).toHaveBeenCalledTimes(2);
    expect(post.mock.calls[1][1]).not.toHaveProperty("pollutants");
    expect(post.mock.calls[1][1].replace_pollutant_spatial).toBe("first");
    expect(window.confirm).toHaveBeenCalledTimes(1);
});

test("no prep warns about unsaved edits and respects cancel", async () => {
    await mount();
    jest.spyOn(window, "confirm").mockReturnValue(false);
    query('[data-field="surface_mg_l"]').value = "0";
    wepp.runNoPrep();
    expect(post).not.toHaveBeenCalled();
    window.confirm.mockReturnValue(true);
    wepp.runWatershedNoPrep();
    expect(post.mock.calls[0][1]).not.toHaveProperty("pollutants");
    await tick();
});

test("custom rows preserve zero, duplicates need correction, buttons return focus", async () => {
    await mount();
    const add = query("[data-pollutant-add]");
    add.click();
    const select = document.activeElement;
    expect(select.tagName).toBe("SELECT");
    select.value = "custom";
    change(select);
    const row = select.closest(".scenario-item");
    const id = row.querySelector('[data-field="id"]');
    const name = row.querySelector('[data-field="name"]');
    id.value = "TP";
    name.value = "Custom <example>";
    row.querySelectorAll("input[type=number]").forEach(field => { field.value = "0"; });
    wepp.run();
    expect(post).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(id);
    id.value = "tp";
    select.value = "TP";
    change(select);
    select.value = "custom";
    change(select);
    wepp.run();
    expect(post.mock.calls[0][1].pollutants.constituents).toEqual([tp, {
        id: "tp", name: "Custom <example>", example: null,
        surface_mg_l: 0, lateral_mg_l: 0, baseflow_mg_l: 0, sediment_mg_kg: 0
    }]);
    expect(query(".scenario-item input[type=checkbox]")).toBeNull();
    expect(document.querySelectorAll("[data-pollutant-remove]")).toHaveLength(2);
    row.querySelector("[data-pollutant-remove]").click();
    expect(query(".scenario-item select").value).toBe("TP");
    expect(document.activeElement).toBe(add);
    expect(row.isConnected).toBe(false);
    query("[data-pollutant-remove]").click();
    expect(document.activeElement).toBe(add);
    expect(query(".scenario-item")).toBeNull();
    await tick();
});

test("drops stale legacy defaults on edit or mode switch and excludes both panels on unsupported versions", async () => {
    await mount();
    const surf = query("#surf_runoff");
    binary.value = "legacy";
    change(binary);
    global.WCHttp.getJson.mockResolvedValue({surf_runoff: 50});
    wepp.updatePhosphorus();
    surf.value = "20";
    surf.dispatchEvent(new Event("input", {bubbles: true}));
    await tick();
    expect(surf.value).toBe("20");
    wepp.updatePhosphorus();
    binary.value = "none";
    change(binary);
    wepp.run();
    expect(post.mock.calls[0][1]).toEqual({wepp_bin: "none", checkbox_hourly_seepage: true});
    await tick();
    expect(surf.value).toBe("20");
});

test("pending hourly error restores previous state and blocks an enabled submission", async () => {
    await mount();
    hourly.checked = false;
    query("[data-wepp-anisotropy]").dataset.hourly = "false";
    post.mockRejectedValueOnce(new Error("hourly update failed"));
    hourly.click();
    wepp.prepWatershedOnly();
    await tick();
    expect(post).toHaveBeenCalledTimes(1);
    expect(hourly.checked).toBe(false);
    expect(hourly.disabled).toBe(false);
});


test("disabled numeric drafts do not block browser validation", async () => {
    await mount();
    const field = query('[data-field="surface_mg_l"]');
    field.value = "-1";
    expect(field.checkValidity()).toBe(false);
    enabled.click();
    expect(field.checkValidity()).toBe(true);
    wepp.run();
    expect(post.mock.calls[0][1].pollutants.constituents[0].surface_mg_l).toBe(-1);
    await tick();
});
