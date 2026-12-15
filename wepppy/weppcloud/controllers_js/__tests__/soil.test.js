/**
 * @jest-environment jsdom
 */

const createControlBaseStub = require("./helpers/control_base_stub");

describe("Soil controller", () => {
    let postFormMock;
    let postJsonMock;
    let requestMock;
    let baseInstance;
    let statusStreamMock;
    let soil;
    let colorMapMock;

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <form id="soil_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>
                <div id="soil_mode0_controls"></div>
                <div id="soil_mode1_controls" style="display: none;"></div>
                <div id="soil_mode2_controls" style="display: none;"></div>
                <div id="soil_mode3_controls" style="display: none;"></div>
                <div id="soil_mode4_controls" style="display: none;"></div>
                <input type="radio" id="soil_mode0" name="soil_mode" value="0" checked>
                <input type="radio" id="soil_mode1" name="soil_mode" value="1">
                <input type="radio" id="soil_mode2" name="soil_mode" value="2">
                <input type="text" id="soil_single_selection" name="soil_single_selection" value="101">
                <select id="soil_single_dbselection" name="soil_single_dbselection">
                    <option value="">Select</option>
                    <option value="DB1">DB1</option>
                </select>
                <input type="checkbox" id="checkbox_ksflag" name="checkbox_ksflag">
                <input type="checkbox" id="clear_ssurgo_cache_on_rebuild" name="clear_ssurgo_cache_on_rebuild">
                <select id="sol_ver" name="sol_ver">
                    <option value="7778.0">7778.0</option>
                    <option value="9002.0">9002.0</option>
                </select>
                <button type="button" id="btn_build_soil">Build</button>
            </form>
            <p id="hint_build_soil"></p>
        `;

        await import("../dom.js");
        await import("../forms.js");

        postFormMock = jest.fn(() => Promise.resolve({ body: { job_id: "soil-job" } }));
        postJsonMock = jest.fn(() => Promise.resolve({ body: {} }));
        requestMock = jest.fn(() => Promise.resolve({ body: "<div>soil report</div>" }));

        global.WCHttp = {
            requestWithSessionToken: postFormMock,
            postJson: postJsonMock,
            request: requestMock,
            getJson: jest.fn(),
            isHttpError: jest.fn().mockReturnValue(false),
        };

        ({ base: baseInstance, statusStreamMock } = createControlBaseStub({
            pushResponseStacktrace: jest.fn(),
            pushErrorStacktrace: jest.fn(),
            set_rq_job_id: jest.fn(),
            triggerEvent: jest.fn(),
        }));

        global.controlBase = jest.fn(() => Object.assign({}, baseInstance));

        colorMapMock = { enableColorMap: jest.fn() };
        global.SubcatchmentDelineation = {
            getInstance: jest.fn(() => colorMapMock),
        };

        global.url_for_run = jest.fn((path, options) => {
            if (options && options.prefix) {
                return `${options.prefix}/runs/test/cfg/${path}`;
            }
            return path;
        });

        await import("../soil.js");
        soil = window.Soil.getInstance();
    });

    afterEach(() => {
        jest.clearAllMocks();
        delete window.Soil;
        delete global.WCHttp;
        delete global.controlBase;
        delete global.SubcatchmentDelineation;
        delete global.url_for_run;
        if (global.WCDom) {
            delete global.WCDom;
        }
        if (global.WCForms) {
            delete global.WCForms;
        }
        document.body.innerHTML = "";
    });

    test("keeps the accepted warning when a soil submission is rejected", async () => {
        const form = document.getElementById("soil_form");
        form.insertAdjacentHTML("beforeend", '<fieldset id="soil_esdac_subsoil_defaults"></fieldset>');
        const warning = document.getElementById("info");
        warning.textContent = "Subsoil defaults applied";
        baseInstance.reset_panel_state.mockImplementationOnce(() => {
            warning.replaceChildren();
        });
        postFormMock.mockRejectedValueOnce(new Error("Already building soil."));
        soil.build();
        await Promise.resolve();
        expect(warning.textContent).toBe("Subsoil defaults applied");
    });

    test("Armored Bare sends one explicit editable choice and omits disabled values", async () => {
        const form = document.getElementById("soil_form");
        form.insertAdjacentHTML("beforeend", `<input id="armored_bare_enabled" name="armored_bare_enabled" type="checkbox">`);
        const control = form.querySelector("#armored_bare_enabled");
        for (const [mode, checked, expected] of [[0, true, ["true"]], [0, false, ["false"]], [2, true, []]]) {
            soil.restore(mode);
            control.checked = checked;
            soil.build();
            await Promise.resolve();
            expect(postFormMock.mock.calls.at(-1)[1].body.getAll(control.name)).toEqual(expected);
        }
        control.setAttribute("data-fixed-disabled", "true");
        soil.restore(0);
        expect(control.disabled).toBe(true);
    });

    test("only submits ESDAC defaults for gridded soil", async () => {
        const form = document.getElementById("soil_form");
        form.insertAdjacentHTML("beforeend", `
            <fieldset id="soil_esdac_subsoil_defaults">
                <input name="esdac_subsoil_bulk_density" value="1.4">
            </fieldset>
        `);

        soil.restore(2);
        soil.build();
        await Promise.resolve();
        expect(postFormMock.mock.calls.at(-1)[1].body.has("esdac_subsoil_bulk_density")).toBe(false);
        expect(form.querySelector("#soil_esdac_subsoil_defaults").hidden).toBe(true);

        soil.restore(0);
        soil.build();
        await Promise.resolve();
        expect(postFormMock.mock.calls.at(-1)[1].body.get("esdac_subsoil_bulk_density")).toBe("1.4");
        expect(form.querySelector("#soil_esdac_subsoil_defaults").hidden).toBe(false);
    });

    test("build posts serialized form data and records job id", async () => {
        const pollCompletionValues = [];
        baseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });

        document.getElementById("soil_single_dbselection").value = "DB1";
        document.getElementById("clear_ssurgo_cache_on_rebuild").checked = true;
        soil.build();
        await Promise.resolve();

        expect(postFormMock).toHaveBeenCalledWith("/rq-engine/api/runs/test/cfg/build-soils", expect.objectContaining({
            method: "POST",
            body: expect.any(URLSearchParams),
            form: expect.any(HTMLFormElement),
        }));
        const params = postFormMock.mock.calls[0][1].body;
        expect(params.get("soil_single_selection")).toBe("101");
        expect(params.get("clear_ssurgo_cache_on_rebuild")).toBe("on");
        expect(baseInstance.connect_status_stream).toHaveBeenCalledWith(expect.any(Object));
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(soil, "soil-job");
        expect(pollCompletionValues).toEqual(["SOILS_BUILD_TASK_COMPLETED"]);
    });

    test("restored upload mode preserves a newly selected soil", async () => {
        const NativeFormData = global.FormData;
        const constructor = jest.spyOn(global, "FormData").mockImplementation((form) => {
            const data = new NativeFormData(form);
            data.set("input_upload_single_soil", new File(["source"], "custom.SOL"));
            return data;
        });
        try {
            soil.restore(5);
            soil.build();
            await Promise.resolve();
            expect(postFormMock.mock.calls[0][1].body.get("input_upload_single_soil").name).toBe("custom.SOL");
        } finally {
            constructor.mockRestore();
        }
    });

    test("single user-defined mode sends multipart and omits an empty chooser", async () => {
        soil.mode = 5;
        const input = document.createElement("input");
        input.type = "file";
        input.name = "input_upload_single_soil";
        document.getElementById("soil_form").appendChild(input);
        soil.build();
        await Promise.resolve();
        const body = postFormMock.mock.calls[0][1].body;
        expect(body).toBeInstanceOf(FormData);
        expect(body.has("input_upload_single_soil")).toBe(false);
        expect(body.get("soil_single_selection")).toBe("101");
    });

    test("poll failure pushes stacktrace and emits job error", async () => {
        global.WCHttp.getJson.mockResolvedValueOnce({ exc_info: "trace line" });
        soil.rq_job_id = "job-123";

        soil.handle_job_status_response(soil, { status: "failed" });
        await Promise.resolve();
        await Promise.resolve();
        await Promise.resolve();

        expect(global.WCHttp.getJson).toHaveBeenCalledWith("/rq-engine/api/jobinfo/job-123", { params: undefined });
        expect(baseInstance.pushResponseStacktrace).toHaveBeenCalledWith(
            soil,
            expect.objectContaining({
                error: expect.objectContaining({ message: expect.stringContaining("failed") }),
                stacktrace: expect.any(Array)
            })
        );
        const jobErrorCalls = baseInstance.triggerEvent.mock.calls.filter((call) => call[0] === "job:error");
        expect(jobErrorCalls).toHaveLength(1);
        expect(jobErrorCalls[0][1]).toEqual(expect.objectContaining({ job_id: "job-123", status: "failed", source: "poll" }));
    });

    test("setMode posts JSON payload with parsed integers", async () => {
        document.getElementById("soil_single_selection").value = "303";
        document.getElementById("soil_single_dbselection").value = "DB1";

        soil.setMode(1);
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith("tasks/set_soil_mode/", {
            mode: 1,
            soil_single_selection: 303,
            soil_single_dbselection: "DB1",
        }, expect.objectContaining({ form: expect.any(HTMLFormElement) }));

        expect(soil.mode).toBe(1);
        expect(document.getElementById("soil_mode1_controls").hidden).toBe(false);
        expect(document.getElementById("soil_mode0_controls").hidden).toBe(true);
    });

    test("ksflag change posts boolean payload", async () => {
        postJsonMock.mockClear();
        soil.set_ksflag(true);
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith("tasks/set_soils_ksflag/", { ksflag: true }, expect.any(Object));
    });

    test("sol_ver change triggers disturbed payload", async () => {
        postJsonMock.mockClear();
        const select = document.getElementById("sol_ver");
        select.value = "9002.0";
        select.dispatchEvent(new Event("change", { bubbles: true }));
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith("tasks/set_disturbed_sol_ver/", { sol_ver: "9002.0" }, expect.any(Object));
    });

    test("completion trigger is idempotent", () => {
        jest.spyOn(soil, "report").mockImplementation(() => {});

        soil.triggerEvent("SOILS_BUILD_TASK_COMPLETED");
        soil.triggerEvent("SOILS_BUILD_TASK_COMPLETED");

        expect(baseInstance.disconnect_status_stream).toHaveBeenCalledTimes(1);
        expect(colorMapMock.enableColorMap).toHaveBeenCalledTimes(1);
        expect(soil.report).toHaveBeenCalledTimes(1);
    });

    test("bootstrap wires job id and restores mode", () => {
        const triggerSpy = jest.spyOn(soil, "triggerEvent");
        soil.bootstrap({
            jobIds: { build_soils_rq: "soil-bootstrap" },
            data: { soils: { hasSoils: true, mode: 2, singleDbSelection: "DB2" } }
        });

        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(soil, "soil-bootstrap");
        expect(triggerSpy).toHaveBeenCalledWith("SOILS_BUILD_TASK_COMPLETED");
        expect(document.getElementById("soil_mode2").checked).toBe(true);
    });
});
