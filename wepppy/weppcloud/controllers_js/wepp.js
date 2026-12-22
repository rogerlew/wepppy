/* ----------------------------------------------------------------------------
 * Wepp
 * ----------------------------------------------------------------------------
 */
var Wepp = (function () {
    var instance;

    function ensureHelpers() {
        var dom = window.WCDom;
        var forms = window.WCForms;
        var http = window.WCHttp;
        var events = window.WCEvents;

        if (!dom || typeof dom.qs !== "function" || typeof dom.ensureElement !== "function" || typeof dom.delegate !== "function") {
            throw new Error("Wepp controller requires WCDom helpers.");
        }
        if (!forms || typeof forms.serializeForm !== "function") {
            throw new Error("Wepp controller requires WCForms helpers.");
        }
        if (!http || typeof http.request !== "function") {
            throw new Error("Wepp controller requires WCHttp helpers.");
        }
        if (typeof http.postJsonWithSessionToken !== "function") {
            throw new Error("Wepp controller requires WCHttp.postJsonWithSessionToken.");
        }
        if (!events || typeof events.createEmitter !== "function") {
            throw new Error("Wepp controller requires WCEvents helpers.");
        }

        return { dom: dom, forms: forms, http: http, events: events };
    }

    function createLegacyAdapter(element) {
        if (!element) {
            return {
                element: element,
                length: 0,
                show: function () {},
                hide: function () {},
                text: function () {},
                html: function () {},
                append: function () {},
                empty: function () {}
            };
        }

        return {
            element: element,
            length: 1,
            show: function () {
                element.hidden = false;
                if (element.style.display === "none") {
                    element.style.removeProperty("display");
                }
            },
            hide: function () {
                element.hidden = true;
                element.style.display = "none";
            },
            text: function (value) {
                if (value === undefined) {
                    return element.textContent;
                }
                element.textContent = value === null ? "" : String(value);
            },
            html: function (value) {
                if (value === undefined) {
                    return element.innerHTML;
                }
                element.innerHTML = value === null ? "" : String(value);
            },
            append: function (content) {
                if (content === null || content === undefined) {
                    return;
                }
                if (typeof content === "string") {
                    element.insertAdjacentHTML("beforeend", content);
                } else if (content instanceof window.Node) {
                    element.appendChild(content);
                }
            },
            empty: function () {
                element.textContent = "";
            }
        };
    }

    function toResponsePayload(http, error) {
        function coerceBody(raw) {
            if (!raw) {
                return null;
            }
            if (typeof raw === "string") {
                try {
                    return JSON.parse(raw);
                } catch (err) {
                    return raw;
                }
            }
            return raw;
        }

        function normalizeErrorValue(value) {
            if (value === undefined || value === null) {
                return null;
            }
            if (typeof value === "string") {
                return value;
            }
            if (Array.isArray(value)) {
                return value.map(function (item) { return item === undefined || item === null ? "" : String(item); }).join("\n");
            }
            if (typeof value === "object") {
                if (typeof value.message === "string") {
                    return value.message;
                }
                if (typeof value.detail === "string") {
                    return value.detail;
                }
                if (typeof value.details === "string") {
                    return value.details;
                }
                if (value.details !== undefined) {
                    return normalizeErrorValue(value.details);
                }
                try {
                    return JSON.stringify(value);
                } catch (err) {
                    return String(value);
                }
            }
            return String(value);
        }

        function formatErrorList(errors) {
            if (!Array.isArray(errors)) {
                return null;
            }
            var parts = [];
            errors.forEach(function (entry) {
                if (entry === undefined || entry === null) {
                    return;
                }
                if (typeof entry === "string") {
                    parts.push(entry);
                    return;
                }
                if (typeof entry.message === "string") {
                    parts.push(entry.message);
                    return;
                }
                if (typeof entry.detail === "string") {
                    parts.push(entry.detail);
                    return;
                }
                if (typeof entry.code === "string") {
                    parts.push(entry.code);
                    return;
                }
                try {
                    parts.push(JSON.stringify(entry));
                } catch (err) {
                    parts.push(String(entry));
                }
            });
            return parts.length ? parts.join("\n") : null;
        }

        var body = coerceBody(error && error.body ? error.body : null);

        if (body && typeof body === "object") {
            if (body.error !== undefined || body.errors !== undefined) {
                return body;
            }
            var fallbackMessage = normalizeErrorValue(body.message || body.detail);
            var errorList = formatErrorList(body.errors);
            if (fallbackMessage || errorList) {
                return {
                    error: {
                        message: fallbackMessage || errorList || "Request failed",
                        details: body.details !== undefined ? body.details : undefined
                    },
                    errors: body.errors
                };
            }
        } else if (typeof body === "string" && body) {
            return { error: { message: body } };
        }

        if (error && typeof error === "object" && (error.error !== undefined || error.errors !== undefined)) {
            return error;
        }

        if (http && typeof http.isHttpError === "function" && http.isHttpError(error)) {
            var detail = error && (error.detail || error.message);
            if (detail && typeof detail === "object" && (detail.error !== undefined || detail.errors !== undefined)) {
                return detail;
            }
            return { error: { message: normalizeErrorValue(detail) || "Request failed" } };
        }

        return { error: { message: (error && error.message) || "Request failed" } };
    }

    function createInstance() {
        var helpers = ensureHelpers();
        var dom = helpers.dom;
        var forms = helpers.forms;
        var http = helpers.http;
        var events = helpers.events;

        var wepp = controlBase();
        var weppEvents = null;

        if (events && typeof events.createEmitter === "function") {
            var emitterBase = events.createEmitter();
            if (typeof events.useEventMap === "function") {
                weppEvents = events.useEventMap([
                    "wepp:run:started",
                    "wepp:run:queued",
                    "wepp:run:completed",
                    "wepp:run:error",
                    "wepp:run_watershed:started",
                    "wepp:run_watershed:queued",
                    "wepp:run_watershed:completed",
                    "wepp:run_watershed:error",
                    "wepp:prep_only:started",
                    "wepp:prep_only:queued",
                    "wepp:prep_only:completed",
                    "wepp:prep_only:error",
                    "wepp:report:loaded"
                ], emitterBase);
            } else {
                weppEvents = emitterBase;
            }
        }

        var formElement = dom.ensureElement("#wepp_form", "WEPP form not found.");
        var infoElement = dom.qs("#wepp_form #info");
        var statusElement = dom.qs("#wepp_form #status");
        var stacktraceElement = dom.qs("#wepp_form #stacktrace");
        var rqJobElement = dom.qs("#wepp_form #rq_job");
        var hintElement = dom.qs("#hint_run_wepp");
        var swatHintElement = dom.qs("#hint_run_swat");
        var swatExecButton = formElement ? formElement.querySelector('[data-wepp-action="run-swat"]') : null;
        var hasSwatControls = Boolean(swatHintElement || swatExecButton);
        var resultsContainer = dom.qs("#wepp-results");
        var revegSelect = dom.qs("#reveg_scenario");
        var coverTransformContainer = dom.qs("#user_defined_cover_transform_container");

        var infoAdapter = createLegacyAdapter(infoElement);
        var statusAdapter = createLegacyAdapter(statusElement);
        var stacktraceAdapter = createLegacyAdapter(stacktraceElement);
        var rqJobAdapter = createLegacyAdapter(rqJobElement);
        var hintAdapter = createLegacyAdapter(hintElement);
        var swatHintAdapter = createLegacyAdapter(swatHintElement);

        wepp.form = formElement;
        wepp.info = infoAdapter;
        wepp.status = statusAdapter;
        wepp.stacktrace = stacktraceAdapter;
        wepp.rq_job = rqJobAdapter;
        wepp.hint = hintAdapter;
        wepp.command_btn_id = "btn_run_wepp";
        wepp.resultsContainer = resultsContainer;
        wepp.hasSwatControls = hasSwatControls;

        wepp.statusPanelEl = dom.qs("#wepp_status_panel");
        wepp.stacktracePanelEl = dom.qs("#wepp_stacktrace_panel");
        wepp.statusSpinnerEl = wepp.statusPanelEl ? wepp.statusPanelEl.querySelector("#braille") : null;
        wepp.statusStream = null;
        wepp._swatStatusStream = null;
        wepp._swatStatusPanelEl = null;
        wepp._delegates = [];

        if (weppEvents) {
            wepp.events = weppEvents;
        }

        wepp.appendStatus = function (message, meta) {
            if (!message) {
                return;
            }
            if (wepp.statusStream && typeof wepp.statusStream.append === "function") {
                wepp.statusStream.append(message, meta || null);
            } else if (statusAdapter && typeof statusAdapter.text === "function") {
                statusAdapter.text(message);
            } else if (statusElement) {
                statusElement.textContent = message;
            }
        };

        var statusStreamConfig = {
            element: wepp.statusPanelEl,
            runId: window.runid || window.runId || null,
            stacktrace: wepp.stacktracePanelEl ? { element: wepp.stacktracePanelEl } : null,
            spinner: wepp.statusSpinnerEl,
            logLimit: 400
        };

        function ensureWeppStatusStream() {
            if (!wepp.statusStream) {
                wepp.attach_status_stream(wepp, Object.assign({}, statusStreamConfig, { channel: "wepp" }));
            }
        }

        function ensureSwatStatusStream() {
            if (wepp._swatStatusStream) {
                return wepp._swatStatusStream;
            }
            if (typeof window === "undefined" || typeof window.StatusStream === "undefined") {
                return null;
            }

            var hostElement = wepp.statusPanelEl || formElement;
            if (!hostElement || typeof document === "undefined") {
                return null;
            }

            var panel = document.createElement("div");
            panel.setAttribute("data-status-panel", "");
            panel.style.display = "none";

            var logNode = document.createElement("div");
            logNode.setAttribute("data-status-log", "");
            panel.appendChild(logNode);
            hostElement.appendChild(panel);

            var swatStream = window.StatusStream.attach({
                element: panel,
                logElement: logNode,
                channel: "swat",
                runId: statusStreamConfig.runId,
                logLimit: statusStreamConfig.logLimit,
                stacktrace: statusStreamConfig.stacktrace,
                autoConnect: false,
                onAppend: function (detail) {
                    var message = detail && detail.raw !== undefined ? detail.raw : detail ? detail.message : "";
                    if (message) {
                        wepp.appendStatus(message, detail && detail.meta ? detail.meta : null);
                    }
                },
                onTrigger: function (detail) {
                    if (detail && detail.event) {
                        wepp.triggerEvent(detail.event, detail);
                    }
                }
            });

            wepp._swatStatusStream = swatStream;
            wepp._swatStatusPanelEl = panel;
            return swatStream;
        }

        function connectSwatStatusStream() {
            if (wepp._swatStatusStream && typeof wepp._swatStatusStream.connect === "function") {
                wepp._swatStatusStream.connect();
            }
        }

        function disconnectSwatStatusStream() {
            if (wepp._swatStatusStream && typeof wepp._swatStatusStream.disconnect === "function") {
                wepp._swatStatusStream.disconnect();
            }
        }

        ensureWeppStatusStream();

        wepp._completion_seen = false;
        wepp._prep_completion_seen = false;
        wepp._swat_completion_seen = false;
        wepp._active_wepp_run_event = "run";

        function setActiveWeppRunEvent(eventName) {
            if (eventName === "run_watershed") {
                wepp._active_wepp_run_event = "run_watershed";
                return;
            }
            if (eventName === "prep_only") {
                wepp._active_wepp_run_event = "prep_only";
                return;
            }
            wepp._active_wepp_run_event = "run";
        }

        function applyJobKeyCompletionHint(jobKey) {
            var normalizedJobKey = jobKey ? String(jobKey).trim() : "";
            if (!normalizedJobKey) {
                return null;
            }
            if (normalizedJobKey === "prep_wepp_watershed_rq") {
                setActiveWeppRunEvent("prep_only");
                return "WEPP_PREP_TASK_COMPLETED";
            }
            if (normalizedJobKey === "run_swat_rq" || normalizedJobKey === "run_swat_noprep_rq") {
                return "SWAT_RUN_TASK_COMPLETED";
            }
            if (normalizedJobKey === "run_wepp_watershed_rq" || normalizedJobKey === "run_wepp_watershed_noprep_rq") {
                setActiveWeppRunEvent("run_watershed");
                return "WEPP_RUN_TASK_COMPLETED";
            }
            if (normalizedJobKey === "run_wepp_rq" || normalizedJobKey === "run_wepp_noprep_rq") {
                setActiveWeppRunEvent("run");
                return "WEPP_RUN_TASK_COMPLETED";
            }
            return null;
        }

        function emitActiveWeppCompletion(payload) {
            if (!weppEvents || typeof weppEvents.emit !== "function") {
                return;
            }
            var completionPayload = payload || {};
            if (wepp._active_wepp_run_event === "run_watershed") {
                weppEvents.emit("wepp:run_watershed:completed", completionPayload);
                return;
            }
            if (wepp._active_wepp_run_event === "prep_only") {
                weppEvents.emit("wepp:prep_only:completed", completionPayload);
                return;
            }
            weppEvents.emit("wepp:run:completed", completionPayload);
        }

        function resetCompletionSeen() {
            wepp._completion_seen = false;
        }

        function resetPrepCompletionSeen() {
            wepp._prep_completion_seen = false;
        }

        function resetSwatCompletionSeen() {
            wepp._swat_completion_seen = false;
        }

        var baseTriggerEvent = wepp.triggerEvent.bind(wepp);
        wepp.triggerEvent = function (eventName, payload) {
            var normalized = eventName ? String(eventName).toUpperCase() : "";
            if (normalized === "WEPP_RUN_TASK_COMPLETED") {
                if (wepp._completion_seen) {
                    return baseTriggerEvent(eventName, payload);
                }
                wepp._completion_seen = true;
                wepp.disconnect_status_stream(wepp);
                wepp.report();
                try {
                    Observed.getInstance().onWeppRunCompleted();
                } catch (err) {
                    console.warn("[WEPP] Observed controller notification failed", err);
                }
                emitActiveWeppCompletion(payload || {});
            }
            if (normalized === "WEPP_PREP_TASK_COMPLETED") {
                if (wepp._prep_completion_seen) {
                    return baseTriggerEvent(eventName, payload);
                }
                wepp._prep_completion_seen = true;
                wepp.disconnect_status_stream(wepp);
                if (statusAdapter && typeof statusAdapter.html === "function") {
                    statusAdapter.html("WEPP prep-only input generation completed.");
                }
                wepp.appendStatus("WEPP prep-only input generation completed.");
                emitActiveWeppCompletion(payload || {});
            }
            if (normalized === "SWAT_RUN_TASK_COMPLETED") {
                if (wepp._swat_completion_seen) {
                    return baseTriggerEvent(eventName, payload);
                }
                wepp._swat_completion_seen = true;
                disconnectSwatStatusStream();
                if (statusAdapter && typeof statusAdapter.html === "function") {
                    statusAdapter.html("SWAT run completed.");
                }
                wepp.appendStatus("SWAT run completed.");
                ensureWeppStatusStream();
            }

            return baseTriggerEvent(eventName, payload);
        };

        wepp.hideStacktrace = function () {
            if (stacktraceAdapter && typeof stacktraceAdapter.hide === "function") {
                stacktraceAdapter.hide();
            } else if (stacktraceElement) {
                stacktraceElement.hidden = true;
                stacktraceElement.style.display = "none";
            }
        };

        wepp.surf_runoff = dom.qs("#wepp_form #surf_runoff");
        wepp.lateral_flow = dom.qs("#wepp_form #lateral_flow");
        wepp.baseflow = dom.qs("#wepp_form #baseflow");
        wepp.sediment = dom.qs("#wepp_form #sediment");
        wepp.channel_critical_shear = dom.qs("#wepp_form #channel_critical_shear");

        wepp.addChannelCriticalShear = function (value) {
            if (!wepp.channel_critical_shear) {
                return;
            }
            var option = new Option("User Defined: CS = " + value, value, true, true);
            wepp.channel_critical_shear.appendChild(option);
        };

        var pollutants = dom.qs("[data-pollutant-modes]", formElement)
            ? window.WeppPollutants(formElement, dom) : null;
        var pendingHourly;

        function syncSedimentTracing() {
            var card = formElement.querySelector("[data-tracing-binary]");
            if (!card) { return; }
            var binary = formElement.querySelector("#wepp_bin");
            card.hidden = !binary || binary.value !== card.dataset.tracingBinary;
            card.querySelector("[data-trace-cutoff]").hidden = !card.querySelector("#trace_hillslope_sediment").checked;
        }

        function buildPayload(action) {
            var payload = forms.serializeForm(formElement, { format: "json" }) || {};
            var card = formElement.querySelector("[data-tracing-binary]");
            if (!card || card.hidden || action === "checkout" || action === "swat") {
                delete payload.trace_hillslope_sediment;
            }
            if (!payload.trace_hillslope_sediment) {
                delete payload.hillslope_event_threshold_kg;
            }
            return pollutants ? pollutants.build(payload, action) : payload;
        }

        function submitPreparation(url, payload, options) {
            var request = http.postJsonWithSessionToken(url, payload, options);
            if (!pollutants) { return request; }
            return request.catch(function (error) {
                var issue = error.body && error.body.error;
                var token = issue && issue.details && issue.details.replace_spatial;
                if (error.status !== 409 || !token || issue.code !== "pollutants_spatial_confirmation_required") {
                    throw error;
                }
                if (!window.confirm("This preparation replaces committed per-hillslope pollutant edits with the project settings. Continue?")) {
                    return null;
                }
                var confirmed = Object.assign({}, payload);
                if (payload.pollutants) {
                    confirmed.pollutants = Object.assign({}, payload.pollutants, { replace_spatial: token });
                } else {
                    confirmed.replace_pollutant_spatial = token;
                }
                return http.postJsonWithSessionToken(url, confirmed, options);
            });
        }

        wepp.updatePhosphorus = function () {
            var version = pollutants && pollutants.legacyVersion();
            if (pollutants && version === null) { return; }
            http.getJson(url_for_run("query/wepp/phosphorus_opts/"))
                .then(function (response) {
                    if (!response || (pollutants && version !== pollutants.legacyVersion())) {
                        return;
                    }
                    if (response.surf_runoff !== null && wepp.surf_runoff) {
                        wepp.surf_runoff.value = Number(response.surf_runoff).toFixed(4);
                    }
                    if (response.lateral_flow !== null && wepp.lateral_flow) {
                        wepp.lateral_flow.value = Number(response.lateral_flow).toFixed(4);
                    }
                    if (response.baseflow !== null && wepp.baseflow) {
                        wepp.baseflow.value = Number(response.baseflow).toFixed(4);
                    }
                    if (response.sediment !== null && wepp.sediment) {
                        wepp.sediment.value = Number(response.sediment).toFixed(0);
                    }
                    wepp.appendStatus("Phosphorus defaults loaded from configuration.");
                })
                .catch(function (error) {
                    if (pollutants && version !== pollutants.legacyVersion()) { return; }
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        function syncAnisotropyControls(pending) {
            var section = dom.qs("[data-wepp-anisotropy]", formElement);
            if (!section) { return; }
            var enabled = section.dataset.multiOfe === "true" && section.dataset.hourly === "true";
            section.querySelectorAll("input").forEach(function (input) {
                input.disabled = Boolean(pending) || !enabled;
            });
        }

        wepp.set_run_wepp_routine = function (routine, state) {
            var anisotropySection = routine === "wepp_ui" ? dom.qs("[data-wepp-anisotropy]", formElement) : null;
            var hourlyCheckbox = anisotropySection ? dom.qs("#checkbox_hourly_seepage", formElement) : null;
            var checkboxWasDisabled = hourlyCheckbox ? hourlyCheckbox.disabled : false;
            if (anisotropySection) {
                syncAnisotropyControls(true);
                if (hourlyCheckbox) { hourlyCheckbox.disabled = true; }
            }
            var taskMsg = "Setting " + routine + " (" + state + ")";
            if (statusAdapter && typeof statusAdapter.html === "function") {
                statusAdapter.html(taskMsg + "...");
            }
            if (stacktraceAdapter && typeof stacktraceAdapter.text === "function") {
                stacktraceAdapter.text("");
            }
            wepp.appendStatus(taskMsg + "...");

            var request = http.postJson(url_for_run("tasks/set_run_wepp_routine/"), { routine: routine, state: state }, { form: formElement })
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    if (anisotropySection) {
                        anisotropySection.dataset.hourly = state ? "true" : "false";
                    }
                    var message = taskMsg + "... Success";
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    wepp.appendStatus(message);
                })
                .catch(function (error) {
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                })
                .finally(function () {
                    if (anisotropySection) {
                        if (hourlyCheckbox) {
                            hourlyCheckbox.checked = anisotropySection.dataset.hourly === "true";
                            var readonlyToggle = dom.qs('[data-project-toggle="readonly"]');
                            hourlyCheckbox.disabled = readonlyToggle ? Boolean(readonlyToggle.checked) : checkboxWasDisabled;
                        }
                        syncAnisotropyControls(false);
                        pendingHourly = null;
                    }
                });
            if (anisotropySection) { pendingHourly = request; }
            return request;
        };

        wepp.handleCoverTransformUpload = function (input) {
            if (!input || !input.files || input.files.length === 0) {
                return false;
            }

            var file = input.files[0];
            var formData = new FormData();
            formData.append("input_upload_cover_transform", file);

            http.requestWithSessionToken(url_for_run("tasks/upload-cover-transform", { prefix: "/rq-engine/api" }), {
                method: "POST",
                body: formData,
                form: formElement
            }).then(function () {
                console.log("[WEPP] Cover transform uploaded");
            }).catch(function (error) {
                wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
            });

            return true;
        };

        wepp.handleRevegetationScenarioChange = function (value) {
            if (!coverTransformContainer) {
                return;
            }
            if (value === "user_cover_transform") {
                if (dom.show) {
                    dom.show(coverTransformContainer);
                } else {
                    coverTransformContainer.hidden = false;
                    coverTransformContainer.style.removeProperty("display");
                }
            } else {
                if (dom.hide) {
                    dom.hide(coverTransformContainer);
                } else {
                    coverTransformContainer.hidden = true;
                    coverTransformContainer.style.display = "none";
                }
            }
        };

        function buildSwatPrintPrtPayload(element) {
            if (!element || typeof element.closest !== "function") {
                return null;
            }
            var row = element.closest("[data-swat-print-prt-row]");
            if (!row) {
                return null;
            }
            var objectName = row.getAttribute("data-swat-object");
            if (!objectName) {
                return null;
            }
            var payload = { object: objectName };
            var fields = row.querySelectorAll("[data-swat-print-prt-field]");
            fields.forEach(function (field) {
                var key = field.getAttribute("data-swat-print-prt-field");
                if (!key) {
                    return;
                }
                payload[key] = Boolean(field.checked);
            });
            return payload;
        }

        function buildSwatPrintPrtMetaPayload() {
            var payload = {};
            var fields = formElement ? formElement.querySelectorAll("[data-swat-print-prt-meta]") : [];
            fields.forEach(function (field) {
                if (!field || !field.name) {
                    return;
                }
                var key = field.name.replace("swat_print_prt_", "");
                if (!key) {
                    return;
                }
                payload[key] = field.value;
            });
            return payload;
        }

        wepp.updateSwatPrintPrt = function (payload) {
            if (!payload || !payload.object) {
                return;
            }
            var taskMsg = "Updating SWAT print.prt (" + payload.object + ")";
            if (statusAdapter && typeof statusAdapter.html === "function") {
                statusAdapter.html(taskMsg + "...");
            }
            wepp.appendStatus(taskMsg + "...");

            return http.postJsonWithSessionToken(
                url_for_run("swat/print-prt", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    var message = taskMsg + "... Success";
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    wepp.appendStatus(message);
                })
                .catch(function (error) {
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.updateSwatPrintPrtMeta = function (payload) {
            if (!payload) {
                return;
            }
            var taskMsg = "Updating SWAT print.prt header";
            if (statusAdapter && typeof statusAdapter.html === "function") {
                statusAdapter.html(taskMsg + "...");
            }
            wepp.appendStatus(taskMsg + "...");

            return http.postJsonWithSessionToken(
                url_for_run("swat/print-prt/meta", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    var message = taskMsg + "... Success";
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    wepp.appendStatus(message);
                })
                .catch(function (error) {
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.handleSwatPrintPrtChange = function (input) {
            var payload = buildSwatPrintPrtPayload(input);
            if (!payload) {
                return;
            }
            wepp.updateSwatPrintPrt(payload);
        };

        wepp.handleSwatPrintPrtMetaChange = function () {
            var payload = buildSwatPrintPrtMetaPayload();
            wepp.updateSwatPrintPrtMeta(payload);
        };

        wepp.run = function () {
            if (pollutants && pendingHourly) { return pendingHourly.then(wepp.run); }
            var payload = buildPayload("prepare");
            if (!payload) { return; }
            var taskMsg = "Submitting wepp run";

            wepp.reset_panel_state(wepp, {
                taskMessage: taskMsg,
                resultsTarget: resultsContainer,
                hintTarget: hintAdapter
            });

            resetCompletionSeen();
            resetPrepCompletionSeen();
            ensureWeppStatusStream();
            wepp.connect_status_stream(wepp);
            if (hasSwatControls) {
                resetSwatCompletionSeen();
                ensureSwatStatusStream();
                connectSwatStatusStream();
            }

            if (weppEvents && typeof weppEvents.emit === "function") {
                weppEvents.emit("wepp:run:started", { payload: payload });
            }
            setActiveWeppRunEvent("run");

            submitPreparation(
                url_for_run("run-wepp", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    if (result === null) {
                        wepp.appendStatus("Preparation canceled. Committed pollutant inputs were retained.");
                        return;
                    }
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    if (pollutants) { pollutants.saved(payload); }
                    var jobId = response && response.job_id ? String(response.job_id) : "";
                    var message = "";
                    if (jobId) {
                        message = "run_wepp_rq job submitted: " + jobId;
                    } else if (response && typeof response.message === "string" && response.message.trim()) {
                        message = response.message.trim();
                    } else {
                        message = "Run WEPP inputs updated.";
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    if (jobId) {
                        wepp.appendStatus(message, { job_id: jobId });
                        wepp.poll_completion_event = "WEPP_RUN_TASK_COMPLETED";
                        wepp.set_rq_job_id(wepp, jobId);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run:queued", { job_id: jobId, payload: payload });
                        }
                    } else {
                        wepp.appendStatus(message);
                        wepp.set_rq_job_id(wepp, null);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run:completed", { job_id: null, payload: payload });
                        }
                    }
                })
                .catch(function (error) {
                    if (weppEvents && typeof weppEvents.emit === "function") {
                        weppEvents.emit("wepp:run:error", toResponsePayload(http, error));
                    }
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.report = function () {
            var taskMsg = "Fetching Summary";
            var resultsHtml = "";

            if (infoAdapter && typeof infoAdapter.text === "function") {
                infoAdapter.text("");
            }
            if (statusAdapter && typeof statusAdapter.html === "function") {
                statusAdapter.html(taskMsg + "...");
            }
            if (stacktraceAdapter && typeof stacktraceAdapter.text === "function") {
                stacktraceAdapter.text("");
            }

            http.request(url_for_run("report/wepp/results/"))
                .then(function (result) {
                    var body = result && result.body;
                    if (typeof body === "string" && resultsContainer) {
                        resultsContainer.innerHTML = body;
                        resultsHtml = body;
                    }
                })
                .catch(function (error) {
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });

            http.request(url_for_run("report/wepp/run_summary/"))
                .then(function (result) {
                    var body = result && result.body;
                    if (typeof body === "string") {
                        if (infoAdapter && typeof infoAdapter.html === "function") {
                            infoAdapter.html(body);
                        } else if (infoElement) {
                            infoElement.innerHTML = body;
                        }
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(taskMsg + "... Success");
                    }
                    wepp.appendStatus(taskMsg + "... Success");
                    try {
                        Project.getInstance().set_preferred_units();
                    } catch (error) {
                        console.warn("[WEPP] Failed to apply preferred units", error);
                    }
                    if (weppEvents && typeof weppEvents.emit === "function") {
                        weppEvents.emit("wepp:report:loaded", {
                            summary: typeof body === "string" ? body : "",
                            results: resultsHtml
                        });
                    }
                })
                .catch(function (error) {
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.runWatershed = function () {
            var payload = buildPayload("reuse");
            if (!payload) { return; }
            var taskMsg = "Submitting WEPP watershed run";

            wepp.reset_panel_state(wepp, {
                taskMessage: taskMsg,
                resultsTarget: resultsContainer,
                hintTarget: hintAdapter
            });

            resetCompletionSeen();
            resetPrepCompletionSeen();
            ensureWeppStatusStream();
            wepp.connect_status_stream(wepp);
            if (hasSwatControls) {
                resetSwatCompletionSeen();
                ensureSwatStatusStream();
                connectSwatStatusStream();
            }

            if (weppEvents && typeof weppEvents.emit === "function") {
                weppEvents.emit("wepp:run_watershed:started", { payload: payload });
            }
            setActiveWeppRunEvent("run_watershed");

            http.postJsonWithSessionToken(
                url_for_run("run-wepp-watershed", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    var jobId = response && response.job_id ? String(response.job_id) : "";
                    var message = "";
                    if (jobId) {
                        message = "run_wepp_watershed_rq job submitted: " + jobId;
                    } else if (response && typeof response.message === "string" && response.message.trim()) {
                        message = response.message.trim();
                    } else {
                        message = "Run WEPP watershed inputs updated.";
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    if (jobId) {
                        wepp.appendStatus(message, { job_id: jobId });
                        wepp.poll_completion_event = "WEPP_RUN_TASK_COMPLETED";
                        wepp.set_rq_job_id(wepp, jobId);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run_watershed:queued", { job_id: jobId, payload: payload });
                        }
                    } else {
                        wepp.appendStatus(message);
                        wepp.set_rq_job_id(wepp, null);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run_watershed:completed", { job_id: null, payload: payload });
                        }
                    }
                })
                .catch(function (error) {
                    if (weppEvents && typeof weppEvents.emit === "function") {
                        weppEvents.emit("wepp:run_watershed:error", toResponsePayload(http, error));
                    }
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.prepWatershedOnly = function () {
            if (pollutants && pendingHourly) { return pendingHourly.then(wepp.prepWatershedOnly); }
            var payload = buildPayload("prepare");
            if (!payload) { return; }
            var taskMsg = "Submitting WEPP prep-only run";

            wepp.reset_panel_state(wepp, {
                taskMessage: taskMsg,
                resultsTarget: resultsContainer,
                hintTarget: hintAdapter
            });

            resetCompletionSeen();
            resetPrepCompletionSeen();
            ensureWeppStatusStream();
            wepp.connect_status_stream(wepp);

            if (weppEvents && typeof weppEvents.emit === "function") {
                weppEvents.emit("wepp:prep_only:started", { payload: payload });
            }
            setActiveWeppRunEvent("prep_only");

            submitPreparation(
                url_for_run("prep-wepp-watershed", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    if (result === null) {
                        wepp.appendStatus("Preparation canceled. Committed pollutant inputs were retained.");
                        return;
                    }
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    if (pollutants) { pollutants.saved(payload); }
                    var jobId = response && response.job_id ? String(response.job_id) : "";
                    var message = "";
                    if (jobId) {
                        message = "prep_wepp_watershed_rq job submitted: " + jobId;
                    } else if (response && typeof response.message === "string" && response.message.trim()) {
                        message = response.message.trim();
                    } else {
                        message = "Prep-only WEPP inputs updated.";
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    if (jobId) {
                        wepp.appendStatus(message, { job_id: jobId });
                        wepp.poll_completion_event = "WEPP_PREP_TASK_COMPLETED";
                        wepp.set_rq_job_id(wepp, jobId);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:prep_only:queued", { job_id: jobId, payload: payload });
                        }
                    } else {
                        wepp.appendStatus(message);
                        wepp.set_rq_job_id(wepp, null);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:prep_only:completed", { job_id: null, payload: payload });
                        }
                    }
                })
                .catch(function (error) {
                    if (weppEvents && typeof weppEvents.emit === "function") {
                        weppEvents.emit("wepp:prep_only:error", toResponsePayload(http, error));
                    }
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.runNoPrep = function () {
            var payload = buildPayload("checkout");
            if (!payload) { return; }
            var taskMsg = "Submitting WEPP no-prep run";

            wepp.reset_panel_state(wepp, {
                taskMessage: taskMsg,
                resultsTarget: resultsContainer,
                hintTarget: hintAdapter
            });

            resetCompletionSeen();
            resetPrepCompletionSeen();
            ensureWeppStatusStream();
            wepp.connect_status_stream(wepp);
            if (hasSwatControls) {
                resetSwatCompletionSeen();
                ensureSwatStatusStream();
                connectSwatStatusStream();
            }

            if (weppEvents && typeof weppEvents.emit === "function") {
                weppEvents.emit("wepp:run:started", { payload: payload });
            }
            setActiveWeppRunEvent("run");

            http.postJsonWithSessionToken(
                url_for_run("run-wepp-npprep", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    var jobId = response && response.job_id ? String(response.job_id) : "";
                    var message = "";
                    if (jobId) {
                        message = "run_wepp_noprep_rq job submitted: " + jobId;
                    } else if (response && typeof response.message === "string" && response.message.trim()) {
                        message = response.message.trim();
                    } else {
                        message = "Run WEPP no-prep inputs updated.";
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    if (jobId) {
                        wepp.appendStatus(message, { job_id: jobId });
                        wepp.poll_completion_event = "WEPP_RUN_TASK_COMPLETED";
                        wepp.set_rq_job_id(wepp, jobId);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run:queued", { job_id: jobId, payload: payload });
                        }
                    } else {
                        wepp.appendStatus(message);
                        wepp.set_rq_job_id(wepp, null);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run:completed", { job_id: null, payload: payload });
                        }
                    }
                })
                .catch(function (error) {
                    if (weppEvents && typeof weppEvents.emit === "function") {
                        weppEvents.emit("wepp:run:error", toResponsePayload(http, error));
                    }
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.runWatershedNoPrep = function () {
            var payload = buildPayload("checkout");
            if (!payload) { return; }
            var taskMsg = "Submitting WEPP watershed run (no-prep)";

            wepp.reset_panel_state(wepp, {
                taskMessage: taskMsg,
                resultsTarget: resultsContainer,
                hintTarget: hintAdapter
            });

            resetCompletionSeen();
            resetPrepCompletionSeen();
            ensureWeppStatusStream();
            wepp.connect_status_stream(wepp);
            if (hasSwatControls) {
                resetSwatCompletionSeen();
                ensureSwatStatusStream();
                connectSwatStatusStream();
            }

            if (weppEvents && typeof weppEvents.emit === "function") {
                weppEvents.emit("wepp:run_watershed:started", { payload: payload });
            }
            setActiveWeppRunEvent("run_watershed");

            http.postJsonWithSessionToken(
                url_for_run("run-wepp-watershed-no-prep", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    var jobId = response && response.job_id ? String(response.job_id) : "";
                    var message = "";
                    if (jobId) {
                        message = "run_wepp_watershed_noprep_rq job submitted: " + jobId;
                    } else if (response && typeof response.message === "string" && response.message.trim()) {
                        message = response.message.trim();
                    } else {
                        message = "Run WEPP watershed no-prep inputs updated.";
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    if (jobId) {
                        wepp.appendStatus(message, { job_id: jobId });
                        wepp.poll_completion_event = "WEPP_RUN_TASK_COMPLETED";
                        wepp.set_rq_job_id(wepp, jobId);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run_watershed:queued", { job_id: jobId, payload: payload });
                        }
                    } else {
                        wepp.appendStatus(message);
                        wepp.set_rq_job_id(wepp, null);
                        if (weppEvents && typeof weppEvents.emit === "function") {
                            weppEvents.emit("wepp:run_watershed:completed", { job_id: null, payload: payload });
                        }
                    }
                })
                .catch(function (error) {
                    if (weppEvents && typeof weppEvents.emit === "function") {
                        weppEvents.emit("wepp:run_watershed:error", toResponsePayload(http, error));
                    }
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.runSwatNoPrep = function () {
            var payload = buildPayload("swat");
            if (!payload) { return; }
            var taskMsg = "Submitting SWAT run (no-prep)";

            var cachedResults = wepp.resultsContainer;
            wepp.resultsContainer = null;
            wepp.reset_panel_state(wepp, {
                taskMessage: taskMsg,
                hintTarget: swatHintAdapter
            });
            wepp.resultsContainer = cachedResults;

            resetSwatCompletionSeen();
            resetPrepCompletionSeen();
            ensureWeppStatusStream();
            ensureSwatStatusStream();
            wepp.connect_status_stream(wepp);
            connectSwatStatusStream();

            http.postJsonWithSessionToken(
                url_for_run("run-swat-noprep", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    var jobId = response && response.job_id ? String(response.job_id) : "";
                    var message = "";
                    if (jobId) {
                        message = "run_swat_noprep_rq job submitted: " + jobId;
                    } else if (response && typeof response.message === "string" && response.message.trim()) {
                        message = response.message.trim();
                    } else {
                        message = "SWAT no-prep inputs updated.";
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    if (jobId) {
                        wepp.appendStatus(message, { job_id: jobId });
                        wepp.poll_completion_event = "SWAT_RUN_TASK_COMPLETED";
                        wepp.set_rq_job_id(wepp, jobId);
                    } else {
                        wepp.appendStatus(message);
                        wepp.set_rq_job_id(wepp, null);
                    }
                })
                .catch(function (error) {
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.runSwat = function () {
            var payload = buildPayload("swat");
            if (!payload) { return; }
            var taskMsg = "Submitting SWAT run";

            var cachedResults = wepp.resultsContainer;
            wepp.resultsContainer = null;
            wepp.reset_panel_state(wepp, {
                taskMessage: taskMsg,
                hintTarget: swatHintAdapter
            });
            wepp.resultsContainer = cachedResults;

            resetSwatCompletionSeen();
            resetPrepCompletionSeen();
            ensureWeppStatusStream();
            ensureSwatStatusStream();
            wepp.connect_status_stream(wepp);
            connectSwatStatusStream();

            http.postJsonWithSessionToken(
                url_for_run("run-swat", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (result) {
                    var response = result && result.body ? result.body : null;
                    if (response && (response.error || response.errors)) {
                        wepp.pushResponseStacktrace(wepp, response);
                        return;
                    }
                    var jobId = response && response.job_id ? String(response.job_id) : "";
                    var message = "";
                    if (jobId) {
                        message = "run_swat_rq job submitted: " + jobId;
                    } else if (response && typeof response.message === "string" && response.message.trim()) {
                        message = response.message.trim();
                    } else {
                        message = "SWAT inputs updated.";
                    }
                    if (statusAdapter && typeof statusAdapter.html === "function") {
                        statusAdapter.html(message);
                    }
                    if (jobId) {
                        wepp.appendStatus(message, { job_id: jobId });
                        wepp.poll_completion_event = "SWAT_RUN_TASK_COMPLETED";
                        wepp.set_rq_job_id(wepp, jobId);
                    } else {
                        wepp.appendStatus(message);
                        wepp.set_rq_job_id(wepp, null);
                    }
                })
                .catch(function (error) {
                    wepp.pushResponseStacktrace(wepp, toResponsePayload(http, error));
                });
        };

        wepp.syncWqSupport = function () {
            var binary = formElement.querySelector("#wepp_bin");
            var status = formElement.querySelector("[data-wq-binaries]");
            if (!binary || !status || !status.querySelector("[data-wq-supported]")) {
                return;
            }
            var supported = JSON.parse(status.dataset.wqBinaries).indexOf(binary.value) !== -1;
            status.querySelector("[data-wq-supported]").hidden = !supported;
            status.querySelector("[data-wq-unsupported]").hidden = supported;
        };

        function ensureDelegates() {
            if (wepp._delegates && wepp._delegates.length) {
                return;
            }

            wepp._delegates.push(dom.delegate(formElement, "change", "#wepp_bin", wepp.syncWqSupport));
            wepp._delegates.push(dom.delegate(formElement, "change", "#wepp_bin, #trace_hillslope_sediment", syncSedimentTracing));
            syncSedimentTracing();
            wepp._delegates.push(dom.delegate(formElement, "change", "#wq-saved", function (event, select) {
                var editor = select.closest("[data-wq-editor]");
                var records = JSON.parse(editor.dataset.controls);
                var id = editor.querySelector("#wq-hillslope");
                id.value = select.value;
                id.readOnly = Boolean(select.value);
                editor.querySelector("#wq-text").value = records[select.value] || "";
                editor.querySelector('[data-wq-action="remove"]').disabled = !select.value;
                editor.querySelector("[data-wq-status]").textContent = "";
            }));
            wepp._delegates.push(dom.delegate(formElement, "click", "[data-wq-action]", function (event, button) {
                var editor = button.closest("[data-wq-editor]");
                var id = editor.querySelector("#wq-hillslope");
                var select = editor.querySelector("#wq-saved");
                var text = editor.querySelector("#wq-text");
                var status = editor.querySelector("[data-wq-status]");
                var action = button.dataset.wqAction;
                if (!/^[1-9][0-9]*$/.test(id.value)) {
                    status.textContent = "Enter a positive WEPP hillslope ID.";
                    id.focus();
                    return;
                }
                if (!select.value && Object.hasOwn(JSON.parse(editor.dataset.controls), id.value)) {
                    status.textContent = "Select the saved hillslope to edit its input.";
                    select.focus();
                    return;
                }
                if (action === "remove" && !window.confirm("Remove the saved input for hillslope " + id.value + "?")) {
                    return;
                }
                var key = id.value;
                var inputs = Array.from(editor.querySelectorAll("input, textarea, select, button"));
                inputs.forEach(function (item) { item.disabled = true; });
                http.postJson(url_for_run("tasks/weppwq"), {action: action, hillslope: key, text: text.value}, {form: formElement})
                    .then(function (result) {
                        var body = result.body;
                        if (!body || !body.Content || !body.Content.controls) {
                            throw new Error("Could not update the saved input.");
                        }
                        var records = body.Content.controls;
                        editor.dataset.controls = JSON.stringify(records);
                        select.length = 1;
                        Object.keys(records).forEach(function (k) { select.add(new Option("Hillslope " + k, k)); });
                        select.value = action === "save" ? key : "";
                        id.value = select.value;
                        id.readOnly = Boolean(select.value);
                        text.value = records[select.value] || "";
                        status.textContent = (action === "save" ? "Saved" : "Removed") + " input for hillslope " + key + ".";
                    }).catch(function (error) {
                        status.textContent = "Hillslope " + key + ": " + error.message;
                    }).finally(function () {
                        inputs.forEach(function (item) { item.disabled = false; });
                        editor.querySelector('[data-wq-action="remove"]').disabled = !select.value;
                    });
            }));

            wepp._delegates.push(dom.delegate(formElement, "click", '[data-wepp-action="run"]', function (event) {
                if (event && typeof event.preventDefault === "function") {
                    event.preventDefault();
                }
                wepp.run();
            }));

            wepp._delegates.push(dom.delegate(formElement, "click", '[data-wepp-action="run-noprep"]', function (event) {
                if (event && typeof event.preventDefault === "function") {
                    event.preventDefault();
                }
                wepp.runNoPrep();
            }));

            wepp._delegates.push(dom.delegate(formElement, "click", '[data-wepp-action="run-watershed"]', function (event) {
                if (event && typeof event.preventDefault === "function") {
                    event.preventDefault();
                }
                wepp.runWatershed();
            }));

            wepp._delegates.push(dom.delegate(formElement, "click", '[data-wepp-action="prep-watershed"]', function (event) {
                if (event && typeof event.preventDefault === "function") {
                    event.preventDefault();
                }
                wepp.prepWatershedOnly();
            }));

            wepp._delegates.push(dom.delegate(formElement, "click", '[data-wepp-action="run-watershed-noprep"]', function (event) {
                if (event && typeof event.preventDefault === "function") {
                    event.preventDefault();
                }
                wepp.runWatershedNoPrep();
            }));

            wepp._delegates.push(dom.delegate(formElement, "click", '[data-wepp-action="run-swat"]', function (event) {
                if (event && typeof event.preventDefault === "function") {
                    event.preventDefault();
                }
                wepp.runSwat();
            }));

            wepp._delegates.push(dom.delegate(formElement, "click", '[data-wepp-action="run-swat-noprep"]', function (event) {
                if (event && typeof event.preventDefault === "function") {
                    event.preventDefault();
                }
                wepp.runSwatNoPrep();
            }));

            wepp._delegates.push(dom.delegate(formElement, "change", "[data-wepp-routine]", function () {
                var routine = this.getAttribute("data-wepp-routine");
                if (!routine) {
                    return;
                }
                wepp.set_run_wepp_routine(routine, Boolean(this.checked));
            }));

            wepp._delegates.push(dom.delegate(formElement, "change", '[data-wepp-action="upload-cover-transform"]', function () {
                wepp.handleCoverTransformUpload(this);
            }));

            wepp._delegates.push(dom.delegate(formElement, "change", '[data-wepp-role="reveg-scenario"]', function () {
                wepp.handleRevegetationScenarioChange(this.value);
            }));

            wepp._delegates.push(dom.delegate(formElement, "change", "[data-swat-print-prt]", function () {
                wepp.handleSwatPrintPrtChange(this);
            }));

            wepp._delegates.push(dom.delegate(formElement, "change", "[data-swat-print-prt-meta]", function () {
                wepp.handleSwatPrintPrtMetaChange();
            }));
        }

        ensureDelegates();
        wepp.handleRevegetationScenarioChange(revegSelect ? revegSelect.value : "");

        var TERMINAL_JOB_STATUSES = {
            finished: true,
            failed: true,
            stopped: true,
            canceled: true,
            cancelled: true,
            not_found: true
        };

        var bootstrapState = {
            modeListenersBound: false,
            reportTriggered: false,
            pendingReportForTrackedJob: false
        };

        function isTerminalJobStatus(rawStatus) {
            var normalized = rawStatus ? String(rawStatus).trim().toLowerCase() : "";
            if (!normalized) {
                return false;
            }
            return Object.prototype.hasOwnProperty.call(TERMINAL_JOB_STATUSES, normalized);
        }

        function maybeLoadDeferredBootstrapReport(rawStatus) {
            if (!bootstrapState.pendingReportForTrackedJob || bootstrapState.reportTriggered) {
                return;
            }

            var normalized = rawStatus ? String(rawStatus).trim().toLowerCase() : "";
            if (!isTerminalJobStatus(normalized)) {
                return;
            }

            bootstrapState.pendingReportForTrackedJob = false;
            if (wepp.poll_completion_event === "WEPP_PREP_TASK_COMPLETED") {
                return;
            }
            if (normalized !== "finished" && typeof wepp.report === "function") {
                wepp.report();
                bootstrapState.reportTriggered = true;
            }
        }

        var baseHandleJobStatusResponse = wepp.handle_job_status_response.bind(wepp);
        wepp.handle_job_status_response = function handleJobStatusResponseWithBootstrapReport(self, data) {
            baseHandleJobStatusResponse(self, data);
            maybeLoadDeferredBootstrapReport(data && data.status);
        };

        var baseHandleJobStatusError = wepp.handle_job_status_error.bind(wepp);
        wepp.handle_job_status_error = function handleJobStatusErrorWithBootstrapReport(self, error) {
            baseHandleJobStatusError(self, error);

            var statusFromPayload = self && self.rq_job_status ? self.rq_job_status.status : null;
            if (statusFromPayload) {
                maybeLoadDeferredBootstrapReport(statusFromPayload);
                return;
            }

            var rawErrorStatus = error && Object.prototype.hasOwnProperty.call(error, "status")
                ? String(error.status).trim()
                : "";
            if (rawErrorStatus === "404") {
                maybeLoadDeferredBootstrapReport("not_found");
            }
        };

        wepp.bootstrap = function bootstrap(context) {
            var ctx = context || {};
            var helper = window.WCControllerBootstrap || null;
            var controllerContext = helper && typeof helper.getControllerContext === "function"
                ? helper.getControllerContext(ctx, "wepp")
                : {};
            var jobIds = ctx && (ctx.jobIds || ctx.jobs);

            var completionEvent = null;
            var jobId = null;

            if (controllerContext.job_id !== undefined && controllerContext.job_id !== null) {
                var hintedJobId = String(controllerContext.job_id).trim();
                if (hintedJobId) {
                    jobId = hintedJobId;
                    completionEvent = applyJobKeyCompletionHint(controllerContext.job_key);
                }
            }

            var hintedJobKey = controllerContext.job_key !== undefined && controllerContext.job_key !== null
                ? String(controllerContext.job_key).trim()
                : "";
            if (!jobId && hintedJobKey && helper && typeof helper.resolveJobId === "function") {
                jobId = helper.resolveJobId(ctx, hintedJobKey);
                if (jobId) {
                    completionEvent = applyJobKeyCompletionHint(hintedJobKey);
                }
            }
            if (!jobId && hintedJobKey && jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, hintedJobKey)) {
                var hintedValue = jobIds[hintedJobKey];
                if (hintedValue !== undefined && hintedValue !== null) {
                    jobId = String(hintedValue);
                    completionEvent = applyJobKeyCompletionHint(hintedJobKey);
                }
            }

            var helperJobCandidates = [
                "prep_wepp_watershed_rq",
                "run_wepp_watershed_rq",
                "run_wepp_rq",
                "run_wepp_watershed_noprep_rq",
                "run_wepp_noprep_rq",
                "run_swat_rq",
                "run_swat_noprep_rq"
            ];
            if (!jobId && helper && typeof helper.resolveJobId === "function") {
                for (var helperIndex = 0; helperIndex < helperJobCandidates.length; helperIndex += 1) {
                    var helperKey = helperJobCandidates[helperIndex];
                    var helperResolved = helper.resolveJobId(ctx, helperKey);
                    if (!helperResolved) {
                        continue;
                    }
                    jobId = helperResolved;
                    completionEvent = applyJobKeyCompletionHint(helperKey);
                    break;
                }
            }

            if (!jobId) {
                if (jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, "prep_wepp_watershed_rq")) {
                    var prepOnlyValue = jobIds.prep_wepp_watershed_rq;
                    if (prepOnlyValue !== undefined && prepOnlyValue !== null) {
                        jobId = String(prepOnlyValue);
                        completionEvent = "WEPP_PREP_TASK_COMPLETED";
                        setActiveWeppRunEvent("prep_only");
                    }
                }
                if (!jobId && jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, "run_wepp_watershed_rq")) {
                    var watershedValue = jobIds.run_wepp_watershed_rq;
                    if (watershedValue !== undefined && watershedValue !== null) {
                        jobId = String(watershedValue);
                        completionEvent = "WEPP_RUN_TASK_COMPLETED";
                        setActiveWeppRunEvent("run_watershed");
                    }
                }
                if (!jobId && jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, "run_wepp_rq")) {
                    var value = jobIds.run_wepp_rq;
                    if (value !== undefined && value !== null) {
                        jobId = String(value);
                        completionEvent = "WEPP_RUN_TASK_COMPLETED";
                        setActiveWeppRunEvent("run");
                    }
                }
                if (!jobId && jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, "run_wepp_noprep_rq")) {
                    var noprepValue = jobIds.run_wepp_noprep_rq;
                    if (noprepValue !== undefined && noprepValue !== null) {
                        jobId = String(noprepValue);
                        completionEvent = "WEPP_RUN_TASK_COMPLETED";
                        setActiveWeppRunEvent("run");
                    }
                }
                if (!jobId && jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, "run_wepp_watershed_noprep_rq")) {
                    var watershedNoPrepValue = jobIds.run_wepp_watershed_noprep_rq;
                    if (watershedNoPrepValue !== undefined && watershedNoPrepValue !== null) {
                        jobId = String(watershedNoPrepValue);
                        completionEvent = "WEPP_RUN_TASK_COMPLETED";
                        setActiveWeppRunEvent("run_watershed");
                    }
                }
                if (!jobId && jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, "run_swat_rq")) {
                    var swatValue = jobIds.run_swat_rq;
                    if (swatValue !== undefined && swatValue !== null) {
                        jobId = String(swatValue);
                        completionEvent = "SWAT_RUN_TASK_COMPLETED";
                    }
                }
                if (!jobId && jobIds && typeof jobIds === "object" && Object.prototype.hasOwnProperty.call(jobIds, "run_swat_noprep_rq")) {
                    var swatNoPrepValue = jobIds.run_swat_noprep_rq;
                    if (swatNoPrepValue !== undefined && swatNoPrepValue !== null) {
                        jobId = String(swatNoPrepValue);
                        completionEvent = "SWAT_RUN_TASK_COMPLETED";
                    }
                }
            }

            if (typeof wepp.set_rq_job_id === "function") {
                if (jobId) {
                    wepp.poll_completion_event = completionEvent || "WEPP_RUN_TASK_COMPLETED";
                    if (wepp.poll_completion_event === "SWAT_RUN_TASK_COMPLETED") {
                        resetSwatCompletionSeen();
                        ensureWeppStatusStream();
                        ensureSwatStatusStream();
                        connectSwatStatusStream();
                    } else if (wepp.poll_completion_event === "WEPP_PREP_TASK_COMPLETED") {
                        resetPrepCompletionSeen();
                        ensureWeppStatusStream();
                    } else {
                        resetCompletionSeen();
                        ensureWeppStatusStream();
                        if (hasSwatControls) {
                            resetSwatCompletionSeen();
                            ensureSwatStatusStream();
                            connectSwatStatusStream();
                        }
                    }
                }
                wepp.set_rq_job_id(wepp, jobId);
            }

            if (!bootstrapState.modeListenersBound && typeof wepp.setMode === "function") {
                var modeInputs = document.querySelectorAll("input[name='wepp_mode']");
                modeInputs.forEach(function (input) {
                    input.addEventListener("change", function () {
                        wepp.setMode();
                    });
                });
                var singleSelectionInput = document.getElementById("wepp_single_selection");
                if (singleSelectionInput) {
                    singleSelectionInput.addEventListener("change", function () {
                        wepp.setMode();
                    });
                }
                bootstrapState.modeListenersBound = modeInputs.length > 0 || Boolean(singleSelectionInput);
                if (bootstrapState.modeListenersBound) {
                    try {
                        wepp.setMode();
                    } catch (err) {
                        console.warn("[WEPP] Failed to apply initial mode", err);
                    }
                }
            }

            var weppData = (ctx.data && ctx.data.wepp) || {};
            var hasRun = controllerContext.hasRun;
            if (hasRun === undefined) {
                hasRun = weppData.hasRun;
            }
            var hasTrackedJob = Boolean(jobId);
            var isActiveWeppJob = hasTrackedJob && (
                wepp.poll_completion_event === "WEPP_RUN_TASK_COMPLETED" ||
                wepp.poll_completion_event === "WEPP_PREP_TASK_COMPLETED"
            );

            if (hasRun && !bootstrapState.reportTriggered && typeof wepp.report === "function") {
                if (isActiveWeppJob) {
                    bootstrapState.pendingReportForTrackedJob = true;
                } else {
                    bootstrapState.pendingReportForTrackedJob = false;
                    wepp.report();
                    bootstrapState.reportTriggered = true;
                }
            } else if (!hasRun) {
                bootstrapState.pendingReportForTrackedJob = false;
            }

            return wepp;
        };

        return wepp;
    }

    return {
        getInstance: function getInstance() {
            if (!instance) {
                instance = createInstance();
            }
            return instance;
        }
    };
})();

if (typeof globalThis !== "undefined") {
    globalThis.Wepp = Wepp;
}
