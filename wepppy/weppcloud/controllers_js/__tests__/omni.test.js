/**
 * @jest-environment jsdom
 */

const createControlBaseStub = require("./helpers/control_base_stub");

describe("Omni controller", () => {
    let originalHttp;
    let requestMock;
    let getJsonMock;
    let baseInstance;
    let statusStreamMock;
    let omni;

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <form id="omni_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>
                <div class="wc-card">
                    <button id="add-omni-scenario"
                            type="button"
                            data-omni-action="add-scenario">Add scenario</button>
                    <button id="delete-omni-scenarios"
                            type="button"
                            data-omni-action="delete-selected">Delete selected scenarios</button>
                    <div id="scenario-container"></div>
                </div>
                <button id="btn_run_omni"
                        type="button"
                        data-omni-action="run-scenarios">Run</button>
            </form>
            <p id="hint_run_omni"></p>
            <form id="omni_contrasts_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>
                <div id="braille"></div>
                <select data-omni-contrast-role="control-scenario">
                    <option value="uniform_low">uniform_low</option>
                    <option value="mulch">mulch</option>
                </select>
                <select data-omni-contrast-role="contrast-scenario">
                    <option value="uniform_low">uniform_low</option>
                    <option value="mulch">mulch</option>
                </select>
                <label>
                    <input type="radio" name="omni_contrast_selection_mode" value="cumulative" checked />
                    Cumulative
                </label>
                <input type="file" name="omni_contrast_geojson" accept=".geojson,.json,.zip,.parquet,.geoparquet" />
                <button type="button" data-omni-contrast-action="run-contrasts">Run contrasts</button>
                <button type="button" data-omni-contrast-action="delete-contrasts">Delete contrasts</button>
            </form>
            <p id="hint_run_omni_contrasts"></p>
            <div id="omni-delete-modal" data-modal hidden>
                <div data-modal-dismiss></div>
                <div>
                    <ul data-omni-role="delete-list"></ul>
                    <button data-omni-action="confirm-delete">Confirm</button>
                </div>
            </div>
            <div id="omni-contrasts-delete-modal" data-modal hidden>
                <div data-modal-dismiss></div>
                <div>
                    <button data-omni-contrast-action="confirm-delete-contrasts">Confirm delete contrasts</button>
                </div>
            </div>
        `;

        await import("../dom.js");
        await import("../forms.js");
        await import("../events.js");
        await import("../http.js");

        originalHttp = { ...global.WCHttp };

        requestMock = jest.fn(() =>
            Promise.resolve({ body: { job_id: "job-321" } })
        );
        getJsonMock = jest.fn(() => Promise.resolve([]));
        global.WCHttp.request = requestMock;
        global.WCHttp.requestWithSessionToken = requestMock;
        global.WCHttp.getJson = getJsonMock;
        global.WCHttp.isHttpError = jest.fn(() => false);

        ({ base: baseInstance, statusStreamMock } = createControlBaseStub({
            pushResponseStacktrace: jest.fn(),
            pushErrorStacktrace: jest.fn(),
            set_rq_job_id: jest.fn(),
            triggerEvent: jest.fn(),
            update_command_button_state: jest.fn(),
            render_job_status: jest.fn(),
            stop_job_status_polling: jest.fn()
        }));

        global.controlBase = jest.fn(() => Object.assign({}, baseInstance));

        global.url_for_run = jest.fn((path, options) => {
            if (options && options.prefix) {
                return `${options.prefix}/runs/test/cfg/${path}`;
            }
            return path;
        });

        await import("../omni.js");
        omni = window.Omni.getInstance();
    });

    afterEach(() => {
        jest.clearAllMocks();
        Object.assign(global.WCHttp, originalHttp);
        delete window.Omni;
        delete global.controlBase;
        delete global.url_for_run;
        delete window.WCControllerBootstrap;
        document.body.innerHTML = "";
    });

    test("contrast vector upload advertises every supported format", () => {
        expect(document.querySelector("input[name='omni_contrast_geojson']").accept).toBe(
            ".geojson,.json,.zip,.parquet,.geoparquet"
        );
    });

    function addScenarioAndSelect(type) {
        const addButton = document.querySelector("[data-omni-action='add-scenario']");
        addButton.dispatchEvent(new window.MouseEvent("click", { bubbles: true }));
        const select = document.querySelector("[data-omni-role='scenario-select']");
        select.value = type;
        select.dispatchEvent(new window.Event("change", { bubbles: true }));
        return select.closest("[data-omni-scenario-item='true']");
    }

    test("run_omni_scenarios posts FormData and emits completion event", async () => {
        const runCompleted = jest.fn();
        omni.events.on("omni:run:completed", runCompleted);
        let pollCompletionEvent = null;
        baseInstance.set_rq_job_id.mockImplementation((self, jobId) => {
            pollCompletionEvent = self.poll_completion_event;
            return jobId;
        });

        addScenarioAndSelect("uniform_low");

        omni.run_omni_scenarios();
        expect(requestMock).toHaveBeenCalledTimes(1);

        await requestMock.mock.results[0].value;

        const requestArgs = requestMock.mock.calls[0];
        expect(requestArgs[0]).toBe("/rq-engine/api/runs/test/cfg/run-omni");
        const options = requestArgs[1];
        expect(options.method).toBe("POST");
        expect(options.body instanceof FormData).toBe(true);

        const entries = Array.from(options.body.entries());
        const scenariosEntry = entries.find(([name]) => name === "scenarios");
        expect(scenariosEntry).toBeDefined();
        const parsed = JSON.parse(scenariosEntry[1]);
        expect(parsed).toEqual([{ type: "uniform_low" }]);

        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(omni, "job-321");
        expect(pollCompletionEvent).toBe("OMNI_SCENARIO_RUN_TASK_COMPLETED");
        expect(runCompleted).toHaveBeenCalledWith({
            job_id: "job-321",
            scenarios: [{ type: "uniform_low" }]
        });
        const hint = document.getElementById("hint_run_omni");
        expect(hint.innerHTML).toContain("job-321");
    });

    test("run_omni_scenarios handles message-only responses without undefined job id", async () => {
        requestMock.mockResolvedValueOnce({
            body: { message: "Set omni inputs for batch processing" }
        });

        addScenarioAndSelect("uniform_low");

        omni.run_omni_scenarios();
        await requestMock.mock.results[0].value;

        const statusElement = document.getElementById("status");
        expect(statusElement.textContent).toContain("Set omni inputs for batch processing");
        expect(statusElement.textContent).not.toContain("undefined");
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(omni, null);
    });

    test("load_scenarios_from_backend hydrates scenario controls", async () => {
        getJsonMock.mockResolvedValueOnce([
            { type: "thinning", canopy_cover: "40%", ground_cover: "93%" }
        ]);

        await omni.load_scenarios_from_backend();

        expect(global.url_for_run).toHaveBeenCalledWith("api/omni/get_scenarios");
        expect(getJsonMock).toHaveBeenCalledWith("api/omni/get_scenarios");

        const select = document.querySelector("[data-omni-role='scenario-select']");
        expect(select.value).toBe("thinning");

        const canopySelect = document.querySelector("[data-omni-field='canopy_cover']");
        const groundSelect = document.querySelector("[data-omni-field='ground_cover']");
        expect(canopySelect.value).toBe("40%");
        expect(groundSelect.value).toBe("93%");
    });

    test.each(["sbs_map", 8])("saved SBS map (%s) survives reload and submission with canonical filename", async (type) => {
        const saved = { type, sbs_file_path: "/run/omni/_limbo/03/severity.tif" };
        getJsonMock.mockResolvedValueOnce([saved]);
        await omni.load_scenarios_from_backend();
        expect(document.querySelector(".wc-field--display .wc-field__label").textContent).toBe("Current SBS map");
        expect(document.querySelector(".wc-text-display code").textContent).toBe("severity.tif");
        expect(document.querySelector("input[type=file]").files).toHaveLength(0);
        expect(omni.serializeScenarios().scenarios).toEqual([{ ...saved, type: "sbs_map" }]);
    });

    test("SBS uploads use submitted list index after blank rows", async () => {
        getJsonMock.mockResolvedValueOnce([{ type: "" }, { type: "sbs_map" }]);
        await omni.load_scenarios_from_backend();
        const file = new File(["raster"], "new.tif", { type: "image/tiff" });
        Object.defineProperty(document.querySelector("input[type=file]"), "files", { value: [file] });
        const payload = omni.serializeScenarios();
        expect(payload.formData.get("scenarios[0][sbs_file]").name).toBe("new.tif");
        expect(payload.formData.has("scenarios[1][sbs_file]")).toBe(false);
    });

    test("SBS removal, type changes and pending replacement preserve row ownership", async () => {
        const saved = [
            { type: "sbs_map", sbs_file_path: "/run/omni/_limbo/00/first.tif" },
            { type: "sbs_map", sbs_file_path: "/run/omni/_limbo/01/second.tif" }
        ];
        getJsonMock.mockResolvedValueOnce(saved);
        await omni.load_scenarios_from_backend();
        document.querySelector("[data-omni-action=remove-scenario]").click();
        expect(omni.serializeScenarios().scenarios).toEqual([saved[1]]);
        const input = document.querySelector("input[type=file]");
        Object.defineProperty(input, "files", { configurable: true, value: [new File(["bad"], "bad.zip")] });
        expect(() => omni.serializeScenarios()).toThrow("SBS maps must");
        expect(document.querySelector(".wc-text-display code").textContent).toBe("second.tif");
        Object.defineProperty(input, "files", { value: [new File(["raster"], "replacement.tif")] });
        expect(omni.serializeScenarios().scenarios).toEqual([{ type: "sbs_map", sbs_file: "replacement.tif" }]);
        expect(document.querySelector(".wc-text-display code").textContent).toBe("second.tif");
        const select = document.querySelector("[data-omni-role=scenario-select]");
        select.value = "uniform_low";
        select.dispatchEvent(new Event("change", { bubbles: true }));
        expect(omni.serializeScenarios().scenarios).toEqual([{ type: "uniform_low" }]);
        select.value = "sbs_map";
        select.dispatchEvent(new Event("change", { bubbles: true }));
        expect(omni.serializeScenarios().scenarios).toEqual([{ type: "sbs_map" }]);
        expect(document.querySelector(".wc-text-display").textContent).toBe("No map uploaded.");
    });

    test("SBS postcommit error reconciles accepted filename without clearing error", async () => {
        const old = { type: "sbs_map", sbs_file_path: "/run/omni/_limbo/00/old.tif" };
        getJsonMock.mockResolvedValueOnce([old]);
        await omni.load_scenarios_from_backend();
        const accepted = { type: "sbs_map", sbs_file_path: "/run/omni/_limbo/new/new.tif" };
        getJsonMock.mockResolvedValueOnce([accepted]);
        requestMock.mockRejectedValueOnce(new Error("Queue unavailable"));
        omni.run_omni_scenarios();
        await new Promise(resolve => setTimeout(resolve, 0));
        expect(document.querySelector(".wc-text-display code").textContent).toBe("new.tif");
        expect(document.querySelector("#omni_form #status").textContent).toContain("Queue unavailable");
    });

    test("Agriculture sorts catalog descriptions and preserves initial and saved treatment keys", async () => {
        const container = document.getElementById("scenario-container");
        container.dataset.agricultureOptions = JSON.stringify({
            82: "Winter wheat",
            212: "Annual mix",
            240: "Custom blend"
        });
        const item = addScenarioAndSelect("agriculture");
        const field = item.querySelector("[data-omni-field='treatment_key']");
        expect(Array.from(field.options, option => [option.textContent, option.value])).toEqual([
            ["Annual mix", "212"], ["Custom blend", "240"], ["Winter wheat", "82"]
        ]);
        expect(field.value).toBe("82");

        const saved = {type: "agriculture", treatment_key: "240"};
        getJsonMock.mockResolvedValueOnce([saved]);
        await omni.load_scenarios_from_backend();
        expect(container.querySelector("[data-omni-field='treatment_key']").value).toBe("240");
        expect(omni.serializeScenarios().scenarios).toEqual([saved]);
    });

    test("new thinning rows preserve defaults with expanded canopy choices", () => {
        const item = addScenarioAndSelect("thinning");
        const canopy = item.querySelector("[data-omni-field='canopy_cover']");
        expect(Array.from(canopy.options, option => option.value)).toEqual(["30%", "40%", "50%", "60%", "65%", "70%"]);
        expect(canopy.value).toBe("40%");
        expect(item.querySelector("[data-omni-field='ground_cover']").value).toBe("93%");
    });

    test.each(["30%", "40%", "50%", "60%", "65%", "70%"])("thinning %s survives hydration and serialization", async canopy => {
        getJsonMock.mockResolvedValueOnce([
            { type: "thinning", canopy_cover: canopy, ground_cover: "85%" }
        ]);
        await omni.load_scenarios_from_backend();
        expect(document.querySelector("[data-omni-field='canopy_cover']").value).toBe(canopy);
        expect(omni.serializeScenarios().scenarios).toEqual([
            { type: "thinning", canopy_cover: canopy, ground_cover: "85%" }
        ]);
    });

    test("scenario filters render only for mulch/thinning/prescribed_fire and start collapsed", () => {
        const uniformItem = addScenarioAndSelect("uniform_low");
        expect(uniformItem.querySelector("[data-omni-role='scenario-filters']")).toBeNull();
        expect(uniformItem.querySelector("[data-omni-scenario-filters]")).not.toBeNull();

        const thinningItem = addScenarioAndSelect("thinning");
        const controlsHost = thinningItem.querySelector("[data-omni-scenario-controls]");
        const filtersHost = thinningItem.querySelector("[data-omni-scenario-filters]");
        const filters = thinningItem.querySelector("[data-omni-role='scenario-filters']");
        expect(filters).not.toBeNull();
        expect(filters.open).toBe(false);
        expect(controlsHost.querySelector("[data-omni-role='scenario-filters']")).toBeNull();
        expect(filtersHost.querySelector("[data-omni-role='scenario-filters']")).toBe(filters);
        expect(thinningItem.querySelector("[data-omni-field='filter_hill_min_slope_pct']")).not.toBeNull();
        expect(thinningItem.querySelector("[data-omni-field='filter_hill_max_slope_pct']")).not.toBeNull();
        expect(thinningItem.querySelector("[data-omni-field='filter_burn_severities']")).not.toBeNull();
    });

    test("serializeScenarios normalizes per-scenario filter fields", () => {
        const item = addScenarioAndSelect("mulch");
        item.querySelector("[data-omni-field='ground_cover_increase']").value = "60%";
        item.querySelector("[data-omni-field='base_scenario']").value = "uniform_low";
        item.querySelector("[data-omni-field='filter_hill_min_slope_pct']").value = "10";
        item.querySelector("[data-omni-field='filter_hill_max_slope_pct']").value = "25";
        item.querySelector("[data-omni-field='filter_burn_severities']").value = "3, 1, 3";

        const payload = omni.serializeScenarios();
        expect(payload.scenarios).toEqual([
            {
                type: "mulch",
                ground_cover_increase: "60%",
                base_scenario: "uniform_low",
                filter_hill_min_slope_pct: 10,
                filter_hill_max_slope_pct: 25,
                filter_burn_severities: [1, 3]
            }
        ]);
    });

    test("filtered scenarios produce distinct contrast options", async () => {
        getJsonMock.mockResolvedValueOnce([
            {
                type: "mulch",
                ground_cover_increase: "60%",
                base_scenario: "uniform_low",
                filter_hill_min_slope_pct: 0.1
            },
            {
                type: "mulch",
                ground_cover_increase: "60%",
                base_scenario: "uniform_low",
                filter_hill_min_slope_pct: 20
            }
        ]);

        await omni.load_scenarios_from_backend();

        const contrastOptions = Array.from(
            document.querySelector("[data-omni-contrast-role='contrast-scenario']").querySelectorAll("option")
        ).map((option) => option.value);
        const mulchOptions = contrastOptions.filter((value) => value.startsWith("mulch_60_uniform_low"));

        expect(new Set(mulchOptions).size).toBe(2);
        expect(mulchOptions).toContain("mulch_60_uniform_low__filters_smin10");
        expect(mulchOptions).toContain("mulch_60_uniform_low__filters_smin20");
    });

    test("run_omni_scenarios validates SBS uploads before posting", async () => {
        addScenarioAndSelect("sbs_map");

        const fileInput = document.querySelector("input[data-omni-role='scenario-file']");
        const badFile = new window.File(["123"], "bad.txt", { type: "text/plain" });
        Object.defineProperty(fileInput, "files", {
            value: [badFile],
            writable: false
        });

        omni.run_omni_scenarios();

        expect(requestMock).not.toHaveBeenCalled();

        const statusElement = document.getElementById("status");
        expect(statusElement.textContent).toContain("SBS maps must be");
    });

    test("saved SBS deletion targets accepted map while replacement is pending", async () => {
        getJsonMock.mockResolvedValueOnce([{ type: "sbs_map", sbs_file_path: "/run/omni/_limbo/00/old.tif" }]);
        await omni.load_scenarios_from_backend();
        Object.defineProperty(document.querySelector("input[type=file]"), "files", { value: [new File(["raster"], "new.tif")] });
        document.querySelector("input[type=file]").dispatchEvent(new Event("change", { bubbles: true }));
        const acceptedName = "sbs_map_" + btoa("old.tif").replace(/=+$/, "");
        requestMock.mockResolvedValueOnce({ body: { Content: { removed: [acceptedName], missing: [] } } });
        const checkbox = document.querySelector("[data-omni-role=scenario-select-toggle]");
        checkbox.checked = true;
        checkbox.dispatchEvent(new Event("change", { bubbles: true }));
        document.querySelector("[data-omni-action=delete-selected]").click();
        document.querySelector("[data-omni-action=confirm-delete]").click();
        expect(requestMock).toHaveBeenCalledWith("api/omni/delete_scenarios", expect.objectContaining({
            json: { scenario_names: ["sbs_map_" + btoa("old.tif").replace(/=+$/, "")] }
        }));
        await new Promise(resolve => setTimeout(resolve, 0));
        expect(document.querySelectorAll("[data-omni-scenario-item=true]")).toHaveLength(0);
    });

    test("delete selected scenarios posts delete request and prunes DOM", async () => {
        addScenarioAndSelect("uniform_low");
        const selectToggle = document.querySelector("[data-omni-role='scenario-select-toggle']");
        selectToggle.checked = true;
        selectToggle.dispatchEvent(new window.Event("change", { bubbles: true }));

        requestMock.mockResolvedValueOnce({
            body: { Content: { removed: ["uniform_low"], missing: [] } }
        });

        const deleteButton = document.querySelector("[data-omni-action='delete-selected']");
        deleteButton.dispatchEvent(new window.MouseEvent("click", { bubbles: true }));

        const confirmButton = document.querySelector("[data-omni-action='confirm-delete']");
        confirmButton.dispatchEvent(new window.MouseEvent("click", { bubbles: true }));

        await requestMock.mock.results[0].value;

        expect(requestMock).toHaveBeenCalledWith(
            "api/omni/delete_scenarios",
            expect.objectContaining({
                method: "POST",
                json: { scenario_names: ["uniform_low"] }
            })
        );

        const remaining = document.querySelectorAll("[data-omni-scenario-item='true']");
        expect(remaining).toHaveLength(0);
    });

    test("run_omni_contrasts handles message-only responses without undefined job id", async () => {
        addScenarioAndSelect("uniform_low");
        addScenarioAndSelect("mulch");

        const controlSelect = document.querySelector("[data-omni-contrast-role='control-scenario']");
        const contrastSelect = document.querySelector("[data-omni-contrast-role='contrast-scenario']");
        controlSelect.innerHTML = `
            <option value="uniform_low">uniform_low</option>
            <option value="mulch">mulch</option>
        `;
        contrastSelect.innerHTML = `
            <option value="uniform_low">uniform_low</option>
            <option value="mulch">mulch</option>
        `;
        controlSelect.value = "uniform_low";
        contrastSelect.value = "mulch";
        controlSelect.dispatchEvent(new window.Event("change", { bubbles: true }));
        contrastSelect.dispatchEvent(new window.Event("change", { bubbles: true }));

        requestMock.mockResolvedValueOnce({
            body: { message: "Set omni inputs for batch processing" }
        });

        omni.run_omni_contrasts();
        expect(requestMock).toHaveBeenCalled();
        await requestMock.mock.results[0].value;

        const statusElement = document.querySelector("#omni_contrasts_form #status");
        expect(statusElement.textContent).toContain("Set omni inputs for batch processing");
        expect(statusElement.textContent).not.toContain("undefined");
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(omni.contrastController, null);
    });

    test("delete contrasts submits job and updates hint/status", async () => {
        const hint = document.getElementById("hint_run_omni_contrasts");
        const statusElement = document.querySelector("#omni_contrasts_form #status");
        let pollCompletionEvent = null;
        baseInstance.set_rq_job_id.mockImplementation((self, jobId) => {
            pollCompletionEvent = self.poll_completion_event;
            return jobId;
        });

        requestMock.mockResolvedValueOnce({
            body: { message: "Delete contrasts job submitted.", result: { job_id: "job-456" } }
        });

        const deleteButton = document.querySelector("[data-omni-contrast-action='delete-contrasts']");
        deleteButton.dispatchEvent(new window.MouseEvent("click", { bubbles: true }));

        const confirmButton = document.querySelector("[data-omni-contrast-action='confirm-delete-contrasts']");
        confirmButton.dispatchEvent(new window.MouseEvent("click", { bubbles: true }));

        await requestMock.mock.results[0].value;

        expect(requestMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/delete-omni-contrasts",
            expect.objectContaining({
                method: "POST",
                form: document.getElementById("omni_contrasts_form")
            })
        );
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(omni.contrastController, "job-456");
        expect(pollCompletionEvent).toBe("OMNI_CONTRAST_DELETE_TASK_COMPLETED");
        expect(hint.innerHTML).toContain("job-456");
        expect(statusElement.textContent).toContain("job-456");
    });

    test("completion trigger is idempotent", () => {
        const runCompleted = jest.fn();
        omni.events.on("omni:run:completed", runCompleted);
        omni.report_scenarios = jest.fn();

        omni.triggerEvent("OMNI_SCENARIO_RUN_TASK_COMPLETED", { source: "status" });
        omni.triggerEvent("OMNI_SCENARIO_RUN_TASK_COMPLETED", { source: "status" });

        expect(omni.report_scenarios).toHaveBeenCalledTimes(1);
        expect(baseInstance.disconnect_status_stream).toHaveBeenCalledTimes(1);
        expect(runCompleted).toHaveBeenCalledTimes(1);
    });

    test("poll failure pushes stacktrace and emits job error", async () => {
        getJsonMock.mockResolvedValueOnce({ exc_info: "trace line" });
        omni.rq_job_id = "job-123";

        omni.handle_job_status_response(omni, { status: "failed" });
        await Promise.resolve();
        await Promise.resolve();
        await Promise.resolve();

        expect(getJsonMock).toHaveBeenCalledWith("/rq-engine/api/jobinfo/job-123", { params: undefined });
        expect(baseInstance.pushResponseStacktrace).toHaveBeenCalledWith(
            omni,
            expect.objectContaining({
                error: expect.objectContaining({ message: expect.stringContaining("failed") }),
                stacktrace: expect.any(Array)
            })
        );
        const jobErrorCalls = baseInstance.triggerEvent.mock.calls.filter((call) => call[0] === "job:error");
        expect(jobErrorCalls).toHaveLength(1);
        expect(jobErrorCalls[0][1]).toEqual(expect.objectContaining({ job_id: "job-123", status: "failed", source: "poll" }));
    });

    test("bootstrap wires poll completion before set_rq_job_id", () => {
        window.WCControllerBootstrap = {
            resolveJobId: jest.fn(() => "job-999")
        };
        const pollCompletionEvents = new Map();
        omni._completion_seen = true;
        baseInstance.set_rq_job_id.mockImplementation((self, jobId) => {
            pollCompletionEvents.set(self, self.poll_completion_event);
            return jobId;
        });

        omni.bootstrap({});

        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(omni, "job-999");
        expect(pollCompletionEvents.get(omni)).toBe("OMNI_SCENARIO_RUN_TASK_COMPLETED");
        expect(omni._completion_seen).toBe(false);
    });
});
