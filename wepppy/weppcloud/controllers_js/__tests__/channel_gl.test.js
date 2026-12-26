/**
 * @jest-environment jsdom
 */

const createControlBaseStub = require("./helpers/control_base_stub");

describe("ChannelDelineation GL controller", () => {
    let emittedEvents;
    let requestMock;
    let getJsonMock;
    let baseInstance;
    let mapStub;
    let outletRemoveMock;
    let mapEventHandlers;

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <form id="build_channels_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>
                <div id="braille"></div>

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
            <div id="sub_legend"></div>
        `;

        await import("../dom.js");
        await import("../forms.js");
        await import("../utils.js");

        emittedEvents = [];
        const emitter = {
            on: jest.fn(),
            once: jest.fn(),
            off: jest.fn(),
            emit: jest.fn((name, payload) => {
                emittedEvents.push({ name, payload });
            }),
            listenerCount: jest.fn().mockReturnValue(0),
        };
        global.WCEvents = {
            createEmitter: jest.fn(() => emitter),
            useEventMap: jest.fn((eventsList, baseEmitter) => baseEmitter),
        };

        ({ base: baseInstance } = createControlBaseStub({
            pushResponseStacktrace: jest.fn(),
            pushErrorStacktrace: jest.fn(),
            set_rq_job_id: jest.fn(),
            triggerEvent: jest.fn(),
            update_command_button_state: jest.fn(),
            should_disable_command_button: jest.fn(() => false),
            connect_status_stream: jest.fn(),
            disconnect_status_stream: jest.fn(),
        }));

        global.controlBase = jest.fn(() => Object.assign({}, baseInstance));

        requestMock = jest.fn(() => Promise.resolve({ body: {} }));
        getJsonMock = jest.fn(() => Promise.resolve({ type: "FeatureCollection", features: [] }));

        global.WCHttp = {
            request: requestMock,
            requestWithSessionToken: requestMock,
            getJson: getJsonMock,
            isHttpError: jest.fn().mockReturnValue(false),
        };

        global.url_for_run = jest.fn((path, options) => {
            var prefix = options && options.prefix ? options.prefix.replace(/\/+$/, "") : "";
            var base = `${prefix}/runs/test/cfg/${path}`;
            return prefix ? base : `/runs/test/cfg/${path}`;
        });

        mapEventHandlers = {};
        mapStub = {
            _zoom: 13,
            addLayer: jest.fn(),
            removeLayer: jest.fn(),
            registerOverlay: jest.fn(),
            unregisterOverlay: jest.fn(),
            clearFindFlashCache: jest.fn(),
            ctrls: {
                addOverlay: jest.fn(),
                removeLayer: jest.fn(),
            },
            on: jest.fn(),
            events: {
                on: jest.fn((eventName, handler) => {
                    mapEventHandlers[eventName] = handler;
                }),
            },
            hasLayer: jest.fn(() => false),
            getCenter: jest.fn(() => ({ lng: -117.52, lat: 46.88 })),
            getZoom: jest.fn(function () {
                return this._zoom;
            }),
            getBounds: jest.fn(() => ({
                getSouthWest: () => ({ lat: 46.5, lng: -118.0 }),
                getNorthEast: () => ({ lat: 47.0, lng: -117.0 }),
            })),
            distance: jest.fn(() => 1500),
            flyTo: jest.fn(),
            chnQuery: jest.fn(),
            sub_legend: "#sub_legend",
        };
        mapStub._deck = {
            getViewports: jest.fn(() => [{
                unproject: jest.fn(() => [-120.25, 45.15]),
            }]),
        };
        global.MapController = {
            getInstance: jest.fn(() => mapStub),
        };

        outletRemoveMock = jest.fn();
        global.Outlet = {
            getInstance: jest.fn(() => ({ remove: outletRemoveMock })),
        };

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

        function GeoJsonLayer(props) {
            this.props = props || {};
            this.id = props ? props.id : undefined;
        }
        function TextLayer(props) {
            this.props = props || {};
            this.id = props ? props.id : undefined;
        }
        global.deck = {
            GeoJsonLayer: GeoJsonLayer,
            TextLayer: TextLayer,
        };

        await import("../channel_gl.js");
    });

    afterEach(() => {
        delete window.ChannelDelineation;
        delete window.runid;
        delete window.runId;
        delete window.config;
        window.history.replaceState({}, "", "/");
        delete global.WCEvents;
        delete global.WCHttp;
        delete global.url_for_run;
        delete global.MapController;
        delete global.deck;
        delete global.controlBase;
        delete global.Outlet;
        if (global.WCDom) {
            delete global.WCDom;
        }
        if (global.WCForms) {
            delete global.WCForms;
        }
        if (global.parseBboxText) {
            delete global.parseBboxText;
        }
        emittedEvents = [];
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

    test("a late pass-one vector cannot replace the new pass-two map", async () => {
        const channel = window.ChannelDelineation.getInstance();
        let resolveFirst;
        getJsonMock.mockReturnValueOnce(new Promise(resolve => { resolveFirst = resolve; }));
        const first = channel.show_1();
        await channel.show({ subcatchmentBuild: () => true });
        const current = channel.glLayer;
        expect(current).toBeTruthy();
        resolveFirst({ type: "FeatureCollection", features: [] });
        await first;
        expect(channel.glLayer).toBe(current);
    });

    test("pass-two exhaustion leaves a reload notice and does not touch the report", async () => {
        const channel = window.ChannelDelineation.getInstance();
        requestMock.mockResolvedValueOnce({ body: "<p>Channel summary</p>" });
        await channel.report();
        getJsonMock.mockRejectedValue({ status: 404, body: { error: { code: "delineation_map_unavailable" } } });
        jest.useFakeTimers();
        try {
            const loading = channel.show({ subcatchmentBuild: () => true });
            await jest.runAllTimersAsync();
            await loading;
            expect(getJsonMock).toHaveBeenCalledTimes(6);
            expect(document.getElementById("channel_map_status").textContent).toContain("Reload");
            expect(document.getElementById("status").textContent).toContain("unavailable");
            expect(document.getElementById("info").textContent).toContain("Channel summary");
        } finally {
            jest.useRealTimers();
        }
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

    test("show registers overlay and emits channel:layers:loaded", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: "1" });
        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [],
        });

        await channel.show();

        expect(getJsonMock).toHaveBeenCalledWith(
            "/runs/test/cfg/resources/netful.json",
            expect.objectContaining({ params: expect.any(Object) }),
        );
        expect(mapStub.registerOverlay).toHaveBeenCalledWith(expect.any(Object), "Channels");
        expect(mapStub.addLayer).toHaveBeenCalledWith(expect.any(Object));
        expect(mapStub.clearFindFlashCache).toHaveBeenCalledWith("channels");
        expect(emittedEvents.some((evt) => evt.name === "channel:layers:loaded")).toBe(true);
        expect(channel.glLayer).toBeTruthy();
    });

    test("getLineColor uses palette order for netful channels", async () => {
        const channel = window.ChannelDelineation.getInstance();

        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [{ type: "Feature", properties: { Order: 2 } }],
        });

        await channel.show_1();

        const color = channel.glLayer.props.getLineColor({ properties: { Order: 2 } });
        expect(color).toEqual([71, 158, 255, 230]);
    });

    test("rebuild hook returns a fresh layer with the same palette", async () => {
        const channel = window.ChannelDelineation.getInstance();

        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [{ type: "Feature", properties: { Order: 1 } }],
        });

        await channel.show_1();

        const firstLayer = channel.glLayer;
        expect(typeof firstLayer.__wcRebuild).toBe("function");

        const nextLayer = firstLayer.__wcRebuild();
        expect(nextLayer).not.toBe(firstLayer);
        expect(nextLayer.id).toBe("wc-channels-netful");
        const color = nextLayer.props.getLineColor({ properties: { Order: 1 } });
        expect(color).toEqual([101, 200, 254, 230]);
    });

    test("build posts payload and records job id", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: { job_id: "job-99" } });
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

        expect(baseInstance.connect_status_stream).toHaveBeenCalled();
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(channel, "job-99");
        const startedEvents = emittedEvents.filter((evt) => evt.name === "channel:build:started");
        expect(startedEvents).toHaveLength(1);
        expect(startedEvents[0].payload.payload.map_center).toEqual([-117.52, 46.88]);
    });

    test("build handles message-only responses without false failure", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({
            body: { message: "Set watershed inputs for batch processing" },
        });

        const result = await channel.build();

        expect(result).toEqual(expect.objectContaining({ message: "Set watershed inputs for batch processing" }));
        expect(document.getElementById("status").textContent).toContain("Set watershed inputs for batch processing");
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(channel, null);
        expect(baseInstance.pushResponseStacktrace).not.toHaveBeenCalled();
    });

    test("build serializes Topaz conditioning", async () => {
        const channel = window.ChannelDelineation.getInstance();
        document.getElementById("input_wbt_fill_or_breach").value = "topaz";

        await channel.build();

        expect(requestMock.mock.calls[0][1].json.wbt_fill_or_breach).toBe("topaz");
    });

    test("triggerEvent handles completion once and emits report + layer", async () => {
        const channel = window.ChannelDelineation.getInstance();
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
        channel.triggerEvent("BUILD_CHANNELS_TASK_COMPLETED", { payload: "ok" });

        expect(document.getElementById("status").textContent).not.toContain("379 m");
        expect(channel.show).toHaveBeenCalledTimes(1);
        expect(channel.show).toHaveBeenCalledWith({ afterBuild: true });
        expect(channel.report).toHaveBeenCalledTimes(1);
        const completionEvents = emittedEvents.filter((evt) => evt.name === "channel:build:completed");
        expect(completionEvents).toHaveLength(1);
        expect(baseInstance.triggerEvent).toHaveBeenCalledWith(
            "job:completed",
            expect.objectContaining({ task: "channel:build" }),
        );
    });

    test("required diagnostics fail closed when the payload is invalid", () => {
        const channel = window.ChannelDelineation.getInstance();
        channel.rq_job_id = "root-job";
        channel.show = jest.fn();
        channel.report = jest.fn();

        channel.triggerEvent("BUILD_CHANNELS_TASK_COMPLETED", {
            status: {
                conditioning_diagnostics_required: true,
                conditioning_diagnostics: {
                    schema_version: 1,
                    root_job_id: "wrong-root",
                    summary: "invalid"
                }
            }
        });

        expect(channel.show).not.toHaveBeenCalled();
        expect(channel.report).not.toHaveBeenCalled();
        expect(channel._completion_seen).toBe(false);
        expect(document.getElementById("status").textContent).toContain("could not be verified");
    });

    test("triggerEvent emits job:error on failure", async () => {
        const channel = window.ChannelDelineation.getInstance();

        channel.triggerEvent("BUILD_CHANNELS_TASK_FAILED", { detail: "failed" });

        const errorEvents = emittedEvents.filter((evt) => evt.name === "channel:build:error");
        expect(errorEvents.length).toBeGreaterThan(0);
        expect(baseInstance.triggerEvent).toHaveBeenCalledWith(
            "job:error",
            expect.objectContaining({ task: "channel:build" }),
        );
    });

    test("onMapChange updates inputs and build button state", async () => {
        const channel = window.ChannelDelineation.getInstance();
        const buildButton = document.getElementById("btn_build_channels_en");
        const hint = document.getElementById("hint_build_channels_en");
        const mapCenterInput = document.getElementById("map_center");
        const mapZoomInput = document.getElementById("map_zoom");

        mapStub._zoom = 10;
        channel.onMapChange();
        expect(buildButton.disabled).toBe(true);
        expect(hint.textContent).toContain("zoom must be 12");

        mapStub._zoom = 13;
        channel.onMapChange();
        expect(buildButton.disabled).toBe(false);
        expect(mapCenterInput.value).toBe("-117.52,46.88");
        expect(mapZoomInput.value).toBe("13");
    });

    test("onMapChange keeps build enabled at low zoom for _base run ids", () => {
        const channel = window.ChannelDelineation.getInstance();
        const buildButton = document.getElementById("btn_build_channels_en");

        mapStub._zoom = 10;
        window.runid = "batch;;demo_batch;;_base";

        channel.onMapChange();

        expect(buildButton.disabled).toBe(false);
        expect(buildButton.dataset.mapDisabled).toBe("false");
    });

    test("onMapChange keeps build enabled at low zoom when _base is present in URL", () => {
        const channel = window.ChannelDelineation.getInstance();
        const buildButton = document.getElementById("btn_build_channels_en");

        mapStub._zoom = 10;
        delete window.runid;
        delete window.runId;
        delete window.config;
        window.history.replaceState({}, "", "/weppcloud/runs/batch%3B%3Bdemo_batch%3B%3B_base/cfg");

        channel.onMapChange();

        expect(buildButton.disabled).toBe(false);
        expect(buildButton.dataset.mapDisabled).toBe("false");
    });

    test("show pass 2 registers labels and clicks drilldown", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: "2" });
        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [
                {
                    type: "Feature",
                    properties: { Order: 2, TopazID: 123 },
                    geometry: {
                        type: "Polygon",
                        coordinates: [[
                            [-120.1, 45.1],
                            [-120.2, 45.1],
                            [-120.2, 45.2],
                            [-120.1, 45.2],
                            [-120.1, 45.1],
                        ]],
                    },
                },
            ],
        });

        await channel.show();

        expect(getJsonMock).toHaveBeenCalledWith(
            "/runs/test/cfg/resources/channels.json",
            expect.objectContaining({ params: expect.any(Object) }),
        );
        expect(mapStub.registerOverlay).toHaveBeenCalledWith(expect.any(Object), "Channels");
        expect(mapStub.registerOverlay).toHaveBeenCalledWith(expect.any(Object), "Channel Labels");
        expect(channel.labelLayer).toBeTruthy();
        expect(channel.glLayer.props.filled).toBe(true);
        const fillColor = channel.glLayer.props.getFillColor({ properties: { Order: 2 } });
        expect(fillColor).toEqual([71, 158, 255, 230]);
        const clickHandler = channel.glLayer.props.onClick;
        expect(typeof clickHandler).toBe("function");
        clickHandler({ object: { properties: { TopazID: 123 } } });
        expect(mapStub.chnQuery).toHaveBeenCalledWith(123);
    });

    test("pass 2 legend renders orders 1+ and clears on toggle", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: "2" });
        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [],
        });

        await channel.show();

        const legend = document.getElementById("sub_legend");
        expect(legend.innerHTML).toContain("Channel Order");
        expect(legend.innerHTML).toContain("Order 1");
        expect(legend.innerHTML).not.toContain("Order 0");

        mapEventHandlers["map:layer:toggled"]({
            name: "Channels",
            visible: false,
            layer: channel.glLayer,
        });
        expect(legend.innerHTML).toBe("");

        mapEventHandlers["map:layer:toggled"]({
            name: "Channels",
            visible: true,
            layer: channel.glLayer,
        });
        expect(legend.innerHTML).toContain("Order 1");
    });

    test("pass 2 labels use sdf outline styling", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: "2" });
        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [{
                type: "Feature",
                properties: { Order: 2, TopazID: 123 },
                geometry: {
                    type: "Polygon",
                    coordinates: [[
                        [-120.1, 45.1],
                        [-120.2, 45.1],
                        [-120.2, 45.2],
                        [-120.1, 45.2],
                        [-120.1, 45.1],
                    ]],
                },
            }],
        });

        await channel.show();

        expect(channel.labelLayer.props.fontSettings).toEqual({ sdf: true });
        expect(channel.labelLayer.props.outlineWidth).toBe(3);
        expect(channel.labelLayer.props.getSize()).toBe(16);
    });

    test.each(["dem.tif", "dem.tiff", "dem.img"])(
        "accepts supported DEM upload extension %s",
        async (filename) => {
            window.ChannelDelineation.getInstance();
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

    test("hover labels render when channel labels are hidden", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: "2" });
        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [{
                type: "Feature",
                properties: { Order: 2, TopazID: 321 },
                geometry: {
                    type: "Polygon",
                    coordinates: [[
                        [-120.1, 45.1],
                        [-120.2, 45.1],
                        [-120.2, 45.2],
                        [-120.1, 45.2],
                        [-120.1, 45.1],
                    ]],
                },
            }],
        });

        await channel.show();

        mapStub.addLayer.mockClear();
        mapStub.hasLayer.mockImplementation((layer) => layer === channel.glLayer);

        const hoverHandler = channel.glLayer.props.onHover;
        hoverHandler({ object: { properties: { TopazID: 321 } }, x: 100, y: 80 });

        expect(channel.hoverLabelLayer).toBeTruthy();
        expect(mapStub.addLayer).toHaveBeenCalledWith(channel.hoverLabelLayer, { skipRefresh: true });
    });

    test("hover labels are suppressed when the labels overlay is visible", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: "2" });
        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [{
                type: "Feature",
                properties: { Order: 2, TopazID: 555 },
                geometry: {
                    type: "Polygon",
                    coordinates: [[
                        [-120.1, 45.1],
                        [-120.2, 45.1],
                        [-120.2, 45.2],
                        [-120.1, 45.2],
                        [-120.1, 45.1],
                    ]],
                },
            }],
        });

        await channel.show();

        mapStub.addLayer.mockClear();
        mapStub.hasLayer.mockImplementation((layer) => layer === channel.labelLayer);

        const hoverHandler = channel.glLayer.props.onHover;
        hoverHandler({ object: { properties: { TopazID: 555 } }, x: 120, y: 60 });

        expect(channel.hoverLabelLayer).toBeNull();
        expect(mapStub.addLayer).not.toHaveBeenCalled();
    });

    test("hover labels clear on overlay toggle", async () => {
        const channel = window.ChannelDelineation.getInstance();

        requestMock.mockResolvedValueOnce({ body: "2" });
        getJsonMock.mockResolvedValueOnce({
            type: "FeatureCollection",
            features: [{
                type: "Feature",
                properties: { Order: 2, TopazID: 777 },
                geometry: {
                    type: "Polygon",
                    coordinates: [[
                        [-120.1, 45.1],
                        [-120.2, 45.1],
                        [-120.2, 45.2],
                        [-120.1, 45.2],
                        [-120.1, 45.1],
                    ]],
                },
            }],
        });

        await channel.show();

        mapStub.hasLayer.mockImplementation((layer) => layer === channel.glLayer);
        const hoverHandler = channel.glLayer.props.onHover;
        hoverHandler({ object: { properties: { TopazID: 777 } }, x: 140, y: 40 });

        expect(channel.hoverLabelLayer).toBeTruthy();

        mapStub.removeLayer.mockClear();
        mapEventHandlers["map:layer:toggled"]({ name: "Channel Labels", visible: true });

        expect(channel.hoverLabelLayer).toBeNull();
        expect(mapStub.removeLayer).toHaveBeenCalledWith(expect.any(Object), { skipOverlay: true });
    });
});
