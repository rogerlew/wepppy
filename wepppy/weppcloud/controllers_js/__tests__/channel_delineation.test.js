/**
 * @jest-environment jsdom
 */

const createControlBaseStub = require("./helpers/control_base_stub");

describe("Channel Delineation controller", () => {
    let requestMock;
    let getJsonMock;
    let baseInstance;
    let statusStreamMock;
    let mapStub;
    let channel;
    let outletRemoveMock;

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <form id="build_channels_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>

                <input type="hidden" id="map_center" name="map_center" value="-117.52,46.88">
                <input type="hidden" id="map_zoom" name="map_zoom" value="13">
                <input type="hidden" id="map_bounds" name="map_bounds" value="-118.0,46.5,-117.0,47.0">
                <input type="hidden" id="map_distance" name="map_distance" value="10000">

                <div id="map_bounds_text_group" style="display: none;">
                    <input id="map_bounds_text" name="map_bounds_text" type="text" value="-118.0,46.5,-117.0,47.0">
                </div>

                <div id="map_object_group" style="display: none;">
                    <textarea id="map_object" name="map_object" rows="8"></textarea>
                </div>

                <div id="upload_dem_group" style="display: none;">
                    <input type="file" id="input_upload_dem" name="input_upload_dem" data-channel-role="upload-dem">
                </div>

                <div id="wbt_blc_dist_container" style="display: none;">
                    <input id="wbt_blc_dist" name="wbt_blc_dist" type="text" value="400">
                </div>

                <input type="radio" id="set_extent_mode_map" name="set_extent_mode" value="0" data-channel-role="extent-mode" checked>
                <input type="radio" id="set_extent_mode_manual" name="set_extent_mode" value="1" data-channel-role="extent-mode">
                <input type="radio" id="set_extent_mode_map_object" name="set_extent_mode" value="2" data-channel-role="extent-mode">
                <input type="radio" id="set_extent_mode_upload_dem" name="set_extent_mode" value="3" data-channel-role="extent-mode">

                <select id="stream_pruning_method" name="stream_pruning_method" data-channel-role="stream-pruning-method">
                    <option value="ifolp" selected>Iterative First-Order Link Prune (IFOLP)</option>
                    <option value="remove_short_streams">Remove Short Streams (Legacy)</option>
                </select>

                <select id="input_wbt_fill_or_breach" name="wbt_fill_or_breach" data-channel-role="wbt-fill">
                    <option value="fill">Fill</option>
                    <option value="breach" selected>Breach</option>
                    <option value="breach_least_cost">Breach (Least Cost)</option>
                    <option value="topaz">Topaz Conditioning Algorithm</option>
                </select>

                <input id="input_mcl" name="mcl" value="60">
                <input id="input_csa" name="csa" value="5">

                <button type="button" id="btn_build_channels_en" data-channel-action="build">Build Channels</button>
            </form>
            <small id="hint_build_channels_en"></small><p id="channel_map_status"></p>
            <small id="hint_upload_dem"></small>
        `;

        await import("../dom.js");
        await import("../forms.js");
        await import("../events.js");
        await import("../utils.js");

        ({ base: baseInstance, statusStreamMock } = createControlBaseStub({
            pushResponseStacktrace: jest.fn(),
            pushErrorStacktrace: jest.fn(),
            set_rq_job_id: jest.fn(),
            triggerEvent: jest.fn(),
            update_command_button_state: jest.fn(),
            should_disable_command_button: jest.fn(() => false)
        }));

        global.controlBase = jest.fn(() => Object.assign({}, baseInstance));

        requestMock = jest.fn(() => Promise.resolve({ body: { job_id: "job-99" } }));
        getJsonMock = jest.fn(() => Promise.resolve({ type: "FeatureCollection", features: [] }));

        global.WCHttp = {
            request: requestMock,
            requestWithSessionToken: requestMock,
            getJson: getJsonMock,
            isHttpError: jest.fn().mockReturnValue(false),
        };

        global.url_for_run = jest.fn((path, options) => {
            if (options && options.prefix) {
                return `${options.prefix}/runs/test/cfg/${path}`;
            }
            return path;
        });

        mapStub = {
            _zoom: 13,
            ctrls: {
                addOverlay: jest.fn(),
                removeLayer: jest.fn(),
            },
            registerOverlay: jest.fn(),
            unregisterOverlay: jest.fn(),
            removeLayer: jest.fn(),
            getCenter: jest.fn(() => ({ lng: -117.52, lat: 46.88 })),
            getZoom: jest.fn(function () {
                return this._zoom;
            }),
            flyTo: jest.fn(),
            getBounds: jest.fn(() => ({
                getSouthWest: () => ({ lat: 46.5, lng: -118.0 }),
                getNorthEast: () => ({ lat: 47.0, lng: -117.0 }),
            })),
            distance: jest.fn(() => 1500),
            chnQuery: jest.fn(),
        };

        global.MapController = {
            getInstance: jest.fn(() => mapStub),
        };

        outletRemoveMock = jest.fn();
        global.Outlet = {
            getInstance: jest.fn(() => ({ remove: outletRemoveMock })),
        };

        global.fromHex = jest.fn((color, alpha) => ({ color, alpha }));
        if (!global.parseBboxText) {
            global.parseBboxText = (text) => {
                const toks = text
                    .replace(/[^\d\s,.\-+eE]/g, "")
                    .split(/[\s,]+/)
                    .filter(Boolean)
                    .map(Number);
                if (toks.length !== 4 || toks.some(Number.isNaN)) {
                    throw new Error("Extent must have exactly 4 numeric values: minLon, minLat, maxLon, maxLat.");
                }
                const minLon = Math.min(toks[0], toks[2]);
                const minLat = Math.min(toks[1], toks[3]);
                const maxLon = Math.max(toks[0], toks[2]);
                const maxLat = Math.max(toks[1], toks[3]);
                if (minLon >= maxLon || minLat >= maxLat) {
                    throw new Error("Invalid extent: ensure minLon < maxLon and minLat < maxLat.");
                }
                return [minLon, minLat, maxLon, maxLat];
            };
        }
        global.L = {
            glify: {
                layer: jest.fn(() => ({
                    addTo: jest.fn(() => mapStub),
                })),
            },
            layerGroup: jest.fn(() => ({
                addLayer: jest.fn(),
            })),
            marker: jest.fn(() => ({})),
            divIcon: jest.fn(() => ({})),
        };

        await import("../channel_delineation.js");
        channel = window.ChannelDelineation.getInstance();
    });

    afterEach(() => {
        jest.clearAllMocks();
        delete window.ChannelDelineation;
        delete global.WCHttp;
        delete global.controlBase;
        delete global.MapController;
        delete global.Outlet;
        delete global.L;
        delete global.fromHex;
        delete global.url_for_run;
        if (global.WCDom) {
            delete global.WCDom;
        }
        if (global.WCForms) {
            delete global.WCForms;
        }
        if (global.WCEvents) {
            delete global.WCEvents;
        }
        if (global.parseBboxText) {
            delete global.parseBboxText;
        }
        delete window.runid;
        delete window.runId;
        delete window.config;
        window.history.replaceState({}, "", "/");
        document.body.innerHTML = "";
    });

    test("bootstrap and historical finished poll share a single ordinary channel read", () => {
        const channel = window.ChannelDelineation.getInstance();
        channel.show = jest.fn();
        channel.report = jest.fn();
        channel.onMapChange = jest.fn();
        document.getElementById("input_wbt_fill_or_breach").value = "";
        channel.bootstrap({
            jobIds: { fetch_dem_and_build_channels_rq: "tracked" },
            data: { watershed: { hasChannels: true } }
        });
        channel.triggerEvent("BUILD_CHANNELS_TASK_COMPLETED", {
            source: "poll", job_id: "tracked", status: { status: "finished", ended_at: "2010-01-01T00:00:00Z" }
        });
        expect(channel.show).toHaveBeenCalledTimes(1);
        expect(channel.show).toHaveBeenCalledWith();
    });

    test("channel vector visibility has its own wait after pass detection", async () => {
        const channel = window.ChannelDelineation.getInstance();
        channel._completion_seen = true;
        requestMock.mockResolvedValueOnce({ body: 0 }).mockResolvedValueOnce({ body: 1 });
        getJsonMock.mockRejectedValueOnce({ status: 404, body: { error: { code: "delineation_map_unavailable" } } });
        jest.useFakeTimers();
        try {
            const loading = channel.show({ afterBuild: true });
            await jest.advanceTimersByTimeAsync(1000);
            expect(document.getElementById("channel_map_status").textContent).toContain("Waiting");
            await jest.runAllTimersAsync();
            await loading;
            expect(requestMock).toHaveBeenCalledTimes(2);
            expect(getJsonMock).toHaveBeenCalledTimes(2);
            expect(document.getElementById("channel_map_status").textContent).toBe("");
        } finally {
            jest.useRealTimers();
        }
    });

    test("subcatchment completion supersedes late pass one and requests pass two directly", async () => {
        const channel = window.ChannelDelineation.getInstance();
        let resolvePass;
        requestMock.mockReturnValueOnce(new Promise(resolve => { resolvePass = resolve; }));
        const pending = channel.show();
        await channel.show({ subcatchmentBuild: () => true });
        resolvePass({ body: 1 });
        await pending;
        expect(requestMock).toHaveBeenCalledTimes(1);
        expect(getJsonMock).toHaveBeenCalledTimes(1);
        expect(getJsonMock.mock.calls[0][0]).toContain("resources/channels.json");
    });

    test("completion waits for the channel map to become visible", async () => {
        const channel = window.ChannelDelineation.getInstance();
        channel._completion_seen = true;
        channel.show_1 = jest.fn();
        requestMock.mockResolvedValueOnce({ body: 0 }).mockResolvedValueOnce({ body: 1 });
        jest.useFakeTimers();
        try {
            const loading = channel.show({ afterBuild: true });
            await jest.advanceTimersByTimeAsync(0);
            expect(channel.show_1).not.toHaveBeenCalled();
            await jest.runAllTimersAsync();
            await loading;
            expect(requestMock).toHaveBeenCalledTimes(2);
            expect(channel.show_1).toHaveBeenCalledTimes(1);
            expect(baseInstance.pushResponseStacktrace).not.toHaveBeenCalled();
        } finally {
            jest.useRealTimers();
        }
    });

    test("build posts JSON payload and records job id", async () => {
        const events = [];
        channel.events.on("channel:build:started", (payload) => events.push({ type: "started", payload }));
        document.getElementById("input_mcl").value = "61";
        document.getElementById("input_csa").value = "7";
        document.getElementById("stream_pruning_method").value = "remove_short_streams";
        document.getElementById("input_wbt_fill_or_breach").value = "breach_least_cost";
        document.getElementById("wbt_blc_dist").value = "777";

        const result = await channel.build();

        expect(result).toMatchObject({ job_id: "job-99" });
        expect(requestMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/fetch-dem-and-build-channels",
            expect.objectContaining({
                method: "POST",
                json: expect.any(Object),
                form: expect.any(HTMLFormElement),
            }),
        );
        const jsonPayload = requestMock.mock.calls[0][1].json;
        expect(jsonPayload.map_center).toEqual([-117.52, 46.88]);
        expect(jsonPayload.map_bounds).toEqual([-118.0, 46.5, -117.0, 47.0]);
        expect(jsonPayload.mcl).toBe(61);
        expect(jsonPayload.csa).toBe(7);
        expect(jsonPayload.stream_pruning_method).toBe("remove_short_streams");
        expect(jsonPayload.wbt_fill_or_breach).toBe("breach_least_cost");
        expect(jsonPayload.wbt_blc_dist).toBe(777);
        expect(jsonPayload.set_extent_mode).toBe(0);
        expect(jsonPayload.map_object).toBeNull();

        expect(baseInstance.connect_status_stream).toHaveBeenCalledWith(expect.any(Object));
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(channel, "job-99");
        expect(events).toHaveLength(1);
        expect(events[0].payload.payload.map_center).toEqual([-117.52, 46.88]);
    });

    test("build handles message-only responses without false failure", async () => {
        requestMock.mockResolvedValueOnce({ body: { message: "Set watershed inputs for batch processing" } });

        const result = await channel.build();

        expect(result).toEqual(expect.objectContaining({ message: "Set watershed inputs for batch processing" }));
        expect(document.getElementById("status").textContent).toContain("Set watershed inputs for batch processing");
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(channel, null);
        expect(baseInstance.pushResponseStacktrace).not.toHaveBeenCalled();
    });

    test("build serializes Topaz conditioning", async () => {
        document.getElementById("input_wbt_fill_or_breach").value = "topaz";

        await channel.build();

        expect(requestMock.mock.calls[0][1].json.wbt_fill_or_breach).toBe("topaz");
    });

    test("successful diagnostics trigger the durable summary report", () => {
        channel.rq_job_id = "root-job";
        channel.show = jest.fn(() => Promise.resolve());
        channel.report = jest.fn(() => Promise.resolve());

        channel.triggerEvent("BUILD_CHANNELS_TASK_COMPLETED", {
            status: {
                conditioning_diagnostics: {
                    schema_version: 1,
                    root_job_id: "root-job",
                    producer_job_id: "producer-job",
                    operation_id: "0123456789abcdef0123456789abcdef",
                    method: "fill",
                    elevation_unit: "m",
                    maximum_raise: 379,
                    maximum_cut: 0,
                    summary: "Fill completed. Maximum terrain raise: 379 m; maximum terrain cut: 0.00 m."
                }
            }
        });

        expect(channel.show).toHaveBeenCalledWith({ afterBuild: true });
        expect(channel.report).toHaveBeenCalledTimes(1);
        expect(document.getElementById("status").textContent).not.toContain("379 m");
    });

    test("required diagnostics fail closed when the payload is missing", () => {
        channel.rq_job_id = "root-job";
        channel.show = jest.fn();
        channel.report = jest.fn();

        channel.triggerEvent("BUILD_CHANNELS_TASK_COMPLETED", {
            status: { conditioning_diagnostics_required: true }
        });

        expect(channel.show).not.toHaveBeenCalled();
        expect(channel.report).not.toHaveBeenCalled();
        expect(channel._completion_seen).toBe(false);
        expect(document.getElementById("status").textContent).toContain("could not be verified");
    });

    test("malformed live diagnostics token cannot publish completion", () => {
        channel.rq_job_id = "root-job";
        channel.show = jest.fn();
        channel.report = jest.fn();

        channel.triggerEvent("BUILD_CHANNELS_TASK_COMPLETED", {
            tokens: ["DIAGNOSTICS_V1:not-json"]
        });

        expect(channel.show).not.toHaveBeenCalled();
        expect(channel.report).not.toHaveBeenCalled();
        expect(channel._completion_seen).toBe(false);
    });

    test("live diagnostics producer must match the trigger job", () => {
        channel.rq_job_id = "root-job";
        channel.show = jest.fn();
        channel.report = jest.fn();
        const diagnostic = {
            schema_version: 1,
            root_job_id: "root-job",
            producer_job_id: "producer-job",
            operation_id: "0123456789abcdef0123456789abcdef",
            method: "fill",
            elevation_unit: "m",
            maximum_raise: 379,
            maximum_cut: 0,
            summary: "Fill completed."
        };
        const encoded = window.btoa(JSON.stringify(diagnostic))
            .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

        channel.triggerEvent("BUILD_CHANNELS_TASK_COMPLETED", {
            tokens: ["rq:different-job", "TRIGGER", `DIAGNOSTICS_V1:${encoded}`,
                "channel_delineation", "BUILD_CHANNELS_TASK_COMPLETED"]
        });

        expect(channel.show).not.toHaveBeenCalled();
        expect(channel.report).not.toHaveBeenCalled();
        expect(channel._completion_seen).toBe(false);
    });

    test("map changes keep job hint when a job is active", () => {
        channel.rq_job_id = "job-99";
        channel.render_job_hint(channel);

        channel.onMapChange();

        expect(document.getElementById("hint_build_channels_en").textContent).toContain("job-99");
    });

    test.each(["dem.tif", "dem.tiff", "dem.img"])(
        "accepts supported DEM upload extension %s",
        async (filename) => {
            const input = document.getElementById("input_upload_dem");
            Object.defineProperty(input, "files", {
                configurable: true,
                value: [new File(["raster"], filename)],
            });

            input.dispatchEvent(new Event("change", { bubbles: true }));
            await new Promise((resolve) => setTimeout(resolve, 0));

            expect(requestMock).toHaveBeenCalledWith(
                expect.stringContaining("tasks/upload-dem/"),
                expect.objectContaining({ method: "POST" }),
            );
        },
    );

    test("build sends map object payload when Set Map Object is selected", async () => {
        document.getElementById("set_extent_mode_map").checked = false;
        document.getElementById("set_extent_mode_manual").checked = false;
        document.getElementById("set_extent_mode_map_object").checked = true;

        const mapObject = {
            "py/object": "wepppy.nodb.ron.Map",
            extent: [-76.8, 39.9, -76.3, 40.2],
            center: [-76.55, 40.05],
            zoom: 11,
            cellsize: 30,
            utm: { "py/tuple": [344441.4, 4458876.1, 18, "T"] },
            _ul_x: 344441.4,
            _ul_y: 4458876.1,
            _lr_x: 380706.6,
            _lr_y: 4421419.0,
            _num_cols: 1209,
            _num_rows: 1249
        };
        document.getElementById("map_object").value = JSON.stringify(mapObject);

        const result = await channel.build();
        expect(result).toMatchObject({ job_id: "job-99" });

        const jsonPayload = requestMock.mock.calls[0][1].json;
        expect(jsonPayload.set_extent_mode).toBe(2);
        expect(jsonPayload.map_object).toMatchObject({
            "py/object": "wepppy.nodb.ron.Map",
            extent: mapObject.extent,
            center: mapObject.center,
            zoom: mapObject.zoom,
            _num_cols: 1209,
            _num_rows: 1249
        });
        expect(jsonPayload.map_center).toEqual(mapObject.center);
        expect(jsonPayload.map_bounds).toEqual(mapObject.extent);
        expect(jsonPayload.map_zoom).toBe(mapObject.zoom);
        expect(jsonPayload.map_bounds_text).toBe(mapObject.extent.join(", "));
    });

    test("build flies map to map object center when Set Map Object is selected", async () => {
        document.getElementById("set_extent_mode_map").checked = false;
        document.getElementById("set_extent_mode_manual").checked = false;
        document.getElementById("set_extent_mode_map_object").checked = true;

        const mapObject = {
            extent: [-76.8, 39.9, -76.3, 40.2],
            center: [-76.55, 40.05],
            zoom: 11
        };
        document.getElementById("map_object").value = JSON.stringify(mapObject);

        await channel.build();

        expect(mapStub.flyTo).toHaveBeenCalledWith([mapObject.center[1], mapObject.center[0]], mapObject.zoom);
    });

    test("build rejects when manual extent is invalid", async () => {
        document.getElementById("set_extent_mode_manual").checked = true;
        document.getElementById("set_extent_mode_map").checked = false;
        document.getElementById("map_bounds_text").value = "invalid";

        const errors = [];
        channel.events.on("channel:build:error", (payload) => errors.push(payload));

        await expect(channel.build()).rejects.toThrow("Extent");

        expect(requestMock).not.toHaveBeenCalled();
        expect(document.getElementById("status").innerHTML).toContain("Extent must have exactly 4 numeric values");
        expect(errors).toHaveLength(1);
        expect(errors[0].reason).toBe("validation");
    });

    test("onMapChange disables build button when zoom is too low", () => {
        mapStub._zoom = 10;
        const events = [];
        channel.events.on("channel:map:updated", (payload) => events.push(payload));

        channel.onMapChange();

        const button = document.getElementById("btn_build_channels_en");
        expect(button.disabled).toBe(true);
        expect(button.dataset.mapDisabled).toBe("true");
        expect(document.getElementById("hint_build_channels_en").textContent).toContain("zoom must be");
        expect(events).toHaveLength(1);
        expect(events[0].zoom).toBe(10);
    });

    test("onMapChange keeps build button enabled at low zoom for _base runs", () => {
        mapStub._zoom = 10;
        window.runid = "batch;;demo_batch;;_base";

        channel.onMapChange();

        const button = document.getElementById("btn_build_channels_en");
        expect(button.disabled).toBe(false);
        expect(button.dataset.mapDisabled).toBe("false");
    });

    test("onMapChange keeps build button enabled at low zoom for _base runs parsed from URL", () => {
        mapStub._zoom = 10;
        delete window.runid;
        delete window.runId;
        delete window.config;
        window.history.replaceState({}, "", "/weppcloud/runs/batch%3B%3Bdemo_batch%3B%3B_base/cfg");

        channel.onMapChange();

        const button = document.getElementById("btn_build_channels_en");
        expect(button.disabled).toBe(false);
        expect(button.dataset.mapDisabled).toBe("false");
    });

    test("onMapChange keeps build button enabled in Set Map Object mode regardless of zoom", () => {
        mapStub._zoom = 8;
        document.getElementById("set_extent_mode_map").checked = false;
        document.getElementById("set_extent_mode_map_object").checked = true;

        channel.onMapChange();

        const button = document.getElementById("btn_build_channels_en");
        expect(button.disabled).toBe(false);
        expect(button.dataset.mapDisabled).toBe("false");
    });

    test("show loads WebGL layer when delineation pass is 1", async () => {
        requestMock.mockResolvedValueOnce({ body: "1" });
        getJsonMock.mockResolvedValueOnce({ type: "FeatureCollection", features: [] });

        await channel.show();

        expect(requestMock).toHaveBeenCalledWith(
            "query/delineation_pass/",
            expect.objectContaining({ params: expect.any(Object) }),
        );
        expect(getJsonMock).toHaveBeenCalledWith(
            "resources/netful.json",
            expect.objectContaining({ params: expect.any(Object) }),
        );
        expect(global.L.glify.layer).toHaveBeenCalled();
        expect(mapStub.registerOverlay).toHaveBeenCalled();
    });

    test("bootstrap assigns job id and triggers initial report", () => {
        const setJobSpy = jest.spyOn(channel, "set_rq_job_id");
        const onMapChangeSpy = jest.spyOn(channel, "onMapChange").mockImplementation(() => {});
        const reportSpy = jest.spyOn(channel, "report").mockImplementation(() => {});
        const showSpy = jest.spyOn(channel, "show").mockImplementation(() => {});

        channel.bootstrap({
            jobIds: { fetch_dem_and_build_channels_rq: "job-123" },
            data: { watershed: { hasChannels: true, hasSubcatchments: false } }
        });

        expect(setJobSpy).toHaveBeenCalledWith(channel, "job-123");
        expect(onMapChangeSpy).toHaveBeenCalled();
        expect(reportSpy).toHaveBeenCalled();
        expect(showSpy).toHaveBeenCalled();
    });
});
