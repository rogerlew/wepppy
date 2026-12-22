/**
 * @jest-environment jsdom
 */

const createControlBaseStub = require("./helpers/control_base_stub");

describe("Wepp controller", () => {
    let postJsonMock;
    let requestMock;
    let getJsonMock;
    let controlBaseInstance;
    let statusStreamMock;
    let wepp;

    test("anisotropy follows acknowledged hourly state and preserves read-only", async () => {
        const upper = document.querySelector('[name="soil_anisotropy_upper"]');
        const lower = document.querySelector('[name="soil_anisotropy_lower"]');
        const checkbox = document.getElementById("checkbox_hourly_seepage");
        let complete;
        postJsonMock.mockImplementationOnce(() => new Promise((resolve) => { complete = resolve; }));
        checkbox.checked = true;
        const pending = wepp.set_run_wepp_routine("wepp_ui", true);
        expect(upper.disabled).toBe(true);
        expect(checkbox.disabled).toBe(true);
        complete({ body: { Content: { routine: "wepp_ui", state: true } } });
        await pending;
        expect(upper.disabled).toBe(false);
        upper.readOnly = true;
        postJsonMock.mockRejectedValueOnce(new Error("save failed"));
        checkbox.checked = false;
        await wepp.set_run_wepp_routine("wepp_ui", false);
        expect(checkbox.checked).toBe(true);
        expect(upper.disabled).toBe(false);
        expect(upper.readOnly).toBe(true);
        await wepp.set_run_wepp_routine("wepp_ui", false);
        expect(upper.disabled).toBe(true);
        expect(lower.disabled).toBe(true);
        expect(upper.value).toBe("25");
    });

    test("hourly acknowledgement cannot enable anisotropy outside MOFE", async () => {
        document.querySelector("[data-wepp-anisotropy]").dataset.multiOfe = "false";
        await wepp.set_run_wepp_routine("wepp_ui", true);
        expect(document.querySelector('[name="soil_anisotropy_upper"]').disabled).toBe(true);
    });

    test("hourly completion preserves a newly read-only project", async () => {
        const readonly = document.createElement("input");
        readonly.type = "checkbox";
        readonly.dataset.projectToggle = "readonly";
        document.body.appendChild(readonly);
        let complete;
        postJsonMock.mockImplementationOnce(() => new Promise((resolve) => { complete = resolve; }));
        const pending = wepp.set_run_wepp_routine("wepp_ui", true);
        readonly.checked = true;
        document.getElementById("checkbox_hourly_seepage").disabled = true;
        document.querySelector('[name="soil_anisotropy_upper"]').readOnly = true;
        complete({ body: { Content: { state: true } } });
        await pending;
        expect(document.getElementById("checkbox_hourly_seepage").disabled).toBe(true);
        expect(document.querySelector('[name="soil_anisotropy_upper"]').readOnly).toBe(true);
    });

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <form id="wepp_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>
                <div id="wepp-results"></div>
                <input name="clip_soils" type="checkbox" checked>
                <input name="clip_soils_minimum" type="checkbox">
                <input name="clip_soils_minimum_depth" type="number" value="200">
                <input name="rosetta_wc_fc_from_disturbed_bd_override" type="checkbox" checked>
                <input name="clip_hillslopes" type="checkbox">
                <input name="initial_sat" type="number" value="0.3">
                <select id="channel_critical_shear">
                    <option value="1">1</option>
                </select>
                <input id="surf_runoff" value="">
                <input id="lateral_flow" value="">
                <input id="baseflow" value="">
                <input id="sediment" value="">
                <button type="button" data-wepp-action="run"></button>
                <button type="button" data-wepp-action="prep-watershed"></button>
                <input type="checkbox" data-wepp-routine="pmet">
                <input id="checkbox_hourly_seepage" type="checkbox" data-wepp-routine="wepp_ui">
                <div data-wepp-anisotropy data-multi-ofe="true" data-hourly="false">
                    <input name="soil_anisotropy_upper" value="25" disabled>
                    <input name="soil_anisotropy_lower" value="3" disabled>
                </div>
                <select id="reveg_scenario" data-wepp-role="reveg-scenario">
                    <option value="">Observed</option>
                    <option value="user_cover_transform">User cover</option>
                </select>
                <div id="user_defined_cover_transform_container" hidden>
                    <input type="file" data-wepp-action="upload-cover-transform">
                </div>
            </form>
            <div id="wepp_status_panel"></div>
            <div id="wepp_stacktrace_panel"></div>
        `;

        await import("../dom.js");
        await import("../events.js");
        await import("../forms.js");

        ({ base: controlBaseInstance, statusStreamMock } = createControlBaseStub({
            triggerEvent: jest.fn(),
            pushResponseStacktrace: jest.fn(),
            pushErrorStacktrace: jest.fn(),
            set_rq_job_id: jest.fn(),
            stop_job_status_polling: jest.fn()
        }));

        global.controlBase = jest.fn(() => Object.assign({}, controlBaseInstance));

        postJsonMock = jest.fn(() => Promise.resolve({ body: { job_id: "job-1" } }));
        getJsonMock = jest.fn(() => Promise.resolve({
            surf_runoff: 1.23456,
            lateral_flow: 2.34567,
            baseflow: 3.45678,
            sediment: 9.87
        }));
        requestMock = jest.fn((url) => Promise.resolve({ body: "<div>" + url + "</div>" }));

        global.WCHttp = {
            request: requestMock,
            requestWithSessionToken: requestMock,
            postJson: postJsonMock,
            postJsonWithSessionToken: postJsonMock,
            getJson: getJsonMock,
            isHttpError: jest.fn(() => false)
        };

        global.StatusStream = {
            attach: jest.fn(() => ({ append: jest.fn() }))
        };

        global.Project = {
            getInstance: jest.fn(() => ({
                set_preferred_units: jest.fn()
            }))
        };

        global.Observed = {
            getInstance: jest.fn(() => ({
                onWeppRunCompleted: jest.fn()
            }))
        };

        global.url_for_run = (path, options) => {
            if (options && options.prefix) {
                return `${options.prefix}/runs/test/cfg/${path}`;
            }
            return path;
        };
        window.runid = "test-run";
        window.Node = window.Node || Element;

        await import("../wepp.js");
        wepp = window.Wepp.getInstance();
    });

    afterEach(() => {
        jest.clearAllMocks();
        delete window.runid;
        delete global.WCHttp;
        delete global.controlBase;
        delete global.StatusStream;
        delete global.Project;
        delete global.Observed;
        delete global.url_for_run;
        delete window.WCControllerBootstrap;
        delete window.Wepp;
        if (global.WCDom) {
            delete global.WCDom;
        }
        if (global.WCEvents) {
            delete global.WCEvents;
        }
        if (global.WCForms) {
            delete global.WCForms;
        }
    });

    test("tracing follows WEPP Exec and only sends active preparation settings", async () => {
        const form = document.querySelector("#wepp_form");
        form.insertAdjacentHTML("beforeend", `<select id="wepp_bin"><option>standard</option>
            <option>forest</option></select>
            <details data-tracing-binary="forest" hidden>
              <input type="checkbox" id="trace_hillslope_sediment" name="trace_hillslope_sediment">
              <div data-trace-cutoff><input name="hillslope_event_threshold_kg" value="2.5"></div>
            </details>`);
        const binary = form.querySelector("#wepp_bin");
        const card = form.querySelector("[data-tracing-binary]");
        const checkbox = card.querySelector("input");
        const select = value => {
            binary.value = value;
            binary.dispatchEvent(new Event("change", { bubbles: true }));
        };
        async function submit(action) {
            postJsonMock.mockClear();
            await wepp[action]();
            return postJsonMock.mock.calls[0][1];
        }
        select("forest");
        expect(card.hidden).toBe(false);
        expect(card.querySelector("[data-trace-cutoff]").hidden).toBe(true);
        const off = await submit("run");
        expect(off.trace_hillslope_sediment).toBe(false);
        expect(off).not.toHaveProperty("hillslope_event_threshold_kg");
        checkbox.click();
        expect(card.querySelector("[data-trace-cutoff]").hidden).toBe(false);
        const enabled = { trace_hillslope_sediment: true, hillslope_event_threshold_kg: "2.5" };
        expect(await submit("runWatershed")).toMatchObject(enabled);
        select("standard");
        expect(card.hidden).toBe(true);
        expect(await submit("run")).not.toHaveProperty("trace_hillslope_sediment");
        select("forest");
        expect(await submit("prepWatershedOnly")).toMatchObject(enabled);
        for (const action of ["runNoPrep", "runWatershedNoPrep", "runSwat"]) {
            const payload = await submit(action);
            expect(payload).not.toHaveProperty("trace_hillslope_sediment");
            expect(payload).not.toHaveProperty("hillslope_event_threshold_kg");
        }
    });

    test("uses the current WEPP Exec selection on WQ mount and subsequent changes", () => {
        const form = document.querySelector("#wepp_form");
        form.insertAdjacentHTML("beforeend", `<select id="wepp_bin"><option>standard</option>
            <option selected>forest</option></select>
            <p data-wq-binaries='["forest"]'><span data-wq-supported hidden></span>
            <span data-wq-unsupported></span></p>`);
        const binary = form.querySelector("#wepp_bin");
        window.Wepp.getInstance().syncWqSupport();
        expect(form.querySelector("[data-wq-supported]").hidden).toBe(false);
        expect(form.querySelector("[data-wq-unsupported]").hidden).toBe(true);
        binary.value = "standard";
        binary.dispatchEvent(new Event("change", {bubbles: true}));
        expect(form.querySelector("[data-wq-supported]").hidden).toBe(true);
        expect(form.querySelector("[data-wq-unsupported]").hidden).toBe(false);
    });

    test("mounts a WQ input editor after a Mods toggle and saves the selected hillslope", async () => {
        const form = document.querySelector("#wepp_form");
        form.insertAdjacentHTML("beforeend", `<div data-wq-editor data-controls='{"7":"previous"}'>
            <select id="wq-saved"><option value=""></option><option value="7">7</option></select>
            <input id="wq-hillslope"><textarea id="wq-text"></textarea>
            <button type="button" data-wq-action="save"></button>
            <button type="button" data-wq-action="remove"></button><span data-wq-status></span></div>`);
        const saved = form.querySelector("#wq-saved");
        saved.value = "7";
        saved.dispatchEvent(new Event("change", {bubbles: true}));
        const editor = form.querySelector("#wq-text");
        expect(editor.value).toBe("previous");
        editor.value = "updated";
        postJsonMock.mockResolvedValueOnce({body: {Content: {controls: {"7": "updated"}}}});
        form.querySelector("[data-wq-action=save]").click();
        await new Promise(resolve => setTimeout(resolve, 0));
        expect(postJsonMock).toHaveBeenCalledWith("tasks/weppwq",
            {action: "save", hillslope: "7", text: "updated"}, {form});
        expect(form.querySelector("[data-wq-status]").textContent).toContain("Saved input for hillslope 7");
    });

    test("run submits JSON payload and sets job id", async () => {
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });

        const runButton = document.querySelector('[data-wepp-action="run"]');
        runButton.dispatchEvent(new Event("click", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/run-wepp",
            expect.objectContaining({
                clip_soils: true,
                clip_soils_minimum: false,
                clip_soils_minimum_depth: "200",
                rosetta_wc_fc_from_disturbed_bd_override: true,
                initial_sat: "0.3"
            }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), "job-1");
        expect(pollCompletionValues).toEqual(["WEPP_RUN_TASK_COMPLETED"]);
    });

    test("run handles message-only responses without undefined job id", async () => {
        postJsonMock.mockResolvedValueOnce({ body: { message: "Set wepp inputs for batch processing" } });
        const completed = jest.fn();
        wepp.events.on("wepp:run:completed", completed);

        const runButton = document.querySelector('[data-wepp-action="run"]');
        runButton.dispatchEvent(new Event("click", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), null);
        expect(document.getElementById("status").innerHTML).toContain("Set wepp inputs for batch processing");
        expect(document.getElementById("status").innerHTML).not.toContain("undefined");
        expect(completed).toHaveBeenCalledWith(expect.objectContaining({ job_id: null }));
    });

    test("runWatershed submits JSON payload and sets job id", async () => {
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });

        wepp.runWatershed();

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/run-wepp-watershed",
            expect.objectContaining({
                clip_soils: true,
                clip_soils_minimum: false,
                clip_soils_minimum_depth: "200",
                rosetta_wc_fc_from_disturbed_bd_override: true,
                initial_sat: "0.3"
            }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), "job-1");
        expect(pollCompletionValues).toEqual(["WEPP_RUN_TASK_COMPLETED"]);
    });

    test("prepWatershedOnly submits JSON payload and sets prep completion event", async () => {
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });

        const prepButton = document.querySelector('[data-wepp-action="prep-watershed"]');
        prepButton.dispatchEvent(new Event("click", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/prep-wepp-watershed",
            expect.objectContaining({
                clip_soils: true,
                clip_soils_minimum: false,
                clip_soils_minimum_depth: "200",
                rosetta_wc_fc_from_disturbed_bd_override: true,
                initial_sat: "0.3"
            }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), "job-1");
        expect(pollCompletionValues).toEqual(["WEPP_PREP_TASK_COMPLETED"]);
    });

    test("runWatershed handles message-only responses without undefined job id", async () => {
        postJsonMock.mockResolvedValueOnce({ body: { message: "Set wepp inputs for batch processing" } });
        const completed = jest.fn();
        wepp.events.on("wepp:run_watershed:completed", completed);

        wepp.runWatershed();

        await Promise.resolve();
        await Promise.resolve();

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), null);
        expect(document.getElementById("status").innerHTML).toContain("Set wepp inputs for batch processing");
        expect(document.getElementById("status").innerHTML).not.toContain("undefined");
        expect(completed).toHaveBeenCalledWith(expect.objectContaining({ job_id: null }));
    });

    test("runWatershed emits watershed completion event after queued job completes", async () => {
        const completed = jest.fn();
        const runCompleted = jest.fn();
        wepp.events.on("wepp:run_watershed:completed", completed);
        wepp.events.on("wepp:run:completed", runCompleted);

        wepp.runWatershed();
        await Promise.resolve();
        await Promise.resolve();

        wepp.triggerEvent("WEPP_RUN_TASK_COMPLETED", { source: "status" });

        expect(completed).toHaveBeenCalledWith(expect.objectContaining({ source: "status" }));
        expect(runCompleted).not.toHaveBeenCalled();
    });

    test("runSwat submits JSON payload and sets job id", async () => {
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });

        wepp.runSwat();

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/run-swat",
            expect.objectContaining({
                clip_soils: true,
                clip_soils_minimum: false,
                clip_soils_minimum_depth: "200",
                rosetta_wc_fc_from_disturbed_bd_override: true,
                initial_sat: "0.3"
            }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), "job-1");
        expect(pollCompletionValues).toEqual(["SWAT_RUN_TASK_COMPLETED"]);
    });

    test("runNoPrep handles message-only responses without undefined job id", async () => {
        postJsonMock.mockResolvedValueOnce({ body: { message: "Set wepp inputs for batch processing" } });

        wepp.runNoPrep();

        await Promise.resolve();
        await Promise.resolve();

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), null);
        expect(document.getElementById("status").innerHTML).toContain("Set wepp inputs for batch processing");
        expect(document.getElementById("status").innerHTML).not.toContain("undefined");
    });

    test("runWatershedNoPrep handles message-only responses without undefined job id", async () => {
        postJsonMock.mockResolvedValueOnce({ body: { message: "Set wepp inputs for batch processing" } });

        wepp.runWatershedNoPrep();

        await Promise.resolve();
        await Promise.resolve();

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), null);
        expect(document.getElementById("status").innerHTML).toContain("Set wepp inputs for batch processing");
        expect(document.getElementById("status").innerHTML).not.toContain("undefined");
    });

    test("runSwatNoPrep handles message-only responses without undefined job id", async () => {
        postJsonMock.mockResolvedValueOnce({ body: { message: "Set swat inputs for batch processing" } });

        wepp.runSwatNoPrep();

        await Promise.resolve();
        await Promise.resolve();

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), null);
        expect(document.getElementById("status").innerHTML).toContain("Set swat inputs for batch processing");
        expect(document.getElementById("status").innerHTML).not.toContain("undefined");
    });

    test("runSwat handles message-only responses without undefined job id", async () => {
        postJsonMock.mockResolvedValueOnce({ body: { message: "Set swat inputs for batch processing" } });

        wepp.runSwat();

        await Promise.resolve();
        await Promise.resolve();

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(expect.any(Object), null);
        expect(document.getElementById("status").innerHTML).toContain("Set swat inputs for batch processing");
        expect(document.getElementById("status").innerHTML).not.toContain("undefined");
    });

    test("run emits lifecycle events", async () => {
        const started = jest.fn();
        const queued = jest.fn();
        const completed = jest.fn();

        wepp.events.on("wepp:run:started", started);
        wepp.events.on("wepp:run:queued", queued);
        wepp.events.on("wepp:run:completed", completed);

        wepp.run();
        await Promise.resolve();
        await Promise.resolve();
        expect(started).toHaveBeenCalled();
        expect(queued).toHaveBeenCalledWith(expect.objectContaining({ job_id: "job-1" }));

        wepp.triggerEvent("WEPP_RUN_TASK_COMPLETED");
        expect(completed).toHaveBeenCalled();
    });

    test("completion trigger is idempotent", () => {
        const observedInstance = { onWeppRunCompleted: jest.fn() };
        global.Observed.getInstance.mockReturnValue(observedInstance);

        jest.spyOn(wepp, "report").mockImplementation(() => {});

        wepp.triggerEvent("WEPP_RUN_TASK_COMPLETED");
        wepp.triggerEvent("WEPP_RUN_TASK_COMPLETED");

        expect(controlBaseInstance.disconnect_status_stream).toHaveBeenCalledTimes(1);
        expect(wepp.report).toHaveBeenCalledTimes(1);
        expect(observedInstance.onWeppRunCompleted).toHaveBeenCalledTimes(1);
    });

    test("prep completion trigger is idempotent and does not refresh report", () => {
        const observedInstance = { onWeppRunCompleted: jest.fn() };
        global.Observed.getInstance.mockReturnValue(observedInstance);

        const reportSpy = jest.spyOn(wepp, "report").mockImplementation(() => {});
        const prepCompleted = jest.fn();
        wepp.events.on("wepp:prep_only:completed", prepCompleted);

        wepp.prepWatershedOnly();
        return Promise.resolve()
            .then(() => Promise.resolve())
            .then(() => {
                wepp.triggerEvent("WEPP_PREP_TASK_COMPLETED");
                wepp.triggerEvent("WEPP_PREP_TASK_COMPLETED");

                expect(controlBaseInstance.disconnect_status_stream).toHaveBeenCalledTimes(1);
                expect(reportSpy).not.toHaveBeenCalled();
                expect(observedInstance.onWeppRunCompleted).not.toHaveBeenCalled();
                expect(prepCompleted).toHaveBeenCalledTimes(1);
            });
    });

    test("poll failure pushes stacktrace and emits job error", async () => {
        getJsonMock.mockResolvedValueOnce({ exc_info: "trace line" });
        wepp.rq_job_id = "job-123";

        wepp.handle_job_status_response(wepp, { status: "failed" });
        await Promise.resolve();
        await Promise.resolve();
        await Promise.resolve();

        expect(getJsonMock).toHaveBeenCalledWith("/rq-engine/api/jobinfo/job-123", { params: undefined });
        expect(controlBaseInstance.pushResponseStacktrace).toHaveBeenCalledWith(
            wepp,
            expect.objectContaining({
                error: expect.objectContaining({ message: expect.stringContaining("failed") }),
                stacktrace: expect.any(Array)
            })
        );
        const jobErrorCalls = controlBaseInstance.triggerEvent.mock.calls.filter((call) => call[0] === "job:error");
        expect(jobErrorCalls).toHaveLength(1);
        expect(jobErrorCalls[0][1]).toEqual(expect.objectContaining({ job_id: "job-123", status: "failed", source: "poll" }));
    });

    test("set_run_wepp_routine posts JSON payload via delegate", async () => {
        var toggle = document.querySelector('[data-wepp-routine="pmet"]');
        toggle.checked = true;
        toggle.dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_run_wepp_routine/",
            { routine: "pmet", state: true },
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
    });

    test("updatePhosphorus populates numeric fields", async () => {
        await wepp.updatePhosphorus();
        await Promise.resolve();

        expect(getJsonMock).toHaveBeenCalledWith("query/wepp/phosphorus_opts/");

        expect(document.getElementById("surf_runoff").value).toBe("1.2346");
        expect(document.getElementById("lateral_flow").value).toBe("2.3457");
        expect(document.getElementById("baseflow").value).toBe("3.4568");
        expect(document.getElementById("sediment").value).toBe("10");
    });

    test("report fetches results, summary, and emits event", async () => {
        const reportLoaded = jest.fn();
        wepp.events.on("wepp:report:loaded", reportLoaded);

        wepp.report();
        await Promise.resolve();
        await Promise.resolve();

        expect(requestMock).toHaveBeenCalledWith("report/wepp/results/");
        expect(requestMock).toHaveBeenCalledWith("report/wepp/run_summary/");
        expect(document.getElementById("wepp-results").innerHTML).toContain("report/wepp/results/");
        expect(document.getElementById("info").innerHTML).toContain("report/wepp/run_summary/");
        expect(reportLoaded).toHaveBeenCalledWith(expect.objectContaining({
            summary: expect.stringContaining("report/wepp/run_summary/"),
            results: expect.stringContaining("report/wepp/results/")
        }));
    });

    test("cover transform upload delegates to handler", async () => {
        const fileInput = document.querySelector('[data-wepp-action="upload-cover-transform"]');
        const file = new File(["hello"], "cover.csv", { type: "text/csv" });
        Object.defineProperty(fileInput, "files", {
            value: [file],
            configurable: true
        });

        fileInput.dispatchEvent(new Event("change", { bubbles: true }));
        await Promise.resolve();

        expect(postJsonMock).not.toHaveBeenCalledWith("tasks/upload_cover_transform");
        expect(WCHttp.requestWithSessionToken).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/tasks/upload-cover-transform",
            expect.objectContaining({ method: "POST", form: expect.any(HTMLFormElement) })
        );
    });

    test("revegetation scenario toggle shows container", () => {
        const container = document.getElementById("user_defined_cover_transform_container");
        expect(container.hidden).toBe(true);

        const select = document.getElementById("reveg_scenario");
        select.value = "user_cover_transform";
        select.dispatchEvent(new Event("change", { bubbles: true }));

        expect(container.hidden).toBe(false);
    });

    test("bootstrap triggers report immediately when prior run exists and no job is active", () => {
        const reportSpy = jest.spyOn(wepp, "report").mockImplementation(() => {});

        wepp.bootstrap({
            data: { wepp: { hasRun: true } }
        });

        expect(reportSpy).toHaveBeenCalledTimes(1);
    });

    test("bootstrap defers report while tracked WEPP job is active and resolves on 404 poll error", () => {
        const reportSpy = jest.spyOn(wepp, "report").mockImplementation(() => {});

        wepp.bootstrap({
            jobIds: { run_wepp_rq: "wepp-job" },
            data: { wepp: { hasRun: true } }
        });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(wepp, "wepp-job");
        expect(reportSpy).not.toHaveBeenCalled();

        wepp.handle_job_status_error(wepp, { status: 404, statusText: "Not Found", body: {} });

        expect(reportSpy).toHaveBeenCalledTimes(1);
    });

    test("bootstrap resolves deferred run summary when not_found arrives via response payload path", () => {
        const reportSpy = jest.spyOn(wepp, "report").mockImplementation(() => {});

        wepp.bootstrap({
            jobIds: { run_wepp_rq: "wepp-job" },
            data: { wepp: { hasRun: true } }
        });

        expect(reportSpy).not.toHaveBeenCalled();

        wepp.handle_job_status_response(wepp, { status: "not_found" });

        expect(reportSpy).toHaveBeenCalledTimes(1);
    });

    test("bootstrap keeps prep-only completion from loading run summary", () => {
        const reportSpy = jest.spyOn(wepp, "report").mockImplementation(() => {});

        wepp.bootstrap({
            jobIds: { prep_wepp_watershed_rq: "wepp-prep-job" },
            data: { wepp: { hasRun: true } }
        });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(wepp, "wepp-prep-job");
        expect(reportSpy).not.toHaveBeenCalled();

        wepp.handle_job_status_response(wepp, { status: "finished" });
        expect(reportSpy).not.toHaveBeenCalled();

        wepp.handle_job_status_error(wepp, { status: 404, statusText: "Not Found", body: {} });
        expect(reportSpy).not.toHaveBeenCalled();
    });

    test("bootstrap keeps prep-only first terminal 404 from loading run summary", () => {
        const reportSpy = jest.spyOn(wepp, "report").mockImplementation(() => {});

        wepp.bootstrap({
            jobIds: { prep_wepp_watershed_rq: "wepp-prep-job" },
            data: { wepp: { hasRun: true } }
        });

        expect(reportSpy).not.toHaveBeenCalled();

        wepp.handle_job_status_error(wepp, { status: 404, statusText: "Not Found", body: {} });

        expect(reportSpy).not.toHaveBeenCalled();
    });

    test("bootstrap preserves watershed completion event namespace", () => {
        const completed = jest.fn();
        const runCompleted = jest.fn();
        wepp.events.on("wepp:run_watershed:completed", completed);
        wepp.events.on("wepp:run:completed", runCompleted);

        wepp.bootstrap({
            jobIds: { run_wepp_watershed_rq: "wepp-watershed-job" },
            data: { wepp: { hasRun: false } }
        });

        wepp.triggerEvent("WEPP_RUN_TASK_COMPLETED", { source: "status" });

        expect(completed).toHaveBeenCalledWith(expect.objectContaining({ source: "status" }));
        expect(runCompleted).not.toHaveBeenCalled();
    });

    test("bootstrap prefers controller last-submitted hint over stale run_wepp job id", () => {
        const pollCompletionValues = [];
        const watershedCompleted = jest.fn();
        const runCompleted = jest.fn();
        wepp.events.on("wepp:run_watershed:completed", watershedCompleted);
        wepp.events.on("wepp:run:completed", runCompleted);
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });
        window.WCControllerBootstrap = {
            resolveJobId: jest.fn((ctx, key) => {
                if (key === "run_wepp_rq") {
                    return "stale-run-job";
                }
                return null;
            }),
            getControllerContext: jest.fn(() => ({
                job_id: "latest-watershed-job",
                job_key: "run_wepp_watershed_rq"
            }))
        };

        wepp.bootstrap({
            jobIds: {
                run_wepp_rq: "stale-run-job",
                run_wepp_watershed_rq: "latest-watershed-job"
            },
            data: { wepp: { hasRun: false } }
        });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(wepp, "latest-watershed-job");
        expect(pollCompletionValues).toEqual(["WEPP_RUN_TASK_COMPLETED"]);

        wepp.triggerEvent("WEPP_RUN_TASK_COMPLETED", { source: "status" });
        expect(watershedCompleted).toHaveBeenCalledWith(expect.objectContaining({ source: "status" }));
        expect(runCompleted).not.toHaveBeenCalled();
    });

    test("bootstrap fallback prefers watershed job key over stale run job key when no controller hint exists", () => {
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });
        window.WCControllerBootstrap = {
            resolveJobId: jest.fn((ctx, key) => {
                if (key === "run_wepp_watershed_rq") {
                    return "watershed-job-newer";
                }
                if (key === "run_wepp_rq") {
                    return "run-job-older";
                }
                return null;
            }),
            getControllerContext: jest.fn(() => ({}))
        };

        wepp.bootstrap({
            jobIds: {
                run_wepp_rq: "run-job-older",
                run_wepp_watershed_rq: "watershed-job-newer"
            },
            data: { wepp: { hasRun: false } }
        });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(wepp, "watershed-job-newer");
        expect(pollCompletionValues).toEqual(["WEPP_RUN_TASK_COMPLETED"]);
    });

    test("bootstrap restores prep-only completion event namespace", () => {
        const prepCompleted = jest.fn();
        const runCompleted = jest.fn();
        wepp.events.on("wepp:prep_only:completed", prepCompleted);
        wepp.events.on("wepp:run:completed", runCompleted);

        wepp.bootstrap({
            jobIds: { prep_wepp_watershed_rq: "wepp-prep-job" },
            data: { wepp: { hasRun: false } }
        });

        wepp.triggerEvent("WEPP_PREP_TASK_COMPLETED", { source: "status" });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(wepp, "wepp-prep-job");
        expect(prepCompleted).toHaveBeenCalledWith(expect.objectContaining({ source: "status" }));
        expect(runCompleted).not.toHaveBeenCalled();
    });

    test("bootstrap resolves controller job key hint for swat no-prep fallback", () => {
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });
        window.WCControllerBootstrap = {
            resolveJobId: jest.fn(() => null),
            getControllerContext: jest.fn(() => ({ job_id: "swat-job-33", job_key: "run_swat_noprep_rq" }))
        };

        wepp.bootstrap({
            data: { wepp: { hasRun: false } }
        });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(wepp, "swat-job-33");
        expect(pollCompletionValues).toEqual(["SWAT_RUN_TASK_COMPLETED"]);
    });
});
