/**
 * @jest-environment jsdom
 */

const createControlBaseStub = require("./helpers/control_base_stub");

describe("SubcatchmentDelineation GL controller", () => {
    let requestMock;
    let postJsonMock;
    let baseInstance;
    let mapStub;
    let layers;
    function flushPromises(times = 2) {
        let chain = Promise.resolve();
        for (let i = 0; i < times; i += 1) {
            chain = chain.then(() => new Promise((resolve) => setTimeout(resolve, 0)));
        }
        return chain;
    }

    beforeEach(async () => {
        jest.resetModules();

        document.body.innerHTML = `
            <form id="build_subcatchments_form">
                <div id="info"></div>
                <div id="status"></div>
                <div id="stacktrace"></div>
                <div id="rq_job"></div>
                <div id="braille"></div>
                <button type="button" id="btn_build_subcatchments" data-subcatchment-action="build">Build</button>
            </form>
            <div id="subcatchments_stacktrace_panel"></div>
            <small id="hint_build_subcatchments"></small><p id="subcatchment_map_status"></p>
            <div id="sub_legend"></div>
            <input type="radio" id="sub_cmap_radio_dom_lc">
            <input type="radio" id="sub_cmap_radio_dom_soil">
            <input type="radio" id="sub_cmap_radio_slope">
            <input type="radio" id="sub_cmap_radio_aspect">
            <input type="radio" id="sub_cmap_radio_rangeland_cover">
        `;

        HTMLCanvasElement.prototype.getContext = jest.fn(() => ({
            createImageData: (width, height) => ({ data: new Uint8ClampedArray(width * height * 4) }),
            putImageData: jest.fn(),
        }));

        await import("../dom.js");
        await import("../forms.js");
        await import("../utils.js");

        global.createColormap = jest.fn(() => ({ map: jest.fn(() => "#ff0000") }));
        global.render_legend = jest.fn();
        const emitter = {
            on: jest.fn(),
            once: jest.fn(),
            off: jest.fn(),
            emit: jest.fn(),
            listenerCount: jest.fn(() => 0),
        };
        global.WCEvents = {
            createEmitter: jest.fn(() => emitter),
            useEventMap: jest.fn((eventsList, baseEmitter) => baseEmitter),
        };

        requestMock = jest.fn(() => Promise.resolve({ body: {} }));
        postJsonMock = jest.fn(() => Promise.resolve({ body: { records: [] } }));

        global.WCHttp = {
            request: requestMock,
            getJson: requestMock,
            postJsonWithSessionToken: postJsonMock,
            isHttpError: jest.fn().mockReturnValue(false),
        };
        global.WCForms = {
            serializeForm: jest.fn(() => ({
                pkcsa: "-1",
                pkcsa_en: "-1",
                mofe_target_length: "80",
                mofe_max_ofes: "9",
                mofe_buffer: true,
                mofe_buffer_length: "35",
            })),
        };

        ({ base: baseInstance } = createControlBaseStub({
            pushResponseStacktrace: jest.fn(),
            pushErrorStacktrace: jest.fn(),
            triggerEvent: jest.fn(),
            attach_status_stream: jest.fn(),
            connect_status_stream: jest.fn(),
            disconnect_status_stream: jest.fn(),
            reset_panel_state: jest.fn(),
            set_rq_job_id: jest.fn(),
        }));
        global.controlBase = jest.fn(() => Object.assign({}, baseInstance));

        layers = [];
        mapStub = {
            addLayer: jest.fn((layer) => {
                layers.push(layer);
            }),
            removeLayer: jest.fn((layer) => {
                layers = layers.filter((item) => item !== layer);
            }),
            hasLayer: jest.fn((layer) => layers.indexOf(layer) !== -1),
            registerOverlay: jest.fn(),
            unregisterOverlay: jest.fn(),
            clearFindFlashCache: jest.fn(),
            ctrls: {
                addOverlay: jest.fn(),
                removeLayer: jest.fn(),
            },
            sub_legend: {
                html: jest.fn(),
            },
            subQuery: jest.fn(),
        };
        global.MapController = {
            getInstance: jest.fn(() => mapStub),
        };

        function GeoJsonLayer(props) {
            this.props = props || {};
            this.id = props ? props.id : undefined;
        }
        function TextLayer(props) {
            this.props = props || {};
            this.id = props ? props.id : undefined;
        }
        function BitmapLayer(props) {
            this.props = props || {};
            this.id = props ? props.id : undefined;
        }
        global.deck = {
            GeoJsonLayer,
            TextLayer,
            BitmapLayer,
        };

        global.url_for_run = jest.fn((path, options) => {
            var prefix = options && options.prefix ? options.prefix.replace(/\/+$/, "") : "";
            var base = `${prefix}/runs/test/cfg/${path}`;
            return prefix ? base : `/runs/test/cfg/${path}`;
        });

        window.history.pushState({}, "", "/runs/test/cfg/");

        await import("../subcatchments_gl.js");
    });

    afterEach(() => {
        delete window.SubcatchmentDelineation;
        delete global.WCHttp;
        delete global.WCEvents;
        delete global.controlBase;
        delete global.MapController;
        delete global.deck;
        delete global.createColormap;
        delete global.render_legend;
        delete global.url_for_run;
        if (global.ChannelDelineation) {
            delete global.ChannelDelineation;
        }
        if (global.Wepp) {
            delete global.Wepp;
        }
        if (global.WCDom) {
            delete global.WCDom;
        }
        if (global.WCForms) {
            delete global.WCForms;
        }
    });

    test("show loads subcatchments and registers overlays", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        requestMock.mockResolvedValueOnce({
            body: {
                type: "FeatureCollection",
                features: [
                    {
                        type: "Feature",
                        properties: { TopazID: 1 },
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
            },
        });

        await sub.show();

        expect(requestMock).toHaveBeenCalledWith(
            "/runs/test/cfg/resources/subcatchments.json",
            expect.objectContaining({ params: expect.any(Object) }),
        );
        expect(mapStub.registerOverlay).toHaveBeenCalledWith(expect.any(Object), "Subcatchments");
        expect(mapStub.registerOverlay).toHaveBeenCalledWith(expect.any(Object), "Subcatchment Labels");
        expect(mapStub.addLayer).toHaveBeenCalledWith(expect.any(Object));
        expect(mapStub.clearFindFlashCache).toHaveBeenCalledWith("subcatchments");
        expect(sub.glLayer).toBeTruthy();
    });

    test("build posts payload and sets job id", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        postJsonMock.mockResolvedValueOnce({
            body: { job_id: "job-123" },
        });

        await sub.build();

        expect(baseInstance.reset_panel_state).toHaveBeenCalledWith(
            sub,
            expect.objectContaining({ taskMessage: "Building Subcatchments" }),
        );
        expect(baseInstance.connect_status_stream).toHaveBeenCalledWith(sub);
        expect(postJsonMock).toHaveBeenCalledWith(
            "/rq-engine/api/runs/test/cfg/build-subcatchments-and-abstract-watershed",
            {
                pkcsa: "-1",
                pkcsa_en: "-1",
                mofe_target_length: "80",
                mofe_max_ofes: "9",
                mofe_buffer: true,
                mofe_buffer_length: "35",
            },
            expect.objectContaining({ form: expect.any(HTMLFormElement) }),
        );
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(sub, "job-123");
    });

    test("build handles message-only responses without undefined job id", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        postJsonMock.mockResolvedValueOnce({
            body: { message: "Set subcatchment inputs for batch processing" },
        });

        await sub.build();

        const statusElement = document.querySelector("#build_subcatchments_form #status");
        expect(statusElement.textContent).toContain("Set subcatchment inputs for batch processing");
        expect(statusElement.textContent).not.toContain("undefined");
        expect(baseInstance.set_rq_job_id).toHaveBeenCalledWith(sub, null);
    });

    test("build pushes stacktrace for malformed response payloads", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        postJsonMock.mockResolvedValueOnce({
            body: { unexpected: true },
        });

        const response = await sub.build();

        expect(response).toEqual({ unexpected: true });
        expect(baseInstance.pushResponseStacktrace).toHaveBeenCalledWith(sub, { unexpected: true });
        expect(baseInstance.set_rq_job_id).not.toHaveBeenCalled();
    });

    test("hover labels render when subcatchment labels are hidden", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        requestMock.mockResolvedValueOnce({
            body: {
                type: "FeatureCollection",
                features: [{
                    type: "Feature",
                    properties: { TopazID: 321 },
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
            },
        });

        await sub.show();

        mapStub.addLayer.mockClear();
        mapStub.hasLayer.mockImplementation((layer) => layer === sub.glLayer);

        const hoverHandler = sub.glLayer.props.onHover;
        hoverHandler({ object: { properties: { TopazID: 321 } }, x: 120, y: 80 });

        expect(sub.state.hoverLabelLayer).toBeTruthy();
        expect(mapStub.addLayer).toHaveBeenCalledWith(sub.state.hoverLabelLayer, { skipRefresh: true });
    });

    test("hover labels are suppressed when the labels overlay is visible", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        requestMock.mockResolvedValueOnce({
            body: {
                type: "FeatureCollection",
                features: [{
                    type: "Feature",
                    properties: { TopazID: 555 },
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
            },
        });

        await sub.show();

        mapStub.addLayer.mockClear();
        mapStub.hasLayer.mockImplementation((layer) => layer === sub.state.labelLayer);

        const hoverHandler = sub.glLayer.props.onHover;
        hoverHandler({ object: { properties: { TopazID: 555 } }, x: 120, y: 80 });

        expect(sub.state.hoverLabelLayer).toBeNull();
        expect(mapStub.addLayer).not.toHaveBeenCalled();
    });

    test("setColorMap slp_asp maps to slope normalization", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        requestMock
            .mockResolvedValueOnce({
                body: {
                    type: "FeatureCollection",
                    features: [
                        {
                            type: "Feature",
                            properties: { TopazID: 1 },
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
                },
            })
            .mockResolvedValueOnce({
                body: {
                    "1": { slope_scalar: 0.25, aspect: 180 },
                },
            });

        await sub.show();
        sub.setColorMap("slp_asp");
        await flushPromises();

        const mapper = sub.state.colorMappers.slopeAspect;
        sub.glLayer.props.getFillColor({ properties: { TopazID: 1 } });

        expect(sub.state.cmapMode).toBe("slope");
        expect(mapper.map).toHaveBeenCalledWith(0.25);
    });

    test("setColorMap aspect uses hue wheel colors", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        requestMock
            .mockResolvedValueOnce({
                body: {
                    type: "FeatureCollection",
                    features: [
                        {
                            type: "Feature",
                            properties: { TopazID: 1 },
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
                },
            })
            .mockResolvedValueOnce({
                body: {
                    "1": { slope_scalar: 0.25, aspect: 180 },
                },
            });

        await sub.show();
        sub.setColorMap("aspect");
        await flushPromises();

        const mapper = sub.state.colorMappers.slopeAspect;
        const color = sub.glLayer.props.getFillColor({ properties: { TopazID: 1 } });

        expect(sub.state.cmapMode).toBe("aspect");
        expect(mapper.map).not.toHaveBeenCalled();
        expect(color).toEqual([55, 255, 255, 230]);
    });

    test("completion events are idempotent and trigger report wiring", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();
        sub.show = jest.fn(() => Promise.resolve());
        sub.report = jest.fn(() => Promise.resolve());
        sub.enableColorMap = jest.fn();

        const channelShow = jest.fn();
        global.ChannelDelineation = { getInstance: jest.fn(() => ({ show: channelShow })) };
        const updatePhosphorus = jest.fn();
        global.Wepp = { getInstance: jest.fn(() => ({ updatePhosphorus })) };

        sub.triggerEvent("BUILD_SUBCATCHMENTS_TASK_COMPLETED", {});
        sub.triggerEvent("BUILD_SUBCATCHMENTS_TASK_COMPLETED", {});

        expect(sub.show).toHaveBeenCalledTimes(1);
        expect(channelShow).toHaveBeenCalledTimes(1);

        sub.triggerEvent("WATERSHED_ABSTRACTION_TASK_COMPLETED", {});
        sub.triggerEvent("WATERSHED_ABSTRACTION_TASK_COMPLETED", {});

        expect(sub.report).toHaveBeenCalledTimes(1);
        expect(baseInstance.disconnect_status_stream).toHaveBeenCalledWith(sub);
        expect(sub.enableColorMap).toHaveBeenCalledWith("slope");
        expect(updatePhosphorus).toHaveBeenCalled();
        expect(sub.show).toHaveBeenCalledTimes(1);
    });

    test("updateLayerAvailability enables preflight-gated radios", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();

        const slope = document.getElementById("sub_cmap_radio_slope");
        const aspect = document.getElementById("sub_cmap_radio_aspect");
        const domLc = document.getElementById("sub_cmap_radio_dom_lc");
        const domSoil = document.getElementById("sub_cmap_radio_dom_soil");
        const rangeland = document.getElementById("sub_cmap_radio_rangeland_cover");
        slope.disabled = true;
        aspect.disabled = true;
        domLc.disabled = true;
        domSoil.disabled = true;
        rangeland.disabled = true;

        window.lastPreflightChecklist = {
            subcatchments: true,
            landuse: true,
            rangeland_cover: true,
            soils: true,
        };

        sub.updateLayerAvailability();

        expect(slope.disabled).toBe(false);
        expect(aspect.disabled).toBe(false);
        expect(domLc.disabled).toBe(false);
        expect(domSoil.disabled).toBe(false);
        expect(rangeland.disabled).toBe(false);
    });

    test("watershed completion loads subcatchments when build completion was not seen", async () => {
        const sub = window.SubcatchmentDelineation.getInstance();
        sub.show = jest.fn(() => Promise.resolve());
        sub.report = jest.fn(() => Promise.resolve());
        sub.enableColorMap = jest.fn();

        sub._completion_seen = {
            BUILD_SUBCATCHMENTS_TASK_COMPLETED: false,
            WATERSHED_ABSTRACTION_TASK_COMPLETED: false,
        };

        sub.triggerEvent("WATERSHED_ABSTRACTION_TASK_COMPLETED", {});

        expect(sub.show).toHaveBeenCalledTimes(1);
        expect(sub.report).toHaveBeenCalledTimes(1);
    });

    test.each([
        ["2010-01-01T00:00:00Z", 1],
        [new Date(Math.floor(window.performance.timeOrigin / 1000) * 1000).toISOString(), 2],
        ["2099-01-01T00:00:00Z", 2],
    ])
    ("bootstrap treats a polled job ending at %s as historical only before page load", (ended_at, calls) => {
        const sub = window.SubcatchmentDelineation.getInstance();
        sub.show = jest.fn();
        sub.report = jest.fn();
        sub.enableColorMap = jest.fn();
        sub.bootstrap({
            jobIds: { build_subcatchments_and_abstract_watershed_rq: "tracked" },
            data: { watershed: { hasSubcatchments: true } }
        });
        sub.triggerEvent("WATERSHED_ABSTRACTION_TASK_COMPLETED", {
            source: "poll", job_id: "tracked", status: { status: "finished", ended_at }
        });
        expect(sub.show).toHaveBeenCalledTimes(calls);
    });

    test.each([true, false])("map error and report remain visible (report first %s)", async (reportFirst) => {
        const sub = window.SubcatchmentDelineation.getInstance();
        const info = document.querySelector("#build_subcatchments_form #info");
        sub.pushResponseStacktrace.mockImplementation((self, response, options) => {
            if (!options?.preserveSummary) {
                info.textContent = "Map error";
            }
        });
        function report() {
            requestMock.mockResolvedValueOnce({ body: "<p>Watershed summary</p>" });
            return sub.report();
        }
        if (reportFirst) {
            await report();
        }
        requestMock.mockRejectedValueOnce({ status: 403, body: { error: { message: "Forbidden" } } });
        await sub.show({ isCurrentBuild: () => true });
        if (!reportFirst) {
            await report();
        }
        expect(info.textContent).toContain("Watershed summary");
        expect(document.getElementById("subcatchment_map_status").textContent).toContain("403");
    });

    const missingMap = { status: 404, body: { error: { code: "delineation_map_unavailable" } } };

    test("abstraction starts one refresh and leaves the report independent while waiting", async () => {
        jest.useFakeTimers();
        try {
            const sub = window.SubcatchmentDelineation.getInstance();
            sub.report = jest.fn();
            sub.enableColorMap = jest.fn();
            const channelShow = jest.fn();
            global.ChannelDelineation = { getInstance: () => ({ show: channelShow }) };
            const data = { type: "FeatureCollection", features: [] };
            requestMock.mockRejectedValueOnce(missingMap).mockResolvedValueOnce({ body: data });
            sub.triggerEvent("WATERSHED_ABSTRACTION_TASK_COMPLETED", {});
            await jest.advanceTimersByTimeAsync(999);
            expect(sub.report).toHaveBeenCalledTimes(1);
            expect(document.getElementById("subcatchment_map_status").textContent).toContain("Waiting");
            sub.triggerEvent("BUILD_SUBCATCHMENTS_TASK_COMPLETED", {});
            expect(requestMock).toHaveBeenCalledTimes(1);
            await jest.runAllTimersAsync();
            expect(sub.state.data).toBe(data);
            expect(requestMock).toHaveBeenCalledTimes(2);
            expect(channelShow).toHaveBeenCalledTimes(1);
            expect(document.getElementById("subcatchment_map_status").textContent).toBe("");
        } finally {
            jest.useRealTimers();
        }
    });

    test("missing map stops after 31 seconds and asks to reload", async () => {
        jest.useFakeTimers();
        try {
            const sub = window.SubcatchmentDelineation.getInstance();
            requestMock.mockRejectedValue(missingMap);
            const start = Date.now();
            sub.triggerEvent("BUILD_SUBCATCHMENTS_TASK_COMPLETED", {});
            await jest.runAllTimersAsync();
            expect(requestMock.mock.calls.map(([, opts]) => opts.params._ - start))
                .toEqual([0, 1000, 3000, 7000, 15000, 31000]);
            expect(document.getElementById("subcatchment_map_status").textContent).toContain("Reload");
            expect(sub.state.data).toBeNull();
        } finally {
            jest.useRealTimers();
        }
    });

    test.each([[false, missingMap], [true, { status: 404 }], [true, { ...missingMap, status: 403 }]])
    ("single read for ordinary loads or unrelated errors (completion %s)", async (completion, error) => {
        const sub = window.SubcatchmentDelineation.getInstance();
        requestMock.mockRejectedValueOnce(error);
        await sub.show(completion ? { isCurrentBuild: () => true } : {});
        expect(requestMock).toHaveBeenCalledTimes(1);
        expect(baseInstance.pushResponseStacktrace).toHaveBeenCalled();
    });

    test("a replaced job cannot resume pending map reads", async () => {
        jest.useFakeTimers();
        try {
            const sub = window.SubcatchmentDelineation.getInstance();
            requestMock.mockRejectedValueOnce(missingMap);
            sub.triggerEvent("BUILD_SUBCATCHMENTS_TASK_COMPLETED", {});
            await jest.advanceTimersByTimeAsync(0);
            sub.rq_job_id = "replacement";
            await jest.runAllTimersAsync();
            expect(requestMock).toHaveBeenCalledTimes(1);
            expect(document.getElementById("subcatchment_map_status").textContent).toBe("");
        } finally {
            jest.useRealTimers();
        }
    });
});
