/**
 * @jest-environment jsdom
 */

describe("Climate controller", () => {
    const BrowserFormData = window.FormData;
    let controlBaseInstance;
    let postJsonMock;
    let requestMock;
    let climate;
    let formDataMock;

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <div id="climate_status_panel" data-status-panel><div data-status-log></div></div>
            <div id="climate_stacktrace_panel"></div>
            <form id="climate_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>
                <script id="climate_catalog_data" type="application/json">
                    [
                        {
                            "catalog_id": "dataset_a",
                            "label": "Dataset A",
                            "group": "default",
                            "climate_mode": 5,
                            "help_text": "Dataset A help",
                            "inputs": ["stochastic_years", "spatial_mode"],
                            "station_modes": [-1, 0, 1],
                            "spatial_modes": [0, 1],
                            "rap_compatible": false
                        },
                        {
                            "catalog_id": "dataset_b",
                            "label": "Dataset B",
                            "group": "default",
                            "climate_mode": 3,
                            "description": "Dataset B description",
                            "inputs": ["stochastic_years", "maca_projection"],
                            "station_modes": [-1, 0, 1],
                            "spatial_modes": [0],
                            "rap_compatible": true
                        },
                        {
                            "catalog_id": "user_defined_cli",
                            "label": "User Defined",
                            "group": "User-Defined",
                            "climate_mode": 12,
                            "inputs": ["upload"],
                            "station_modes": [4],
                            "spatial_modes": [0, 1],
                            "rap_compatible": false
                        }
                    ]
                </script>
                <input type="hidden" id="climate_catalog_id" name="climate_catalog_id" value="dataset_a" data-climate-field="catalog-id">
                <input type="hidden" id="climate_mode" name="climate_mode" value="5" data-climate-field="mode">
                <input type="number" id="cligen_seed" name="cligen_seed" value="" min="0" max="99999" step="1">

                <div id="climate_dataset_section" data-climate-element="dataset">
                    <label class="wc-choice">
                        <input type="radio" name="climate_dataset_choice" value="dataset_a" data-climate-action="dataset" checked>
                        <span>Dataset A</span>
                    </label>
                    <label class="wc-choice">
                        <input type="radio" name="climate_dataset_choice" value="dataset_b" data-climate-action="dataset">
                        <span>Dataset B</span>
                    </label>
                    <label class="wc-choice">
                        <input type="radio" name="climate_dataset_choice" value="user_defined_cli" data-climate-action="dataset">
                        <span>User Defined</span>
                    </label>
                </div>

                <div id="climate_dataset_message" data-climate-group-message="default"></div>

                <div id="climate_userdefined" data-climate-section="upload"></div>
                <div id="climate_cligen" data-climate-section="cligen"></div>

                <div id="section_stochastic" data-climate-section="stochastic_years"></div>
                <div id="section_spatial" data-climate-section="spatial_mode"></div>
                <div id="section_maca" data-climate-section="maca_projection" hidden>
                    <select name="maca_projection" id="maca_projection">
                        <option value="GFDL-ESM2G/RCP8.5">Default</option>
                        <option value="CCSM4/RCP4.5">CCSM4 RCP4.5</option>
                    </select>
                </div>

                <div id="precip_scalar" data-precip-section="1" hidden></div>
                <div id="precip_monthly" data-precip-section="2" hidden></div>
                <div id="precip_reference" data-precip-section="3" hidden></div>

                <label class="wc-choice">
                    <input type="radio" name="precip_scaling_mode" value="0" data-climate-action="precip-mode" checked>
                    <span>None</span>
                </label>
                <label class="wc-choice">
                    <input type="radio" name="precip_scaling_mode" value="2" data-climate-action="precip-mode">
                    <span>Monthly</span>
                </label>

                <label class="wc-choice">
                    <input type="radio" name="climatestation_mode" value="-1" data-climate-action="station-mode" checked>
                    <span>Auto</span>
                </label>
                <label class="wc-choice">
                    <input type="radio" name="climatestation_mode" value="0" data-climate-action="station-mode">
                    <span>Distance ranking</span>
                </label>
                <label class="wc-choice">
                    <input type="radio" name="climatestation_mode" value="1" data-climate-action="station-mode">
                    <span>Heuristic</span>
                </label>

                <label class="wc-choice">
                    <input type="radio" name="climate_spatialmode" value="0" data-climate-action="spatial-mode" checked>
                    <span class="wc-choice__label">Single climate</span>
                </label>
                <label class="wc-choice">
                    <input type="radio" name="climate_spatialmode" value="1" data-climate-action="spatial-mode">
                    <span class="wc-choice__label">Multiple climates</span>
                </label>

                <label class="wc-choice">
                    <input type="radio" name="climate_spatialmode" value="2" data-climate-action="spatial-mode" disabled>
                    <span class="wc-choice__label">Multiple climates (Interpolated)</span>
                </label>
                <div id="climate_spatialmode_availability" hidden></div>

                <label class="wc-choice">
                    <input type="radio" name="climate_build_mode" value="0" data-climate-action="build-mode" checked>
                    <span>CLIGEN</span>
                </label>
                <label class="wc-choice">
                    <input type="radio" name="climate_build_mode" value="1" data-climate-action="build-mode">
                    <span>User</span>
                </label>

                <input id="checkbox_use_gridmet_wind_when_applicable" type="checkbox" data-climate-action="gridmet-wind">
                <section id="climate_dewpoint_section">
                    <input id="checkbox_clip_dewpoint_to_tmin" type="checkbox" checked data-climate-action="clip-dewpoint-to-tmin">
                </section>
                <input id="checkbox_adjust_mx_pt5" type="checkbox" data-climate-action="adjust-mx-pt5">
                <input id="checkbox_silent_pass_observed_quality_guard" type="checkbox" data-climate-action="silent-pass-observed-quality-guard">
                <input id="observed_start_year" name="observed_start_year" type="text" value="">
                <input id="observed_end_year" name="observed_end_year" type="text" value="">
                <input id="future_start_year" name="future_start_year" type="text" value="">
                <input id="future_end_year" name="future_end_year" type="text" value="">

                <select id="climate_station_selection" name="climate_station_selection" data-climate-action="station-select">
                    <option value="STA-1">Station 1</option>
                </select>

                <section id="climate_reference_section"><select id="multiple_scaling_reference_location" name="multiple_scaling_reference_location"><option value="climate_file_location">Climate File Location</option></select></section>
                <div id="climate_monthlies"></div>
                <button id="btn_upload_cli" type="button" data-climate-action="upload-cli">Upload</button>
                <button id="btn_build_climate" type="button" data-climate-action="build">Build</button>
                <div id="hint_upload_cli"></div>
                <div id="hint_build_climate"></div>
                <input id="input_upload_cli" name="input_upload_cli" type="file">
                <div data-climate-current-cli><code>previous.cli</code></div>
            </form>
        `;

        await import("../control_base.js");
        const realBase = window.controlBase();
        const createControlBaseStub = require("./helpers/control_base_stub");
        ({ base: controlBaseInstance } = createControlBaseStub({
            triggerEvent: jest.fn(),
            pushResponseStacktrace: jest.fn(),
            pushErrorStacktrace: jest.fn(),
            set_rq_job_id: jest.fn(),
            stop_job_status_polling: jest.fn(),
            render_job_status: jest.fn(),
            update_command_button_state: jest.fn(),
            connect_status_stream: jest.fn(),
            disconnect_status_stream: jest.fn(),
            reset_status_spinner: jest.fn(),
            clear_task_panels: realBase.clear_task_panels,
            clear_stacktrace_backfill: jest.fn(),
            reset_panel_state: jest.fn(realBase.reset_panel_state)
        }));

        global.controlBase = jest.fn(() => Object.assign({}, controlBaseInstance));

        postJsonMock = jest.fn((url) => {
            if (url === "/rq-engine/api/runs/test/cfg/build-climate") {
                return Promise.resolve({ body: { job_id: "job-123" } });
            }
            return Promise.resolve({ body: {} });
        });

        requestMock = jest.fn((url, options) => {
            if (url === "/rq-engine/api/runs/test/cfg/tasks/upload-cli/") {
                return Promise.resolve({ body: { job_id: "job-456" } });
            }
            if (url === "view/closest_stations/") {
                return Promise.resolve({ body: "<option value='STA-1'>Station 1</option>" });
            }
            if (url === "view/heuristic_stations/") {
                return Promise.resolve({ body: "<option value='STA-2'>Station 2</option>" });
            }
            if (url === "view/climate_monthlies/") {
                return Promise.resolve({ body: "<div>Monthlies</div>" });
            }
            if (url === "report/climate/") {
                return Promise.resolve({ body: "<div>Report</div>" });
            }
            return Promise.resolve({ body: "" });
        });

        formDataMock = jest.fn();
        global.FormData = jest.fn(function MockFormData(form) {
            this.form = form;
            this.append = formDataMock;
        });

        await import("../dom.js");
        await import("../events.js");
        await import("../forms.js");

        global.WCHttp = {
            request: requestMock,
            requestWithSessionToken: requestMock,
            postJson: postJsonMock,
            postJsonWithSessionToken: postJsonMock,
            getJson: jest.fn(),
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

        global.url_for_run = (path, options) => {
            if (options && options.prefix) {
                return `${options.prefix}/runs/test/cfg/${path}`;
            }
            return path;
        };
        window.runid = "test-run";
        window.Node = window.Node || Element;

        await import("../climate.js");
        await new Promise((resolve) => setTimeout(resolve, 0));
        climate = window.Climate.getInstance();
    });

    afterEach(() => {
        jest.clearAllMocks();
        delete window.runid;
        delete window.runContext;
        delete global.WCHttp;
        delete global.controlBase;
        delete global.StatusStream;
        delete global.Project;
        delete global.url_for_run;
        delete global.FormData;
        if (global.WCDom) {
            delete global.WCDom;
        }
        if (global.WCForms) {
            delete global.WCForms;
        }
        if (global.WCEvents) {
            delete global.WCEvents;
        }
        delete window.Climate;
    });

    test("dataset change posts catalog mode and updates message", async () => {
        const handler = jest.fn();
        climate.events.on("climate:dataset:changed", handler);

        const datasetRadios = document.querySelectorAll('input[name="climate_dataset_choice"]');
        datasetRadios[1].checked = true;
        datasetRadios[1].dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_climate_mode/",
            expect.objectContaining({ catalog_id: "dataset_b", mode: 3 }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(handler).toHaveBeenCalledWith(expect.objectContaining({ catalogId: "dataset_b" }));
        expect(document.getElementById("climate_dataset_message").textContent).toContain("Dataset B description");
    });

    test("spatial hint lists only unavailable choices and uses the current radio labels", () => {
        const hint = document.getElementById("climate_spatialmode_availability");
        expect(hint.hidden).toBe(false);
        expect(hint.textContent).toBe("“Multiple climates (Interpolated)” is unavailable with Dataset A in this project.");
        climate.updateSpatialModes({
            catalog_id: "observed_prism_800m", label: "PRISM <test>", spatial_modes: [0, 1, 2],
            disabled_spatial_modes: [1, 2]
        });
        expect(hint.textContent).toBe("“Multiple climates” and “Multiple climates (nearest PRISM cell)” are unavailable with PRISM <test> in this project.");
        expect(hint.querySelector("test")).toBeNull();
    });

    test("read-only state alone does not imply a dataset restriction", () => {
        const hint = document.getElementById("climate_spatialmode_availability");
        const dataset = { label: "Observed GRIDMET", spatial_modes: [0, 1, 2] };
        window.readonly = true;
        try {
            climate.updateSpatialModes(dataset);
            expect(hint.hidden).toBe(true);
            expect(climate.spatialModeRadios.every(radio => radio.disabled)).toBe(true);
        } finally {
            delete window.readonly;
        }
        climate.updateSpatialModes({ ...dataset, current_selection_disabled: true });
        expect(climate.spatialModeRadios.every(radio => radio.disabled)).toBe(true);
        expect(hint.hidden).toBe(false);
        expect(hint.textContent).toContain("Observed GRIDMET");
    });

    test("a saved unavailable mode stays checked and disabled on load", () => {
        const saved = document.querySelector('input[name="climate_spatialmode"][value="2"]');
        saved.defaultChecked = true;
        saved.checked = true;
        climate.updateSpatialModes({
            label: "Vanilla CLIGEN", spatial_modes: [0, 1, 2], disabled_spatial_modes: [2]
        }, { initial: true });
        expect(saved.disabled).toBe(true);
        expect(saved.checked).toBe(true);
        expect(document.getElementById("climate_spatialmode_availability").textContent).toContain("Vanilla CLIGEN");
        expect(postJsonMock).not.toHaveBeenCalled();
    });

    test.each([
        ["observed_daymet", 9, "Interpolated"],
        ["observed_gridmet", 11, "Interpolated"],
        ["observed_prism_800m", 16, "nearest PRISM cell"]
    ])("switching to %s enables interpolated submission and switching back resets it", async (catalogId, mode, expectedLabel) => {
        climate.datasetMap[catalogId] = {
            catalog_id: catalogId,
            climate_mode: mode,
            spatial_modes: [0, 1, 2],
            default_spatial_mode: 0,
            station_modes: [-1, 0, 1],
            inputs: ["observed_years", "spatial_mode"]
        };
        const interpolated = document.querySelector('input[name="climate_spatialmode"][value="2"]');
        expect(interpolated.disabled).toBe(true);
        const hint = document.getElementById("climate_spatialmode_availability");
        climate.handleDatasetChange(catalogId);
        expect(hint.hidden).toBe(true);
        expect(hint.textContent).toBe("");
        expect(interpolated.disabled).toBe(false);
        expect(interpolated.closest("label").textContent).toContain(expectedLabel);
        interpolated.checked = true;
        interpolated.dispatchEvent(new Event("change", { bubbles: true }));
        await Promise.resolve();
        await Promise.resolve();
        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_climate_spatialmode/",
            { spatialmode: 2 },
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(interpolated.checked).toBe(true);
        climate.handleDatasetChange("dataset_a");
        expect(hint.hidden).toBe(false);
        expect(hint.textContent).toContain("Multiple climates (Interpolated)");
        expect(interpolated.disabled).toBe(true);
        expect(interpolated.checked).toBe(false);
        expect(interpolated.closest("label").textContent).toContain("Interpolated");
        expect(document.querySelector('input[name="climate_spatialmode"][value="0"]').checked).toBe(true);
    });

    test("station mode change refreshes station list and emits events", async () => {
        const listLoaded = jest.fn();
        climate.events.on("climate:station:list:loaded", listLoaded);

        const heuristicRadio = document.querySelector('input[name="climatestation_mode"][value="1"]');
        heuristicRadio.checked = true;
        heuristicRadio.dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_climatestation_mode/",
            expect.objectContaining({ mode: 1 }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(requestMock).toHaveBeenCalledWith(
            "view/heuristic_stations/",
            expect.objectContaining({ params: { mode: 1 } })
        );
        expect(listLoaded).toHaveBeenCalledWith(expect.objectContaining({ mode: 1 }));
        expect(document.getElementById("climate_station_selection").innerHTML).toContain("STA-2");
    });

    test("precip mode toggles sections and emits event", () => {
        const handler = jest.fn();
        climate.events.on("climate:precip:mode", handler);

        const precipRadios = document.querySelectorAll('input[name="precip_scaling_mode"]');
        precipRadios[1].checked = true;
        precipRadios[1].dispatchEvent(new Event("change", { bubbles: true }));

        expect(document.getElementById("precip_monthly").hidden).toBe(false);
        expect(document.getElementById("precip_scalar").hidden).toBe(true);
        expect(handler).toHaveBeenCalledWith(expect.objectContaining({ mode: 2 }));
    });

    test("build enqueues job and emits lifecycle events", async () => {
        const started = jest.fn();
        const completed = jest.fn();
        climate.events.on("climate:build:started", started);
        climate.events.on("climate:build:completed", completed);
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });

        const buildButton = document.querySelector('[data-climate-action="build"]');
        buildButton.dispatchEvent(new Event("click", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/build-climate",
            expect.objectContaining({ climate_catalog_id: "dataset_a" }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(climate, "job-123");
        expect(pollCompletionValues).toEqual(["CLIMATE_BUILD_TASK_COMPLETED"]);
        expect(started).toHaveBeenCalled();
        expect(completed).toHaveBeenCalledWith(expect.objectContaining({ job_id: "job-123" }));
    });

    test("build completion is idempotent", () => {
        jest.spyOn(climate, "report").mockImplementation(() => {});

        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED");
        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED");

        expect(climate.report).toHaveBeenCalledTimes(1);
    });

    test("build refreshes observed year payload values from live DOM fields", async () => {
        const serializeSpy = jest.spyOn(window.WCForms, "serializeForm").mockReturnValue({
            climate_catalog_id: "dataset_a",
            climate_mode: "5",
            observed_start_year: "",
            observed_end_year: ""
        });

        document.getElementById("observed_start_year").value = "1980";
        document.getElementById("observed_end_year").value = "2020";

        const buildButton = document.getElementById("btn_build_climate");
        buildButton.dispatchEvent(new Event("click", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/build-climate",
            expect.objectContaining({
                observed_start_year: "1980",
                observed_end_year: "2020"
            }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );

        serializeSpy.mockRestore();
    });

    test("MACA selection becomes visible and is submitted with the build", async () => {
        expect(document.getElementById("section_maca").hidden).toBe(true);
        const radio = document.querySelector('input[value="dataset_b"]');
        radio.checked = true;
        radio.dispatchEvent(new Event("change", { bubbles: true }));
        await Promise.resolve();
        await Promise.resolve();
        expect(document.getElementById("section_maca").hidden).toBe(false);
        document.getElementById("maca_projection").value = "CCSM4/RCP4.5";
        document.getElementById("btn_build_climate").dispatchEvent(new Event("click", { bubbles: true }));
        await Promise.resolve();
        await Promise.resolve();
        expect(postJsonMock).toHaveBeenLastCalledWith(
            "/rq-engine/api/runs/test/cfg/build-climate",
            expect.objectContaining({ maca_projection: "CCSM4/RCP4.5" }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
    });

    test("build serializes explicit CLIGEN seed and preserves blank reset", async () => {
        const seedInput = document.getElementById("cligen_seed");
        seedInput.value = "24680";

        document.getElementById("btn_build_climate").dispatchEvent(
            new Event("click", { bubbles: true })
        );
        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenLastCalledWith(
            "/rq-engine/api/runs/test/cfg/build-climate",
            expect.objectContaining({ cligen_seed: "24680" }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );

        postJsonMock.mockClear();
        seedInput.value = "";
        document.getElementById("btn_build_climate").dispatchEvent(
            new Event("click", { bubbles: true })
        );
        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenLastCalledWith(
            "/rq-engine/api/runs/test/cfg/build-climate",
            expect.objectContaining({ cligen_seed: "" }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
    });

    test("poll failure pushes stacktrace and emits job error", async () => {
        global.WCHttp.getJson.mockResolvedValueOnce({ exc_info: "trace line" });
        climate.rq_job_id = "job-123";

        climate.handle_job_status_response(climate, { status: "failed" });
        await Promise.resolve();
        await Promise.resolve();
        await Promise.resolve();

        expect(global.WCHttp.getJson).toHaveBeenCalledWith("/rq-engine/api/jobinfo/job-123", { params: undefined });
        expect(controlBaseInstance.pushResponseStacktrace).toHaveBeenCalledWith(
            climate,
            expect.objectContaining({
                error: expect.objectContaining({ message: expect.stringContaining("failed") }),
                stacktrace: expect.any(Array)
            })
        );
        const jobErrorCalls = controlBaseInstance.triggerEvent.mock.calls.filter((call) => call[0] === "job:error");
        expect(jobErrorCalls).toHaveLength(1);
        expect(jobErrorCalls[0][1]).toEqual(expect.objectContaining({ job_id: "job-123", status: "failed", source: "poll" }));
    });

    test("only a Multiple user-defined upload submits its reference", () => {
        const form = document.querySelector("#climate_form");
        const field = "multiple_scaling_reference_location";
        climate.applyDataset("user_defined_cli");
        climate.setSpatialMode(1, { silent: true });
        expect(new BrowserFormData(form).get(field)).toBe("climate_file_location");
        climate.setSpatialMode(0, { silent: true });
        expect(new BrowserFormData(form).has(field)).toBe(false);
        climate.applyDataset("dataset_a");
        expect(new BrowserFormData(form).has(field)).toBe(false);
    });

    test("upload posts FormData and emits completion event", async () => {
        const uploadHandler = jest.fn();
        climate.events.on("climate:upload:completed", uploadHandler);

        const uploadButton = document.querySelector('[data-climate-action="upload-cli"]');
        uploadButton.dispatchEvent(new Event("click", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(requestMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/tasks/upload-cli/",
            expect.objectContaining({
                method: "POST",
                body: expect.any(Object),
                form: expect.any(HTMLFormElement)
            })
        );
        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(climate, "job-456");
        expect(uploadHandler).toHaveBeenCalledWith({ job_id: "job-456" });
    });

    test("user-defined dataset hides the build button", async () => {
        const radio = document.querySelector('input[name="climate_dataset_choice"][value="user_defined_cli"]');
        radio.checked = true;
        radio.dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        const buildButton = document.getElementById("btn_build_climate");
        expect(buildButton.hidden).toBe(true);
    });

    test("Jimf dew point follows gridMET and restores the last confirmed save", async () => {
        const box = document.getElementById("checkbox_clip_dewpoint_to_tmin");
        const section = box.closest("section");
        expect(section.hidden).toBe(true);
        climate.datasetMap.grid = { catalog_id: "grid", climate_mode: 11, inputs: ["observed_years"] };
        climate.handleDatasetChange("grid");
        expect(section.hidden).toBe(false);
        box.click();
        expect(postJsonMock).toHaveBeenCalledWith("tasks/set_clip_dewpoint_to_tmin/",
            { state: false }, { form: expect.any(HTMLFormElement) });
        expect(box.disabled).toBe(true);
        climate.build();
        expect(postJsonMock.mock.calls.some(([url]) => url.endsWith("build-climate"))).toBe(false);
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(box.disabled).toBe(false);
        postJsonMock.mockRejectedValueOnce(new Error("Save failed"));
        box.click();
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(box.checked).toBe(false);
        expect(box.disabled).toBe(false);
        climate.handleDatasetChange("dataset_a");
        expect(section.hidden).toBe(true);
        climate.handleDatasetChange("grid");
        expect(box.checked).toBe(false);
    });

    test("gridmet checkbox posts JSON and emits event", async () => {
        const handler = jest.fn();
        climate.events.on("climate:gridmet:updated", handler);

        const checkbox = document.getElementById("checkbox_use_gridmet_wind_when_applicable");
        checkbox.checked = true;
        checkbox.dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_use_gridmet_wind_when_applicable/",
            expect.objectContaining({ state: true }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(handler).toHaveBeenCalledWith({ state: true });
    });

    test("mx .5 checkbox posts JSON and emits event", async () => {
        const handler = jest.fn();
        climate.events.on("climate:mxpt5:updated", handler);

        const checkbox = document.getElementById("checkbox_adjust_mx_pt5");
        checkbox.checked = true;
        checkbox.dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_adjust_mx_pt5/",
            expect.objectContaining({ state: true }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(handler).toHaveBeenCalledWith({ state: true });
    });

    test("silent-pass checkbox posts JSON and emits event", async () => {
        const handler = jest.fn();
        climate.events.on("climate:silent-pass-observed-quality-guard:updated", handler);

        const checkbox = document.getElementById("checkbox_silent_pass_observed_quality_guard");
        checkbox.checked = true;
        checkbox.dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_silent_pass_observed_quality_guard/",
            expect.objectContaining({ state: true }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
        expect(handler).toHaveBeenCalledWith({ state: true });
    });

    const savedList = "<option value='D'>Dayton</option><option value='W' selected>Walla Walla</option>";

    function stationReads() {
        return requestMock.mock.calls.map(([url]) => url).filter(url => url.endsWith("_stations/"));
    }

    function serveRankings() {
        requestMock.mockImplementation(url => Promise.resolve({
            body: url.endsWith("_stations/") ? savedList.replace("Dayton", url) : ""
        }));
    }

    test("switching methods reuses both rankings and still posts each mode", async () => {
        serveRankings();
        const loaded = jest.fn();
        climate.events.on("climate:station:list:loaded", loaded);
        for (const mode of [0, 1, 0, 1]) {
            await climate.setStationMode(mode);
            expect(climate.stationSelect.value).toBe("W");
            expect(climate.stationSelect.options[0].text).toBe(mode ? "view/heuristic_stations/" : "view/closest_stations/");
        }
        expect(stationReads()).toEqual(["view/closest_stations/", "view/heuristic_stations/"]);
        expect(postJsonMock.mock.calls.map(([, payload]) => payload.mode)).toEqual([0, 1, 0, 1]);
        expect(loaded).toHaveBeenCalledTimes(4);
        climate.refreshStationSelection();
        expect(stationReads()).toHaveLength(3);
    });

    test.each([0, 1])("simultaneous reads for mode %i share one request and completion", async mode => {
        let finish;
        const loaded = jest.fn();
        climate.events.on("climate:station:list:loaded", loaded);
        requestMock.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
        climate.setStationMode(mode, { silent: true });
        climate.refreshStationSelection();
        expect(stationReads()).toHaveLength(1);
        finish({ body: savedList });
        await Promise.resolve();
        expect(climate.stationSelect.value).toBe("W");
        expect(loaded).toHaveBeenCalledTimes(1);
    });

    test("an empty result preserves the selection and allows retry", async () => {
        const loaded = jest.fn();
        climate.events.on("climate:station:list:loaded", loaded);
        requestMock.mockResolvedValueOnce({ body: "" });
        await climate.setStationMode(0, { silent: true });
        expect(loaded).toHaveBeenCalledTimes(1);
        expect(climate.stationSelect.value).toBe("STA-1");
        await climate.setStationMode(0);
        expect(stationReads()).toHaveLength(2);
    });

    test.each([
        "<option value='W' selected>Walla Walla (saved station)</option>",
        "<option value='D'>Dayton</option><option value='W'>Walla Walla</option>",
        "<option value='D'>Dayton</option><option value='' selected disabled>Unavailable</option>"
    ])("unconfirmed rankings are retried (%s)", async body => {
        requestMock.mockImplementationOnce(() => Promise.resolve({ body }));
        await climate.setStationMode(0, { silent: true });
        await climate.setStationMode(0);
        expect(stationReads()).toHaveLength(2);
    });

    test("a failed search is reported and retried", async () => {
        requestMock.mockRejectedValueOnce(new Error("station lookup failed"));
        await climate.setStationMode(1, { silent: true });
        await Promise.resolve();
        expect(controlBaseInstance.pushResponseStacktrace).toHaveBeenCalledTimes(1);
        await climate.setStationMode(1);
        expect(stationReads()).toHaveLength(2);
    });

    test.each(["BUILD_CHANNELS_TASK_COMPLETED", "SET_OUTLET_TASK_COMPLETED",
        "BUILD_SUBCATCHMENTS_TASK_COMPLETED", "WATERSHED_ABSTRACTION_TASK_COMPLETED"
    ])("%s invalidates both rankings", async eventName => {
        serveRankings();
        await climate.setStationMode(0);
        await climate.setStationMode(1);
        document.dispatchEvent(new CustomEvent(eventName, { detail: { event: eventName } }));
        await climate.setStationMode(0);
        await climate.setStationMode(1);
        expect(stationReads()).toHaveLength(4);
    });

    test("restoring an outlet and old job results leaves the initial ranking intact", async () => {
        let finish;
        requestMock.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
        climate.setStationMode(1, { silent: true });
        window.runContext = { jobIds: { build_subcatchments_and_abstract_watershed_rq: "old" },
            controllers: { climate: { job_id: "old-climate" } } };
        const detail = { source: "poll", job_id: "old", status: { ended_at: "2010-01-01T00:00:00Z" } };
        document.dispatchEvent(new CustomEvent("SET_OUTLET_TASK_COMPLETED"));
        document.dispatchEvent(new CustomEvent("WATERSHED_ABSTRACTION_TASK_COMPLETED", { detail }));
        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED", { ...detail, job_id: "old-climate" });
        finish({ body: savedList });
        await Promise.resolve();
        expect(climate.stationSelect.value).toBe("W");
        await climate.setStationMode(1);
        expect(stationReads()).toHaveLength(1);
    });

    test("a climate build invalidates a finished list with an off-list saved station", async () => {
        requestMock.mockResolvedValueOnce({ body: savedList.replace("Walla Walla", "Off-list (saved station)") });
        await climate.setStationMode(0, { silent: true });
        await climate.setStationMode(0);
        expect(stationReads()).toHaveLength(1);
        expect(climate.stationSelect.selectedOptions[0].text).toBe("Off-list (saved station)");
        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED", { job_id: "new" });
        await climate.setStationMode(0);
        expect(stationReads()).toHaveLength(2);
    });

    test("a changed selection cannot be replaced by a cached list", async () => {
        serveRankings();
        await climate.setStationMode(0);
        climate.stationSelect.value = "D";
        await climate.setStationMode(0);
        expect(stationReads()).toHaveLength(2);
    });

    test.each(["resolve", "reject"])("an invalidated lookup cannot replace or evict its successor on %s", async result => {
        serveRankings();
        let finish;
        requestMock.mockImplementationOnce(() => new Promise((resolve, reject) => {
            finish = result === "resolve" ? () => resolve({ body: savedList.replace("Walla Walla", "stale") })
                : () => reject(new Error("old failure"));
        }));
        climate.setStationMode(1, { silent: true });
        climate.applyDataset("dataset_b", { skipStationRefresh: true });
        await climate.setStationMode(1);
        finish();
        await Promise.resolve();
        await climate.setStationMode(1);
        expect(stationReads()).toHaveLength(2);
        expect(climate.stationSelect.textContent).toContain("Walla Walla");
        expect(controlBaseInstance.pushResponseStacktrace).not.toHaveBeenCalled();
    });

    test("station edits discard old lists and defer a new ranking until the save completes", async () => {
        serveRankings();
        await climate.setStationMode(0);
        await climate.setStationMode(1);
        let finish;
        postJsonMock.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
        climate.stationSelect.value = "D";
        climate.setStation("D");
        await climate.setStationMode(0);
        expect(stationReads()).toHaveLength(2);
        requestMock.mockImplementation(url => Promise.resolve({
            body: url.endsWith("_stations/") ? "<option value='W'>Walla Walla</option><option value='D' selected>Dayton</option>" : ""
        }));
        finish({ body: {} });
        await new Promise(resolve => setTimeout(resolve, 0));
        expect(stationReads()).toHaveLength(3);
        expect(climate.stationSelect.value).toBe("D");
    });

    test("late ranking cannot replace an explicit station choice", async () => {
        let finish;
        document.querySelector('input[name="climatestation_mode"][value="0"]').checked = true;
        requestMock.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
        climate.refreshStationSelection();
        const select = document.getElementById("climate_station_selection");
        select.innerHTML = "<option value='DAYTON'>Dayton</option>";
        select.dispatchEvent(new Event("change", { bubbles: true }));
        finish({ body: "<option value='WALLA'>Walla Walla</option>" });
        await Promise.resolve();
        expect(select.value).toBe("DAYTON");
    });

    test("station selection posts update", async () => {
        requestMock.mockImplementationOnce(() => Promise.resolve({ body: "<option value='STA-1'>Station 1</option>" }));
        const stationSelect = document.getElementById("climate_station_selection");
        stationSelect.value = "STA-1";
        stationSelect.dispatchEvent(new Event("change", { bubbles: true }));

        await Promise.resolve();
        await Promise.resolve();

        expect(postJsonMock).toHaveBeenCalledWith(
            "tasks/set_climatestation/",
            expect.objectContaining({ station: "STA-1" }),
            expect.objectContaining({ form: expect.any(HTMLFormElement) })
        );
    });

    test("attaches status stream using controlBase helper", () => {
        expect(controlBaseInstance.attach_status_stream).toHaveBeenCalledWith(
            climate,
            expect.objectContaining({
                form: expect.any(HTMLFormElement),
                channel: "climate",
                autoConnect: false
            })
        );
        expect(controlBaseInstance.detach_status_stream).toHaveBeenCalled();
    });

    test.each([
        [0, "view/closest_stations/", "STA-1"],
        [1, "view/heuristic_stations/", "STA-2"]
    ])("bootstrap leaves the pending and completed %s ranking alone", async (mode, endpoint, station) => {
        const context = { data: { climate: { hasStation: true } } };
        requestMock.mockClear();
        climate.setStationMode(mode, { silent: true });
        climate.bootstrap(context);
        expect(requestMock.mock.calls.map(([url]) => url)).toEqual([endpoint]);

        await Promise.resolve();
        expect(climate.stationSelect.value).toBe(station);
        expect(requestMock.mock.calls.map(([url]) => url)).toEqual([endpoint, "view/climate_monthlies/"]);
        climate.bootstrap(context);
        expect(requestMock).toHaveBeenCalledTimes(2);

        climate.refreshStationSelection();
        expect(requestMock).toHaveBeenLastCalledWith(endpoint, { params: { mode } });
        expect(requestMock).toHaveBeenCalledTimes(3);
    });

    test("bootstrap wires job and report without repeating the initial Auto summary", () => {
        const precipSpy = jest.spyOn(climate, "handlePrecipScalingModeChange");
        climate.report = jest.fn();
        const pollCompletionValues = [];
        controlBaseInstance.set_rq_job_id.mockImplementationOnce((self) => {
            pollCompletionValues.push(self.poll_completion_event);
        });

        climate.bootstrap({
            jobIds: { build_climate_rq: "old-build", upload_cli_rq: "climate-job" },
            controllers: { climate: { job_id: "climate-job" } },
            data: { climate: { hasStation: true, hasClimate: true, precipScalingMode: "model" } }
        });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(climate, "climate-job");
        expect(pollCompletionValues).toEqual(["CLIMATE_BUILD_TASK_COMPLETED"]);
        expect(precipSpy).toHaveBeenCalledWith("model");
        expect(requestMock.mock.calls.map(([url]) => url)).toEqual(["view/climate_monthlies/"]);
        expect(climate.report).toHaveBeenCalled();
    });

    test("unavailable job leaves previous failure unselected and still requests the report", () => {
        climate.report = jest.fn();
        climate.bootstrap({
            jobIds: { build_climate_rq: "old-build" },
            controllers: { climate: { jobDetailsUnavailable: true } },
            data: { climate: { hasClimate: true } }
        });

        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(climate, null);
        expect(document.getElementById("rq_job").textContent).toBe("Climate job details are unavailable.");
        expect(climate.report).toHaveBeenCalled();
    });

    test("pending upload clears the previous report and keeps the input filename", async () => {
        document.getElementById("info").textContent = "Previous climate report";
        climate.upload_cli();
        await Promise.resolve();

        expect(controlBaseInstance.reset_panel_state).toHaveBeenCalledWith(climate, expect.objectContaining({ taskMessage: "Uploading climate CLI" }));
        expect(controlBaseInstance.set_rq_job_id).toHaveBeenCalledWith(climate, "job-456");
        expect(document.getElementById("info").textContent).toBe("");
        expect(document.querySelector("[data-climate-current-cli] code").textContent).toBe("previous.cli");
    });

    test("a delayed report cannot replace newer summary or filename", async () => {
        let finishOlder;
        requestMock.mockImplementationOnce(() => new Promise(resolve => { finishOlder = resolve; }));
        requestMock.mockResolvedValueOnce({ body: '<a data-climate-active-filename>new&amp;safe.cli</a>' });
        climate.report();
        climate.report();
        await Promise.resolve();
        finishOlder({ body: '<a data-climate-active-filename>stale.cli</a>' });
        await Promise.resolve();

        expect(document.getElementById("info").textContent).toBe("new&safe.cli");
        expect(document.querySelector("[data-climate-current-cli] code").textContent).toBe("new&safe.cli");
    });

    test.each(["build", "upload_cli"])("%s ignores the previous completion before enqueue returns", async action => {
        const submit = action === "build" ? postJsonMock : requestMock;
        let accept;
        submit.mockImplementationOnce(() => new Promise(resolve => { accept = resolve; }));
        controlBaseInstance.set_rq_job_id.mockImplementation((self, jobId) => { self.rq_job_id = jobId; });
        climate.rq_job_id = "previous";
        document.getElementById("info").textContent = "Previous report";

        climate[action]();
        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED", { job_id: "previous" });
        await Promise.resolve();
        expect(document.getElementById("info").textContent).toBe("");
        expect(requestMock.mock.calls.filter(([url]) => url === "report/climate/")).toHaveLength(0);

        accept({ body: { job_id: "replacement" } });
        await Promise.resolve();
        climate.report();
        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED", { job_id: "previous" });
        await Promise.resolve();
        expect(document.getElementById("info").textContent).toBe("");
        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED", { job_id: "replacement" });
        await Promise.resolve();
        expect(document.getElementById("info").textContent).toBe("Report");
    });

    test("accepted upload invalidates the report from a previous completion", async () => {
        let finishOlder;
        document.getElementById("info").textContent = "Previous accepted climate";
        requestMock.mockImplementationOnce(() => new Promise(resolve => { finishOlder = resolve; }));
        climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED");
        climate.upload_cli();
        await Promise.resolve();
        finishOlder({ body: '<a data-climate-active-filename>outdated.cli</a>' });
        await Promise.resolve();

        expect(document.getElementById("info").textContent).toBe("");
        expect(document.querySelector("[data-climate-current-cli] code").textContent).toBe("previous.cli");
    });
});
