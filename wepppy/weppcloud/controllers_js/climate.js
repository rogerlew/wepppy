/* ----------------------------------------------------------------------------
 * Climate (Pure UI + Legacy Console)
 * Doc: controllers_js/README.md — Climate Controller Reference (2024 helper migration)
 * ----------------------------------------------------------------------------
 */
var Climate = (function () {
    "use strict";

    var instance;

    var EVENT_NAMES = [
        "climate:dataset:changed",
        "climate:dataset:mode",
        "climate:station:mode",
        "climate:station:selected",
        "climate:station:list:loading",
        "climate:station:list:loaded",
        "climate:build:started",
        "climate:build:completed",
        "climate:build:failed",
        "climate:precip:mode",
        "climate:upload:completed",
        "climate:upload:failed",
        "climate:gridmet:updated",
        "climate:mxpt5:updated",
        "climate:silent-pass-observed-quality-guard:updated"
    ];

    function ensureHelpers() {
        var dom = window.WCDom;
        var forms = window.WCForms;
        var http = window.WCHttp;
        var events = window.WCEvents;

        if (
            !dom ||
            typeof dom.ensureElement !== "function" ||
            typeof dom.delegate !== "function" ||
            typeof dom.show !== "function" ||
            typeof dom.hide !== "function"
        ) {
            throw new Error("Climate controller requires WCDom helpers.");
        }
        if (!forms || typeof forms.serializeForm !== "function") {
            throw new Error("Climate controller requires WCForms helpers.");
        }
        if (!http || typeof http.request !== "function") {
            throw new Error("Climate controller requires WCHttp helpers.");
        }
        if (typeof http.postJsonWithSessionToken !== "function") {
            throw new Error("Climate controller requires WCHttp.postJsonWithSessionToken.");
        }
        if (!events || typeof events.createEmitter !== "function") {
            throw new Error("Climate controller requires WCEvents helpers.");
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
                    return;
                }
                if (content instanceof window.Node) {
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

        var body = coerceBody(error && error.body ? error.body : null);

        if (body && typeof body === "object") {
            if (body.error || body.errors) {
                return body;
            }
            if (body.message || body.detail) {
                return { error: { message: body.message || body.detail, details: body.details } };
            }
            return body;
        } else if (typeof body === "string" && body) {
            return { error: { message: body } };
        }

        if (http && typeof http.isHttpError === "function" && http.isHttpError(error)) {
            var detail = error && (error.detail || error.message);
            if (detail && typeof detail === "object" && (detail.error || detail.errors)) {
                return detail;
            }
            return { error: { message: detail || "Request failed" } };
        }

        return { error: { message: (error && error.message) || "Request failed" } };
    }

    function parseJsonScript(id) {
        if (!id) {
            return null;
        }
        var element = document.getElementById(id);
        if (!element) {
            return null;
        }
        var raw = element.textContent || element.innerText || "";
        if (!raw) {
            return null;
        }
        try {
            return JSON.parse(raw);
        } catch (err) {
            console.error("[Climate] Failed to parse JSON from #" + id, err);
            return null;
        }
    }

    function ensureArray(value) {
        if (Array.isArray(value)) {
            return value.slice();
        }
        if (value === undefined || value === null) {
            return [];
        }
        return [value];
    }

    function parseInteger(value, fallback) {
        if (value === undefined || value === null || value === "") {
            return fallback;
        }
        var parsed = parseInt(value, 10);
        if (Number.isNaN(parsed)) {
            return fallback;
        }
        return parsed;
    }

    function toggleChoiceDisabled(input, disabled) {
        if (!input) {
            return;
        }
        var isDisabled = Boolean(disabled);
        input.disabled = isDisabled;
        if (isDisabled) {
            input.setAttribute("aria-disabled", "true");
        } else {
            input.removeAttribute("aria-disabled");
        }
        if (typeof input.closest === "function") {
            var wrapper = input.closest(".wc-choice");
            if (wrapper) {
                if (isDisabled) {
                    wrapper.classList.add("is-disabled");
                } else {
                    wrapper.classList.remove("is-disabled");
                }
            }
        }
    }

    function getRadioValue(radios) {
        if (!radios || radios.length === 0) {
            return null;
        }
        for (var i = 0; i < radios.length; i += 1) {
            if (radios[i] && radios[i].checked) {
                return radios[i].value;
            }
        }
        return null;
    }

    function setRadioValue(radios, targetValue) {
        if (!radios || radios.length === 0) {
            return;
        }
        var normalized = targetValue !== undefined && targetValue !== null ? String(targetValue) : null;
        for (var i = 0; i < radios.length; i += 1) {
            var radio = radios[i];
            if (!radio) {
                continue;
            }
            radio.checked = normalized !== null && String(radio.value) === normalized;
        }
    }

    function createInstance() {
        var helpers = ensureHelpers();
        var dom = helpers.dom;
        var forms = helpers.forms;
        var http = helpers.http;
        var events = helpers.events;

        var climate = controlBase();
        var climateEvents = events.useEventMap(EVENT_NAMES, events.createEmitter());

        var formElement = dom.ensureElement("#climate_form", "Climate form not found.");
        var infoElement = dom.qs("#climate_form #info");
        var statusElement = dom.qs("#climate_form #status");
        var stacktraceElement = dom.qs("#climate_form #stacktrace");
        var rqJobElement = dom.qs("#climate_form #rq_job");
        var hintUploadElement = dom.qs("#hint_upload_cli");
        var hintBuildElement = dom.qs("#hint_build_climate");

        var infoAdapter = createLegacyAdapter(infoElement);
        var statusAdapter = createLegacyAdapter(statusElement);
        var stacktraceAdapter = createLegacyAdapter(stacktraceElement);
        var reportRequest = 0;
        var pendingReport = null;

        function beginClimateSubmission() {
            reportRequest += 1;
            pendingReport = { jobId: null };
            return pendingReport;
        }

        climate.on_job_details_unavailable = function () {
            if (rqJobElement) {
                rqJobElement.textContent = "Climate job details are unavailable.";
            }
            stacktraceAdapter.text("");
        };
        var rqJobAdapter = createLegacyAdapter(rqJobElement);
        var uploadHintAdapter = createLegacyAdapter(hintUploadElement);
        var buildHintAdapter = createLegacyAdapter(hintBuildElement);

        climate.form = formElement;
        climate.info = infoAdapter;
        climate.status = statusAdapter;
        climate.stacktrace = stacktraceAdapter;
        climate.rq_job = rqJobAdapter;
        climate.command_btn_id = "btn_build_climate";
        climate.events = climateEvents;

        climate.statusPanelEl = dom.qs("#climate_status_panel");
        climate.stacktracePanelEl = dom.qs("#climate_stacktrace_panel");
        climate.statusSpinnerEl = climate.statusPanelEl ? climate.statusPanelEl.querySelector("#braille") : null;
        climate.statusStream = null;

        climate.datasetMessages = dom.qsa("[data-climate-group-message]");
        climate.stationSelect = dom.qs("#climate_station_selection");
        climate.monthliesContainer = dom.qs("#climate_monthlies");
        climate.catalogHiddenInput = dom.qs("#climate_catalog_id");
        climate.modeHiddenInput = dom.qs("#climate_mode");
        climate.userDefinedSection = dom.qs("#climate_userdefined");
        climate.cligenSection = dom.qs("#climate_cligen");
        climate.hintUpload = uploadHintAdapter;
        climate.hintBuild = buildHintAdapter;
        climate.hint = buildHintAdapter;

        climate.datasetRadios = dom.qsa("input[name=\"climate_dataset_choice\"]", formElement);
        climate.stationModeRadios = dom.qsa("input[name=\"climatestation_mode\"]", formElement);
        climate.spatialModeRadios = dom.qsa("input[name=\"climate_spatialmode\"]", formElement);
        var spatialAvailability = dom.qs("#climate_spatialmode_availability", formElement);
        climate.spatialModeHelpEl = dom.qs("#climate_spatialmode_help", formElement) || document.getElementById("climate_spatialmode_help");
        climate.precipModeRadios = dom.qsa("input[name=\"precip_scaling_mode\"]", formElement);
        climate.buildModeRadios = dom.qsa("input[name=\"climate_build_mode\"]", formElement);
        climate.gridmetCheckbox = dom.qs("#checkbox_use_gridmet_wind_when_applicable");
        climate.adjustMxPt5Checkbox = dom.qs("#checkbox_adjust_mx_pt5");
        climate.silentPassQualityGuardCheckbox = dom.qs("#checkbox_silent_pass_observed_quality_guard");

        climate.sectionNodes = dom.qsa("[data-climate-section]", formElement);
        climate.precipSections = dom.qsa("[data-precip-section]", formElement);

        climate.parDetails = dom.qs("[data-climate-par]", formElement);
        climate.parBody = climate.parDetails ? climate.parDetails.querySelector("[data-climate-par-body]") : null;
        climate._parLoaded = false;
        climate.uploadInput = dom.qs("#input_upload_cli", formElement);
        climate.buildButton = dom.qs("#btn_build_climate", formElement);
        climate.buildHintElement = hintBuildElement;

        climate.catalogData = ensureArray(parseJsonScript("climate_catalog_data"));
        climate.datasetMap = {};
        climate.catalogData.forEach(function (dataset) {
            if (dataset && dataset.catalog_id) {
                climate.datasetMap[dataset.catalog_id] = dataset;
            }
        });

        climate.datasetId = null;
        climate._previousStationMode = null;
        climate._delegates = [];
        climate.spatialModeFieldEl = formElement
            ? formElement.querySelector("#climate_spatialmode_controls .wc-field")
            : document.querySelector("#climate_spatialmode_controls .wc-field");

        function handleError(error) {
            climate.pushResponseStacktrace(climate, toResponsePayload(http, error));
        }

        var dewpoint = formElement.querySelector("#checkbox_clip_dewpoint_to_tmin");
        var savingDewpoint = false;

        function updateDewpoint(mode) {
            if (!dewpoint) { return; }
            var eligible = Number(mode) === 11;
            formElement.querySelector("#climate_dewpoint_section").hidden = !eligible;
            dewpoint.disabled = !eligible || savingDewpoint || window.readonly === true;
        }

        function saveDewpoint() {
            if (dewpoint.disabled || savingDewpoint) { return; }
            var state = dewpoint.checked;
            savingDewpoint = true;
            dewpoint.disabled = true;
            http.postJson(url_for_run("tasks/set_clip_dewpoint_to_tmin/"), { state: state }, { form: formElement })
                .then(function () {
                    dewpoint.defaultChecked = state;
                    dewpoint.removeAttribute("aria-invalid");
                    var error = formElement.querySelector("#checkbox_clip_dewpoint_to_tmin_error");
                    if (error) {
                        error.hidden = true;
                        dewpoint.setAttribute("aria-describedby", "checkbox_clip_dewpoint_to_tmin_help");
                    }
                    statusAdapter.text("Dew point setting saved for the next climate build.");
                })
                .catch(function (error) {
                    dewpoint.checked = dewpoint.defaultChecked;
                    statusAdapter.text("Could not save the dew point setting. Try again.");
                    handleError(error);
                })
                .finally(function () {
                    savingDewpoint = false;
                    updateDewpoint(climate.modeHiddenInput.value);
                });
        }

        function resetCompletionSeen() {
            climate._completion_seen = false;
        }

        resetCompletionSeen();

        climate.updateSpatialModeHelp = function (mode) {
            var reference = formElement.querySelector("#multiple_scaling_reference_location");
            if (reference) {
                var eligible = climate.datasetId === "user_defined_cli" && mode === 1;
                reference.closest("section").hidden = !eligible;
                reference.disabled = !eligible || window.readonly === true;
            }
            if (!climate.spatialModeHelpEl) {
                return;
            }
            var normalized = mode !== null && mode !== undefined ? String(mode) : null;
            var radios = climate.spatialModeRadios || [];
            var targetRadio = null;
            for (var i = 0; i < radios.length; i += 1) {
                var radio = radios[i];
                if (!radio) {
                    continue;
                }
                if (normalized !== null && String(radio.value) === normalized) {
                    targetRadio = radio;
                    break;
                }
            }
            if (!targetRadio && radios.length > 0) {
                targetRadio = radios[0];
            }
            if (!targetRadio) {
                climate.spatialModeHelpEl.textContent = "";
                climate.spatialModeHelpEl.style.display = "none";
                return;
            }
            var title = targetRadio.getAttribute("data-spatial-help-title") || "";
            var body = targetRadio.getAttribute("data-spatial-help-body") || "";
            var small = document.createElement("small");
            if (title) {
                var strong = document.createElement("strong");
                strong.textContent = title + ":";
                small.appendChild(strong);
                if (body) {
                    small.appendChild(document.createTextNode(" " + body));
                }
            } else if (body) {
                small.textContent = body;
            }
            climate.spatialModeHelpEl.textContent = "";
            if (small.childNodes.length > 0) {
                climate.spatialModeHelpEl.appendChild(small);
                climate.spatialModeHelpEl.style.removeProperty("display");
            } else {
                climate.spatialModeHelpEl.style.display = "none";
            }
        };
        climate.adjustSpatialModeFieldSpacing = function () {
            if (climate.spatialModeFieldEl) {
                climate.spatialModeFieldEl.style.marginBottom = "0";
            }
        };
        climate.updateSpatialModeHelp(parseInteger(getRadioValue(climate.spatialModeRadios), 0));
        climate.adjustSpatialModeFieldSpacing();
        climate.updateSpatialModeHelp(parseInteger(getRadioValue(climate.spatialModeRadios), 0));

        climate.appendStatus = function (message, meta) {
            if (!message) {
                return;
            }
            if (climate.statusStream && typeof climate.statusStream.append === "function") {
                climate.statusStream.append(message, meta || null);
                return;
            }
            if (statusAdapter && typeof statusAdapter.html === "function") {
                statusAdapter.html(message);
                return;
            }
            if (statusElement) {
                statusElement.innerHTML = message;
            }
        };

        climate.resetParPreview = function () {
            climate._parLoaded = false;
            if (climate.parBody) {
                climate.parBody.innerHTML = '<p class="wc-text-muted">Expand to load the active station PAR file.</p>';
            }
            if (climate.parDetails) {
                climate.parDetails.removeAttribute("open");
            }
        };

        climate.loadParPreview = function () {
            if (!climate.parBody) {
                return;
            }
            climate.parBody.innerHTML = '<p class="wc-text-muted">Loading station PAR…</p>';
            http.request(url_for_run("view/par/"), { method: "GET" })
                .then(function (response) {
                    var text = response && response.body ? String(response.body) : "";
                    var pre = document.createElement("pre");
                    pre.className = "wc-pre";
                    pre.textContent = text || "No PAR contents available for the active station.";
                    climate.parBody.innerHTML = "";
                    climate.parBody.appendChild(pre);
                    climate._parLoaded = true;
                })
                .catch(function (error) {
                    console.error("[Climate] Failed to load PAR contents:", error);
                    climate.parBody.innerHTML = '<p class="wc-text-critical">Failed to load PAR contents.</p>';
                });
        };

        if (climate.parDetails && climate.parBody) {
            climate.parDetails.addEventListener("toggle", function () {
                if (climate.parDetails.open && !climate._parLoaded) {
                    climate.loadParPreview();
                }
            });
        }

        climate.resetParPreview();

        climate.attachStatusStream = function (options) {
            var opts = options ? Object.assign({}, options) : {};

            climate.detach_status_stream(climate);

            if (!climate.statusSpinnerEl && climate.statusPanelEl) {
                climate.statusSpinnerEl = climate.statusPanelEl.querySelector("#braille");
            }

            var stacktraceConfig;
            if (Object.prototype.hasOwnProperty.call(opts, "stacktrace")) {
                stacktraceConfig = opts.stacktrace;
                delete opts.stacktrace;
            } else if (climate.stacktracePanelEl) {
                stacktraceConfig = { element: climate.stacktracePanelEl };
            } else {
                stacktraceConfig = null;
            }

            var autoConnect = Object.prototype.hasOwnProperty.call(opts, "autoConnect")
                ? Boolean(opts.autoConnect)
                : false;
            if (Object.prototype.hasOwnProperty.call(opts, "autoConnect")) {
                delete opts.autoConnect;
            }

            var streamConfig = Object.assign({
                element: climate.statusPanelEl,
                form: formElement,
                channel: "climate",
                runId: window.runid || window.runId || null,
                logLimit: 400,
                stacktrace: stacktraceConfig,
                filterMessage: function (message) {
                    if (typeof message !== "string") {
                        return true;
                    }
                    var job = /^\s*(?:rq:|JID)(\S+)/.exec(message);
                    if (!job) {
                        return !/\b(?:EXCEPTION|TRIGGER)\b/.test(message);
                    }
                    var jobStatus = climate.rq_job_status && climate.rq_job_status.status;
                    return job[1] === climate.rq_job_id && jobStatus !== "not_found";
                },
                spinner: climate.statusSpinnerEl,
                autoConnect: autoConnect
            }, opts);

            climate.attach_status_stream(climate, streamConfig);

            return climate.statusStream;
        };

        function formatDatasetMessage(dataset) {
            var lines = [];
            if (!dataset) {
                return lines;
            }
            if (dataset.help_text) {
                lines.push(dataset.help_text);
            } else if (dataset.description) {
                lines.push(dataset.description);
            } else {
                lines.push("Configure the dataset-specific options below.");
            }
            if (dataset.rap_compatible) {
                lines.push("Compatible with RAP time-series workflows.");
            } else {
                lines.push("Not Compatible with RAP time-series workflows.");
            }
            if (dataset.ui_exposed === false) {
                lines.push("This dataset is read-only in the Pure UI and managed through catalog metadata.");
            }
            if (dataset.metadata && dataset.metadata.year_bounds) {
                var bounds = dataset.metadata.year_bounds;
                var minYear = bounds.min || bounds.min_start || bounds.start;
                var maxYear = bounds.max || bounds.max_end || bounds.end;
                if (minYear || maxYear) {
                    var rangeText = "Available years";
                    if (minYear && maxYear) {
                        rangeText += ": " + minYear + "–" + maxYear + ".";
                    } else if (minYear) {
                        rangeText += " from " + minYear + ".";
                    } else if (maxYear) {
                        rangeText += " through " + maxYear + ".";
                    }
                    lines.push(rangeText);
                }
            }
            return lines;
        }

        climate.getDataset = function (catalogId) {
            if (catalogId && climate.datasetMap[catalogId]) {
                return climate.datasetMap[catalogId];
            }
            if (climate.catalogData.length > 0) {
                return climate.catalogData[0];
            }
            return null;
        };

        climate.updateDatasetMessage = function (dataset) {
            if (!climate.datasetMessages || climate.datasetMessages.length === 0) {
                return;
            }
            var targetGroup = dataset && dataset.group ? dataset.group : null;
            var messages = formatDatasetMessage(dataset);

            climate.datasetMessages.forEach(function (msgEl) {
                var groupName = msgEl.getAttribute("data-climate-group-message");
                if (groupName === targetGroup && messages.length > 0) {
                    msgEl.innerHTML = "";
                    messages.forEach(function (line, index) {
                        var paragraph = document.createElement("p");
                        paragraph.className = index === 0 ? "wc-dataset-hint__text" : "wc-dataset-hint__meta";
                        paragraph.textContent = line;
                        msgEl.appendChild(paragraph);
                    });
                    msgEl.hidden = false;
                } else {
                    msgEl.innerHTML = "";
                    msgEl.hidden = true;
                }
            });
        };

        climate.updateSectionVisibility = function (dataset) {
            if (!climate.sectionNodes || climate.sectionNodes.length === 0) {
                return;
            }
            var inputs = ensureArray(dataset && dataset.inputs).map(function (value) {
                return String(value || "");
            });
            var spatialDefined = ensureArray(dataset && dataset.spatial_modes).length > 1;
            climate.sectionNodes.forEach(function (node) {
                if (!node || !node.getAttribute) {
                    return;
                }
                var key = node.getAttribute("data-climate-section");
                if (!key) {
                    return;
                }
                var shouldShow = inputs.indexOf(key) !== -1;
                if (key === "spatial_mode") {
                    shouldShow = shouldShow && spatialDefined;
                }
                node.hidden = !shouldShow;
            });
        };

        climate.updateBuildButtonVisibility = function (dataset) {
            if (!climate.buildButton) {
                return;
            }
            var isUserDefined = dataset && String(dataset.catalog_id || "") === "user_defined_cli";
            if (isUserDefined) {
                dom.hide(climate.buildButton);
                if (climate.buildHintElement) {
                    dom.hide(climate.buildHintElement);
                }
            } else {
                dom.show(climate.buildButton);
                if (climate.buildHintElement) {
                    dom.show(climate.buildHintElement);
                }
            }
        };

        function updateCurrentCliFilename(filename) {
            var display = formElement.querySelector("[data-climate-current-cli]");
            if (display) {
                var code = display.querySelector("code");
                if (code) {
                    code.textContent = filename || "";
                }
                display.hidden = !filename;
            }
        }

        climate.updateSpatialModes = function (dataset, options) {
            var opts = options || {};
            if (!climate.spatialModeRadios || climate.spatialModeRadios.length === 0) {
                return;
            }
            var allowed = ensureArray(dataset && dataset.spatial_modes)
                .map(function (value) {
                    return parseInteger(value, null);
                })
                .filter(function (value) {
                    return value !== null && !Number.isNaN(value);
                });
            if (!allowed.length) {
                allowed = [0];
            }
            var defaultMode = dataset && dataset.default_spatial_mode !== undefined && dataset.default_spatial_mode !== null
                ? parseInteger(dataset.default_spatial_mode, allowed[0])
                : allowed[0];
            var currentValue = parseInteger(getRadioValue(climate.spatialModeRadios), defaultMode);
            var nextValue = currentValue;
            var disabledModes = ensureArray(dataset && dataset.disabled_spatial_modes);
            var unavailable = [];

            climate.spatialModeRadios.forEach(function (radio) {
                if (!radio) {
                    return;
                }
                var value = parseInteger(radio.value, null);
                var label = radio.closest("label");
                var text = label && label.querySelector(".wc-choice__label");
                if (value === 2) {
                    var prism = dataset && dataset.catalog_id === "observed_prism_800m";
                    var title = prism ? "Multiple climates (nearest PRISM cell)" : "Multiple climates (Interpolated)";
                    if (text) {
                        text.textContent = title;
                    }
                    radio.setAttribute("data-spatial-help-title", title);
                    radio.setAttribute("data-spatial-help-body", prism
                        ? "Use the nearest native PRISM cell for each hillslope. Hillslopes in the same cell share daily weather; no spatial smoothing is applied."
                        : "Interpolate observed DAYMET/GRIDMET grids for each hillslope (where the selected dataset is available, slower).");
                }
                var disabled = allowed.indexOf(value) === -1 || disabledModes.includes(value)
                    || Boolean(dataset && dataset.current_selection_disabled);
                toggleChoiceDisabled(radio, disabled || window.readonly === true);
                if (disabled && text) {
                    unavailable.push("“" + text.textContent.trim() + "”");
                }
                // Keep a saved, disabled selection on load, but reset incompatible choices on a switch.
                if (disabled && value === currentValue && !(opts.initial && radio.defaultChecked)) {
                    nextValue = defaultMode;
                }
            });

            if (spatialAvailability) {
                var datasetName = (dataset && dataset.label) || "this dataset";
                spatialAvailability.textContent = unavailable.length
                    ? new Intl.ListFormat("en").format(unavailable)
                        + (unavailable.length === 1 ? " is" : " are")
                        + " unavailable with " + datasetName + " in this project."
                    : "";
                spatialAvailability.hidden = unavailable.length === 0;
            }
            climate.updateSpatialModeHelp(nextValue);
            if (Number.isNaN(currentValue) || nextValue !== currentValue) {
                climate.setSpatialMode(nextValue, { silent: true });
            } else if (opts.silent) {
                climate.setSpatialMode(currentValue, { silent: true });
            }
        };

        climate.updateStationVisibility = function (dataset) {
            var section = document.getElementById("climate_station_section");
            if (!section) {
                return;
            }
            var stationModes = ensureArray(dataset && dataset.station_modes)
                .map(function (value) {
                    return parseInteger(value, null);
                })
                .filter(function (value) {
                    return value !== null && !Number.isNaN(value);
                });
            if (!stationModes.length) {
                stationModes = [-1, 0];
            }
            var shouldShow = stationModes.some(function (value) {
                return value !== 4;
            });
            section.hidden = !shouldShow;
        };

        climate.updateStationModes = function (dataset, options) {
            var opts = options || {};
            if (!climate.stationModeRadios || climate.stationModeRadios.length === 0) {
                return;
            }
            var allowed = ensureArray(dataset && dataset.station_modes)
                .map(function (value) {
                    return parseInteger(value, null);
                })
                .filter(function (value) {
                    return value !== null && !Number.isNaN(value);
                });
            if (!allowed.length) {
                allowed = [-1, 0];
            }
            var currentValue = parseInteger(getRadioValue(climate.stationModeRadios), allowed[0]);
            var nextValue = currentValue;

            climate.stationModeRadios.forEach(function (radio) {
                if (!radio) {
                    return;
                }
                var value = parseInteger(radio.value, null);
                var enabled = value !== null && allowed.indexOf(value) !== -1;
                toggleChoiceDisabled(radio, !enabled);
                if (!enabled && value === currentValue) {
                    nextValue = allowed[0];
                }
            });

            if (Number.isNaN(currentValue) || nextValue !== currentValue) {
                climate.setStationMode(nextValue, { silent: true, skipRefresh: true });
            } else if (opts.silent) {
                climate.setStationMode(currentValue, { silent: true, skipRefresh: true });
            }

            if (!(opts.skipStationRefresh || (allowed.length === 1 && allowed[0] === 4))) {
                climate.refreshStationSelection();
            } else if (allowed.length === 1 && allowed[0] === 4 && climate.stationSelect) {
                climate.stationSelect.innerHTML = "";
            }
        };

        climate.applyDataset = function (catalogId, options) {
            var dataset = climate.getDataset(catalogId);
            if (!dataset) {
                return null;
            }
            if (climate.datasetId !== dataset.catalog_id) {
                invalidateStationLists();
            }
            climate.datasetId = dataset.catalog_id || null;
            if (climate.catalogHiddenInput) {
                climate.catalogHiddenInput.value = dataset.catalog_id || "";
            }
            if (climate.modeHiddenInput) {
                climate.modeHiddenInput.value = dataset.climate_mode !== undefined && dataset.climate_mode !== null
                    ? String(dataset.climate_mode)
                    : "";
            }
            if (climate.datasetRadios && climate.datasetRadios.length > 0) {
                setRadioValue(climate.datasetRadios, dataset.catalog_id);
            }
            updateDewpoint(dataset.climate_mode);
            climate.updateDatasetMessage(dataset);
            climate.updateSectionVisibility(dataset);
            climate.updateBuildButtonVisibility(dataset);
            climate.updateSpatialModes(dataset, options || {});
            climate.updateStationModes(dataset, options || {});
            climate.updateStationVisibility(dataset);
            climate.resetParPreview();
            climate.events.emit("climate:dataset:mode", {
                catalogId: dataset.catalog_id,
                climateMode: dataset.climate_mode
            });
            return dataset;
        };

        climate.handleDatasetChange = function (catalogId) {
            infoAdapter.text("");
            stacktraceAdapter.text("");

            var dataset = climate.applyDataset(catalogId, { skipPersist: true, skipStationRefresh: true });
            if (!dataset) {
                return;
            }
            climate.events.emit("climate:dataset:changed", {
                catalogId: dataset.catalog_id,
                dataset: dataset
            });

            climate.setCatalogMode(dataset.catalog_id, dataset.climate_mode)
                .then(function () {
                    var stationModes = ensureArray(dataset.station_modes)
                        .map(function (value) {
                            return parseInteger(value, null);
                        })
                        .filter(function (value) {
                            return value !== null && !Number.isNaN(value);
                        });
                    if (stationModes.length === 1 && stationModes[0] === 4 && climate.stationSelect) {
                        climate.stationSelect.innerHTML = "";
                    } else {
                        climate.refreshStationSelection();
                    }
                    climate.viewStationMonthlies();
                })
                .catch(function (error) {
                    handleError(error);
                });
        };

        climate.setCatalogMode = function (catalogId, mode) {
            infoAdapter.text("");
            stacktraceAdapter.text("");

            var payload = {};
            var normalizedMode = parseInteger(mode, null);
            if (normalizedMode !== null && !Number.isNaN(normalizedMode)) {
                payload.mode = normalizedMode;
            }
            if (catalogId !== undefined && catalogId !== null && catalogId !== "") {
                payload.catalog_id = catalogId;
            }
            return http.postJson(url_for_run("tasks/set_climate_mode/"), payload, { form: formElement })
                .then(function (response) {
                    var body = response.body || {};
                    climate.triggerEvent("CLIMATE_SETMODE_TASK_COMPLETED", body);
                    return body;
                })
                .catch(function (error) {
                    handleError(error);
                    return Promise.reject(error);
                });
        };

        var stationListRevision = 0;
        var stationLists = new Map();
        var pendingStationSave = null;

        function invalidateStationLists() {
            stationListRevision += 1;
            stationLists.clear();
        }

        function invalidateAfterJob(payload) {
            // Polling restores finished jobs at startup. Those completions must
            // not cancel the initial search. New jobs always invalidate.
            if (payload && payload.source === "poll" && payload.status &&
                    Date.parse(payload.status.ended_at) < window.performance.timeOrigin) {
                var context = window.runContext || {};
                var initialClimate = context.controllers && context.controllers.climate;
                if (payload.job_id && (Object.values(context.jobIds || {}).includes(payload.job_id) ||
                        (initialClimate && initialClimate.job_id === payload.job_id))) {
                    return;
                }
            }
            invalidateStationLists();
        }

        // controlBase dispatches these completion events from the watershed forms.
        ["BUILD_CHANNELS_TASK_COMPLETED", "SET_OUTLET_TASK_COMPLETED",
            "BUILD_SUBCATCHMENTS_TASK_COMPLETED", "WATERSHED_ABSTRACTION_TASK_COMPLETED"
        ].forEach(function (eventName) {
            document.addEventListener(eventName, function (event) {
                // Outlet bootstrap also sends an empty event to show the saved outlet.
                if (eventName === "SET_OUTLET_TASK_COMPLETED" && !event.detail) {
                    return;
                }
                invalidateAfterJob(event.detail);
            });
        });

        climate.setStationMode = function (mode, options) {
            stationListRevision += 1;
            var opts = options || {};
            var parsedMode = parseInteger(mode, -1);
            setRadioValue(climate.stationModeRadios, parsedMode);

            if (parsedMode !== 4) {
                climate._previousStationMode = parsedMode;
            }

            if (opts.silent) {
                if (!opts.skipRefresh) {
                    climate.refreshStationSelection({ reuse: true });
                }
                climate.events.emit("climate:station:mode", { mode: parsedMode, silent: true });
                return Promise.resolve(null);
            }

            infoAdapter.text("");
            stacktraceAdapter.text("");

            climate.events.emit("climate:station:mode", { mode: parsedMode, silent: false });

            return http.postJson(url_for_run("tasks/set_climatestation_mode/"), { mode: parsedMode }, { form: formElement })
                .then(function (response) {
                    var body = response.body || {};
                    var eventPayload = Object.assign({}, body, {
                        mode: parsedMode,
                        skipRefresh: Boolean(opts.skipRefresh),
                        skipMonthlies: Boolean(opts.skipMonthlies)
                    });
                    climate.triggerEvent("CLIMATE_SETSTATIONMODE_TASK_COMPLETED", eventPayload);
                    return body;
                })
                .catch(function (error) {
                    handleError(error);
                    return Promise.reject(error);
                });
        };

        climate.setSpatialMode = function (mode, options) {
            var opts = options || {};
            var parsedMode = parseInteger(mode, 0);
            setRadioValue(climate.spatialModeRadios, parsedMode);
            climate.updateSpatialModeHelp(parsedMode);
            climate.adjustSpatialModeFieldSpacing();

            if (opts.silent) {
                return Promise.resolve(null);
            }

            infoAdapter.text("");
            stacktraceAdapter.text("");

            return http.postJson(url_for_run("tasks/set_climate_spatialmode/"), { spatialmode: parsedMode }, { form: formElement })
                .then(function (response) {
                    var body = response.body || {};
                    climate.triggerEvent("CLIMATE_SETSPATIALMODE_TASK_COMPLETED", body);
                    return body;
                })
                .catch(function (error) {
                    handleError(error);
                    return Promise.reject(error);
                });
        };

        climate.refreshStationSelection = function (options) {
            var revision = ++stationListRevision;
            if (!climate.stationSelect) {
                return;
            }
            var mode = parseInteger(getRadioValue(climate.stationModeRadios), -1);
            if (mode === -1 || mode === 4) {
                return;
            }

            infoAdapter.text("");
            stacktraceAdapter.text("");
            climate.resetParPreview();

            var endpoint = null;
            if (mode === 0) {
                endpoint = url_for_run("view/closest_stations/");
            } else if (mode === 1) {
                endpoint = url_for_run("view/heuristic_stations/");
            } else if (mode === 2) {
                endpoint = url_for_run("view/eu_heuristic_stations/");
            } else if (mode === 3) {
                endpoint = url_for_run("view/au_heuristic_stations/");
            }
            if (!endpoint) {
                return;
            }

            // The list includes the saved selection. Wait for an outstanding edit.
            if (pendingStationSave) {
                pendingStationSave.refreshRevision = revision;
                return;
            }

            var entry = stationLists.get(endpoint);
            if (entry && entry.pending) {
                entry.revision = revision;
                return;
            }

            function displayList(html) {
                if (html) {
                    climate.stationSelect.innerHTML = html;
                }
                climate.triggerEvent("CLIMATE_SETSTATION_TASK_COMPLETED", { mode: mode });
                climate.events.emit("climate:station:list:loaded", { mode: mode });
            }

            climate.events.emit("climate:station:list:loading", { mode: mode });
            if (options && options.reuse && entry && entry.station === climate.stationSelect.value) {
                displayList(entry.html);
                return;
            }

            entry = { pending: true, revision: revision };
            stationLists.set(endpoint, entry);
            http.request(endpoint, { params: { mode: mode } })
                .then(function (response) {
                    if (stationLists.get(endpoint) !== entry) {
                        return;
                    }
                    stationLists.delete(endpoint);
                    if (entry.revision !== stationListRevision) {
                        return;
                    }
                    if (typeof response.body !== "string") {
                        handleError(response.body);
                        return;
                    }
                    if (!response.body.trim()) {
                        displayList("");
                        return;
                    }
                    displayList(response.body);
                    var select = climate.stationSelect;
                    var selected = select.selectedOptions[0];
                    // One row could be only an off-list saved choice. A browser
                    // default without a server selection is also inconclusive.
                    if (entry.revision === stationListRevision && select.options.length > 1 &&
                            selected && selected.defaultSelected && !selected.disabled && selected.value) {
                        stationLists.set(endpoint, { station: selected.value, html: response.body });
                    }
                })
                .catch(function (error) {
                    if (stationLists.get(endpoint) === entry) {
                        stationLists.delete(endpoint);
                    }
                    if (entry.revision === stationListRevision) {
                        handleError(error);
                    }
                });
        };

        climate.setStation = function (station) {
            var selectedStation = station;
            if (selectedStation === undefined || selectedStation === null) {
                selectedStation = climate.stationSelect ? climate.stationSelect.value : null;
            }
            if (!selectedStation) {
                return;
            }

            infoAdapter.text("");
            stacktraceAdapter.text("");

            invalidateStationLists();
            var save = {};
            pendingStationSave = save;
            climate.events.emit("climate:station:selected", { station: selectedStation });

            http.postJson(url_for_run("tasks/set_climatestation/"), { station: selectedStation }, { form: formElement })
                .then(function (response) {
                    if (pendingStationSave !== save) {
                        return;
                    }
                    pendingStationSave = null;
                    climate.triggerEvent("CLIMATE_SETSTATION_TASK_COMPLETED", response.body || {});
                    climate.resetParPreview();
                    if (save.refreshRevision === stationListRevision) {
                        climate.refreshStationSelection();
                    }
                })
                .catch(function (error) {
                    if (pendingStationSave === save) {
                        pendingStationSave = null;
                    }
                    handleError(error);
                });
        };

        climate.viewStationMonthlies = function () {
            if (!climate.monthliesContainer) {
                return;
            }
            var project = window.Project && typeof window.Project.getInstance === "function" ? window.Project.getInstance() : null;
            http.request(url_for_run("view/climate_monthlies/"), { params: {} })
                .then(function (response) {
                    var body = response.body;
                    climate.monthliesContainer.innerHTML = typeof body === "string" ? body : "";
                    if (project && typeof project.set_preferred_units === "function") {
                        project.set_preferred_units();
                    }
                })
                .catch(function (error) {
                    handleError(error);
                });
        };

        climate.handlePrecipScalingModeChange = function (mode) {
            var parsedMode = parseInteger(mode, -1);
            if (climate.precipModeRadios && climate.precipModeRadios.length > 0) {
                setRadioValue(climate.precipModeRadios, parsedMode);
            }
            if (climate.precipSections) {
                climate.precipSections.forEach(function (section) {
                    if (!section || !section.getAttribute) {
                        return;
                    }
                    var key = parseInteger(section.getAttribute("data-precip-section"), -1);
                    section.hidden = key !== parsedMode;
                });
            }
            climate.events.emit("climate:precip:mode", { mode: parsedMode });
        };

        climate.report = function () {
            if (pendingReport) {
                return;
            }
            var requestId = ++reportRequest;
            var project = window.Project && typeof window.Project.getInstance === "function" ? window.Project.getInstance() : null;
            http.request(url_for_run("report/climate/"), { params: {}, method: "GET" })
                .then(function (response) {
                    if (requestId !== reportRequest) {
                        return;
                    }
                    var body = response.body;
                    if (infoAdapter && typeof infoAdapter.html === "function") {
                        infoAdapter.html(typeof body === "string" ? body : "");
                    } else if (infoElement) {
                        infoElement.innerHTML = typeof body === "string" ? body : "";
                    }
                    var activeFile = infoElement && infoElement.querySelector("[data-climate-active-filename]");
                    updateCurrentCliFilename(activeFile ? activeFile.textContent : null);
                    if (project && typeof project.set_preferred_units === "function") {
                        project.set_preferred_units();
                    }
                })
                .catch(function (error) {
                    if (requestId === reportRequest) {
                        handleError(error);
                    }
                });
        };

        function normalizePayloadScalar(value) {
            if (Array.isArray(value)) {
                for (var i = value.length - 1; i >= 0; i -= 1) {
                    var candidate = value[i];
                    if (candidate === undefined || candidate === null) {
                        continue;
                    }
                    var trimmedCandidate = String(candidate).trim();
                    if (trimmedCandidate !== "") {
                        return trimmedCandidate;
                    }
                }
                if (value.length > 0 && value[value.length - 1] !== undefined && value[value.length - 1] !== null) {
                    return String(value[value.length - 1]).trim();
                }
                return "";
            }
            if (value === undefined || value === null) {
                return "";
            }
            return String(value).trim();
        }

        function readTrimmedFieldValue(fieldId) {
            if (!formElement || !fieldId) {
                return null;
            }
            var field = formElement.querySelector("#" + fieldId);
            if (!field || field.value === undefined || field.value === null) {
                return null;
            }
            return String(field.value).trim();
        }

        climate.mergeYearBoundsPayload = function (payload) {
            var normalized = payload && typeof payload === "object" ? payload : {};
            var yearFields = [
                "observed_start_year",
                "observed_end_year",
                "future_start_year",
                "future_end_year"
            ];

            yearFields.forEach(function (fieldName) {
                var fromDom = readTrimmedFieldValue(fieldName);
                if (fromDom !== null) {
                    normalized[fieldName] = fromDom;
                    return;
                }
                normalized[fieldName] = normalizePayloadScalar(normalized[fieldName]);
            });

            return normalized;
        };

        climate.build = function () {
            if (savingDewpoint && Number(climate.modeHiddenInput.value) === 11) {
                statusAdapter.text("Wait for the dew point setting to save, then build climate.");
                return;
            }
            if (!climate._statusStreamHandle) {
                climate.attachStatusStream({ autoConnect: false });
            }
            climate.connect_status_stream(climate);

            var taskMsg = "Building climate";
            var submission = beginClimateSubmission();
            climate.reset_panel_state(climate, { taskMessage: taskMsg });

            var payload = climate.mergeYearBoundsPayload(forms.serializeForm(formElement, { format: "json" }));
            delete payload.checkbox_clip_dewpoint_to_tmin;
            climate.events.emit("climate:build:started", { payload: payload });

            http.postJsonWithSessionToken(
                url_for_run("build-climate", { prefix: "/rq-engine/api" }),
                payload,
                { form: formElement }
            )
                .then(function (response) {
                    if (pendingReport !== submission) { return; }
                    var body = response.body || {};
                    if (body.job_id) {
                        resetCompletionSeen();
                        submission.jobId = body.job_id;
                        var message = "build_climate job submitted: " + body.job_id;
                        statusAdapter.html(message);
                        climate.appendStatus(message);
                        climate.poll_completion_event = "CLIMATE_BUILD_TASK_COMPLETED";
                        climate.set_rq_job_id(climate, body.job_id);
                        climate.events.emit("climate:build:completed", { job_id: body.job_id, payload: payload });
                        return;
                    }
                    climate.pushResponseStacktrace(climate, body);
                    climate.events.emit("climate:build:failed", { payload: payload, response: body });
                })
                .catch(function (error) {
                    if (pendingReport !== submission) { return; }
                    handleError(error);
                    climate.events.emit("climate:build:failed", { payload: payload, error: error });
                });
        };

        climate.upload_cli = function () {
            if (!climate._statusStreamHandle) {
                climate.attachStatusStream({ autoConnect: false });
            }
            climate.connect_status_stream(climate);

            var taskMsg = "Uploading climate CLI";
            var submission = beginClimateSubmission();
            climate.reset_panel_state(climate, { taskMessage: taskMsg, hintTarget: climate.hintUpload });
            var formData = new FormData(formElement);
            http.requestWithSessionToken(url_for_run("tasks/upload-cli/", { prefix: "/rq-engine/api" }), {
                method: "POST",
                body: formData,
                form: formElement
            }).then(function (response) {
                if (pendingReport !== submission) { return; }
                var body = response.body || {};
                resetCompletionSeen();
                if (body.job_id) {
                    submission.jobId = body.job_id;
                    var message = "upload_cli job submitted: " + body.job_id;
                    statusAdapter.html(message);
                    climate.appendStatus(message);
                    climate.poll_completion_event = "CLIMATE_BUILD_TASK_COMPLETED";
                    var previousHint = climate.hint;
                    if (climate.hintUpload) {
                        climate.hint = climate.hintUpload;
                    }
                    climate.set_rq_job_id(climate, body.job_id);
                    climate.hint = previousHint;
                    climate.events.emit("climate:upload:completed", { job_id: body.job_id });
                    return;
                }
                pendingReport = null;
                climate.appendStatus("User-defined climate uploaded successfully.");
                climate.triggerEvent("CLIMATE_BUILD_TASK_COMPLETED", body);
                climate.events.emit("climate:upload:completed", body);
            }).catch(function (error) {
                if (pendingReport !== submission) { return; }
                handleError(error);
                climate.events.emit("climate:upload:failed", { error: error });
            });
        };

        climate.set_use_gridmet_wind_when_applicable = function (state) {
            var normalizedState = Boolean(state);
            statusAdapter.html("Setting use_gridmet_wind_when_applicable (" + normalizedState + ")...");
            stacktraceAdapter.text("");

            http.postJson(url_for_run("tasks/set_use_gridmet_wind_when_applicable/"), { state: normalizedState }, { form: formElement })
                .then(function (response) {
                    var message = "use_gridmet_wind_when_applicable updated.";
                    statusAdapter.html(message);
                    climate.appendStatus(message);
                    climate.events.emit("climate:gridmet:updated", { state: normalizedState });
                })
                .catch(function (error) {
                    handleError(error);
                });
        };

        climate.set_adjust_mx_pt5 = function (state) {
            var normalizedState = Boolean(state);
            statusAdapter.html("Setting adjust_mx_pt5 (" + normalizedState + ")...");
            stacktraceAdapter.text("");

            http.postJson(url_for_run("tasks/set_adjust_mx_pt5/"), { state: normalizedState }, { form: formElement })
                .then(function (response) {
                    var message = "adjust_mx_pt5 updated.";
                    statusAdapter.html(message);
                    climate.appendStatus(message);
                    climate.events.emit("climate:mxpt5:updated", { state: normalizedState });
                })
                .catch(function (error) {
                    handleError(error);
                });
        };

        climate.set_silent_pass_observed_quality_guard = function (state) {
            var normalizedState = Boolean(state);
            statusAdapter.html("Setting silent_pass_observed_quality_guard (" + normalizedState + ")...");
            stacktraceAdapter.text("");

            http.postJson(url_for_run("tasks/set_silent_pass_observed_quality_guard/"), { state: normalizedState }, { form: formElement })
                .then(function () {
                    var message = "silent_pass_observed_quality_guard updated.";
                    statusAdapter.html(message);
                    climate.appendStatus(message);
                    climate.events.emit("climate:silent-pass-observed-quality-guard:updated", { state: normalizedState });
                })
                .catch(function (error) {
                    handleError(error);
                });
        };

        climate.setBuildMode = function (mode, options) {
            var opts = options || {};
            var parsedMode = parseInteger(mode, 0);
            if (climate.buildModeRadios && climate.buildModeRadios.length > 0) {
                setRadioValue(climate.buildModeRadios, parsedMode);
            }
            if (parsedMode === 1) {
                if (climate.userDefinedSection) {
                    dom.show(climate.userDefinedSection);
                }
                if (climate.cligenSection) {
                    dom.hide(climate.cligenSection);
                }
                if (!opts.skipStationMode) {
                    climate.setStationMode(4, { silent: false, skipRefresh: true });
                    if (climate.stationSelect) {
                        climate.stationSelect.innerHTML = "";
                    }
                }
            } else {
                if (climate.userDefinedSection) {
                    dom.hide(climate.userDefinedSection);
                }
                if (climate.cligenSection) {
                    dom.show(climate.cligenSection);
                }
                if (!opts.skipStationMode) {
                    var restoreMode = climate._previousStationMode;
                    if (restoreMode === null || restoreMode === undefined || restoreMode === 4) {
                        restoreMode = 0;
                    }
                    climate.setStationMode(restoreMode, { silent: false });
                }
            }
        };

        climate.handleBuildModeChange = function (value) {
            climate.setBuildMode(value, { skipStationMode: false });
        };

        climate.handleModeChange = function (value) {
            var parsedMode = parseInteger(value, null);
            if (climate.modeHiddenInput) {
                climate.modeHiddenInput.value = parsedMode !== null && !Number.isNaN(parsedMode) ? String(parsedMode) : "";
            }
            updateDewpoint(parsedMode);
            climate.setCatalogMode(climate.datasetId, parsedMode)
                .then(function () {
                    climate.viewStationMonthlies();
                })
                .catch(function (error) {
                    handleError(error);
                });
        };

        var baseTriggerEvent = climate.triggerEvent.bind(climate);
        climate.triggerEvent = function (eventName, payload) {
            var normalized = eventName ? String(eventName).toUpperCase() : "";
            if (normalized === "CLIMATE_SETSTATIONMODE_TASK_COMPLETED") {
                var skipRefresh = payload && payload.skipRefresh;
                var skipMonthlies = payload && payload.skipMonthlies;
                if (!skipRefresh) {
                    climate.refreshStationSelection({ reuse: true });
                }
                if (!skipMonthlies) {
                    climate.viewStationMonthlies();
                }
            } else if (normalized === "CLIMATE_SETSTATION_TASK_COMPLETED") {
                climate.viewStationMonthlies();
            } else if (normalized === "CLIMATE_BUILD_TASK_COMPLETED" || normalized === "CLIMATE_BUILD_COMPLETE") {
                if (pendingReport) {
                    if (!pendingReport.jobId || pendingReport.jobId !== climate.rq_job_id ||
                        (payload && payload.job_id && payload.job_id !== pendingReport.jobId)) {
                        return;
                    }
                    pendingReport = null;
                }
                if (climate._completion_seen) {
                    return baseTriggerEvent(eventName, payload);
                }
                climate._completion_seen = true;
                invalidateAfterJob(payload);
                climate.report();
            }
            return baseTriggerEvent(eventName, payload);
        };

        if (typeof dom.delegate === "function") {
            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"dataset\"]", function (event, matched) {
                event.preventDefault();
                var value = matched ? matched.value : null;
                climate.handleDatasetChange(value);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"station-mode\"]", function (event, matched) {
                event.preventDefault();
                var value = matched ? matched.value : null;
                climate.setStationMode(value);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"spatial-mode\"]", function (event, matched) {
                event.preventDefault();
                var value = matched ? matched.value : null;
                climate.setSpatialMode(value);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"mode\"]", function (event, matched) {
                event.preventDefault();
                var value = matched ? matched.value : null;
                climate.handleModeChange(value);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"station-select\"]", function (event, matched) {
                event.preventDefault();
                var value = matched ? matched.value : null;
                climate.setStation(value);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"precip-mode\"]", function (event, matched) {
                event.preventDefault();
                var value = matched ? matched.value : null;
                climate.handlePrecipScalingModeChange(value);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"gridmet-wind\"]", function (event, matched) {
                event.preventDefault();
                var checked = matched ? matched.checked : false;
                climate.set_use_gridmet_wind_when_applicable(checked);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", '[data-climate-action="clip-dewpoint-to-tmin"]', saveDewpoint));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"adjust-mx-pt5\"]", function (event, matched) {
                event.preventDefault();
                var checked = matched ? matched.checked : false;
                climate.set_adjust_mx_pt5(checked);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"silent-pass-observed-quality-guard\"]", function (event, matched) {
                event.preventDefault();
                var checked = matched ? matched.checked : false;
                climate.set_silent_pass_observed_quality_guard(checked);
            }));

            climate._delegates.push(dom.delegate(formElement, "change", "[data-climate-action=\"build-mode\"]", function (event, matched) {
                event.preventDefault();
                var value = matched ? matched.value : null;
                climate.handleBuildModeChange(value);
            }));

            climate._delegates.push(dom.delegate(formElement, "click", "[data-climate-action=\"upload-cli\"]", function (event) {
                event.preventDefault();
                climate.upload_cli();
            }));

            climate._delegates.push(dom.delegate(formElement, "click", "[data-climate-action=\"build\"]", function (event) {
                event.preventDefault();
                climate.build();
            }));
        }

        var initialDatasetId = null;
        if (climate.catalogHiddenInput && climate.catalogHiddenInput.value) {
            initialDatasetId = climate.catalogHiddenInput.value;
        }
        if (!initialDatasetId && climate.datasetRadios && climate.datasetRadios.length > 0) {
            var radioValue = getRadioValue(climate.datasetRadios);
            if (radioValue !== null) {
                initialDatasetId = radioValue;
            }
        }
        if (initialDatasetId) {
            climate.applyDataset(initialDatasetId, { initial: true, skipPersist: true, skipStationRefresh: true });
        }

        var initialPrecip = dom.qs("input[name=\"precip_scaling_mode\"]:checked", formElement);
        if (initialPrecip) {
            climate.handlePrecipScalingModeChange(initialPrecip.value);
        } else {
            climate.handlePrecipScalingModeChange(null);
        }

        if (climate.buildModeRadios && climate.buildModeRadios.length > 0) {
            var initialBuildMode = getRadioValue(climate.buildModeRadios);
            climate.setBuildMode(initialBuildMode, { skipStationMode: true });
        }

        climate.attachStatusStream({ autoConnect: false });
        // Load station data once here, including on pages without run bootstrap.
        climate.refreshStationSelection();
        climate.viewStationMonthlies();

        var reportTriggered = false;

        climate.bootstrap = function bootstrap(context) {
            var ctx = context || {};
            var helper = window.WCControllerBootstrap || null;
            var controllerContext = helper && typeof helper.getControllerContext === "function"
                ? helper.getControllerContext(ctx, "climate")
                : ((ctx.controllers && ctx.controllers.climate) || {});

            var jobId = controllerContext.job_id || null;

            if (typeof climate.set_rq_job_id === "function") {
                if (jobId) {
                    climate.poll_completion_event = "CLIMATE_BUILD_TASK_COMPLETED";
                }
                climate.set_rq_job_id(climate, jobId);
            }
            if (controllerContext.jobDetailsUnavailable) {
                climate.on_job_details_unavailable();
            }

            var precipMode = controllerContext.precipScalingMode;
            if (precipMode === undefined && ctx.data && ctx.data.climate) {
                precipMode = ctx.data.climate.precipScalingMode;
            }
            if (precipMode === undefined && climate.form) {
                var selected = climate.form.querySelector('input[name="precip_scaling_mode"]:checked');
                if (selected) {
                    precipMode = selected.value;
                }
            }
            if (typeof climate.handlePrecipScalingModeChange === "function") {
                climate.handlePrecipScalingModeChange(precipMode);
            }

            var climateData = (ctx.data && ctx.data.climate) || {};
            var hasClimate = controllerContext.hasClimate;
            if (hasClimate === undefined) {
                hasClimate = climateData.hasClimate;
            }
            if (hasClimate && !reportTriggered && typeof climate.report === "function") {
                climate.report();
                reportTriggered = true;
            }

            return climate;
        };

        return climate;
    }

    function initialise() {
        if (!instance) {
            instance = createInstance();
        }
        return instance;
    }

    if (typeof document !== "undefined") {
        var bootstrapClimate = function () {
            if (!document.getElementById("climate_form")) {
                return;
            }
            try {
                Climate.getInstance();
            } catch (err) {
                console.error("[Climate] Initialisation failed:", err);
            }
        };
        if (document.readyState === "loading") {
            document.addEventListener("DOMContentLoaded", bootstrapClimate, { once: true });
        } else {
            setTimeout(bootstrapClimate, 0);
        }
    }

    return {
        getInstance: function () {
            return initialise();
        }
    };
}());

if (typeof globalThis !== "undefined") {
    globalThis.Climate = Climate;
}
