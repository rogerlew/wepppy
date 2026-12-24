function coordRound(v) {
    var w = Math.floor(v);
    var d = v - w;
    d = Math.round(d * 10000) / 10000;
    return w + d;
}

// utility function to be used by ControlBase subclasses to build URLs for pup runs.
// not to be used elsewhere.
function url_for_run(url, options) {
    var sitePrefix = "";
    if (typeof window.site_prefix === "string" && window.site_prefix) {
        sitePrefix = window.site_prefix.replace(/\/+$/, "");
    }

    function normalizePrefix(prefix) {
        if (!prefix) {
            return "";
        }
        if (prefix === "/") {
            return "";
        }
        if (prefix.charAt(0) !== "/") {
            prefix = "/" + prefix;
        }
        return prefix.replace(/\/+$/, "");
    }

    var outputPrefix = sitePrefix;
    var runIdOverride;
    var configOverride;
    if (options !== undefined) {
        if (typeof options === "string") {
            outputPrefix = normalizePrefix(options);
        } else if (options && typeof options === "object") {
            if (Object.prototype.hasOwnProperty.call(options, "prefix")) {
                outputPrefix = normalizePrefix(options.prefix);
            }
            if (Object.prototype.hasOwnProperty.call(options, "runId")) {
                runIdOverride = options.runId;
            } else if (Object.prototype.hasOwnProperty.call(options, "runid")) {
                runIdOverride = options.runid;
            }
            if (Object.prototype.hasOwnProperty.call(options, "config")) {
                configOverride = options.config;
            }
        }
    }

    function resolveRunContextFromLocation() {
        var path = window.location && window.location.pathname ? window.location.pathname : "";
        var prefix = sitePrefix;
        if (prefix && prefix !== "/" && prefix.charAt(0) !== "/") {
            prefix = "/" + prefix;
        }
        if (prefix && path.indexOf(prefix) === 0) {
            path = path.slice(prefix.length);
        }

        var parts = path.split("/").filter(function (segment) {
            return segment.length > 0;
        });
        var runsIndex = parts.indexOf("runs");
        if (runsIndex === -1 || parts.length <= runsIndex + 2) {
            return null;
        }
        return {
            runId: decodeURIComponent(parts[runsIndex + 1]),
            config: decodeURIComponent(parts[runsIndex + 2])
        };
    }

    var normalizedUrl = url || "";
    if (normalizedUrl.charAt(0) === "/") {
        normalizedUrl = normalizedUrl.substring(1);
    }

    var resolved = resolveRunContextFromLocation();
    var activeRunId = resolved && resolved.runId ? resolved.runId : (typeof window.runId === "string" ? window.runId : "");
    var activeConfig = resolved && resolved.config ? resolved.config : (typeof window.config === "string" ? window.config : "");

    if (runIdOverride !== undefined && runIdOverride !== null) {
        activeRunId = String(runIdOverride).trim();
    }
    if (configOverride !== undefined && configOverride !== null) {
        activeConfig = String(configOverride).trim();
    }

    // When rendering legacy pup runs, prefer composing an Omni composite runid
    // instead of propagating `?pup=` for supported omni scenarios/contrasts.
    if (
        (runIdOverride === undefined || runIdOverride === null) &&
        activeRunId &&
        activeRunId.indexOf(";;") === -1
    ) {
        var pupRelpath = "";
        try {
            if (typeof globalThis !== "undefined" && typeof globalThis.pup_relpath === "string") {
                pupRelpath = globalThis.pup_relpath;
            } else if (typeof window !== "undefined" && typeof window.pup_relpath === "string") {
                pupRelpath = window.pup_relpath;
            }
        } catch (noop) {
            pupRelpath = "";
        }

        if (pupRelpath) {
            var normalizedPup = String(pupRelpath || "")
                .trim()
                .replace(/\\/g, "/")
                .replace(/^\/+/, "")
                .replace(/\/+$/, "");
            if (normalizedPup.indexOf("_pups/") === 0) {
                normalizedPup = normalizedPup.slice("_pups/".length);
            }

            if (normalizedPup.indexOf("omni/scenarios/") === 0) {
                var scenarioName = normalizedPup.slice("omni/scenarios/".length).replace(/\/+$/, "");
                if (scenarioName && scenarioName.indexOf("/") === -1) {
                    activeRunId = activeRunId + ";;omni;;" + scenarioName;
                }
            } else if (normalizedPup.indexOf("omni/contrasts/") === 0) {
                var contrastId = normalizedPup.slice("omni/contrasts/".length).replace(/\/+$/, "");
                if (contrastId && contrastId.indexOf("/") === -1) {
                    activeRunId = activeRunId + ";;omni-contrast;;" + contrastId;
                }
            }
        }
    }

    var runScopedPath = normalizedUrl;
    if (activeRunId && activeConfig) {
        runScopedPath = "runs/" + encodeURIComponent(activeRunId) + "/" + encodeURIComponent(activeConfig) + "/";
        if (normalizedUrl) {
            runScopedPath += normalizedUrl;
        }
    }

    if (runScopedPath.charAt(0) !== "/") {
        runScopedPath = "/" + runScopedPath;
    }

    return outputPrefix + runScopedPath;
}

// A worker can finish before the web host sees the channel files on shared storage.
const delineationDelays = [1000, 2000, 4000, 8000, 16000];
window.readChannelDelineationPass = async function (requestPass, isCurrentBuild, onWaiting) {
    for (let attempt = 0; ; attempt += 1) {
        if (isCurrentBuild && !isCurrentBuild()) {
            return null;
        }
        const result = await requestPass();
        if (isCurrentBuild && !isCurrentBuild()) {
            return null;
        }
        const body = result && Object.prototype.hasOwnProperty.call(result, "body") ? result.body : result;
        const pass = parseInt(body, 10);
        if (pass !== 0 || !isCurrentBuild || attempt === delineationDelays.length) {
            return pass;
        }
        if (attempt === 0) {
            onWaiting();
        }
        await new Promise(resolve => setTimeout(resolve, delineationDelays[attempt]));
    }
};

// Each layer owns its pending request and notice. A newer show supersedes even
// a response already in flight, including a pass-one read during abstraction.
window.createDelineationMapReader = function (control, notice, label, onUnavailable) {
    let generation = 0;
    function display(message) {
        if (notice) {
            notice.textContent = message;
            notice.hidden = !message;
        }
    }
    return function begin(isCurrentBuild) {
        const id = ++generation;
        display("");
        function isCurrent() {
            return id === generation && (!isCurrentBuild || isCurrentBuild());
        }
        function fail(error) {
            if (!isCurrent()) {
                return;
            }
            const status = error.status ? " (HTTP " + error.status + ")" : "";
            const message = status || !error.message
                ? "Unable to load the " + label + " map" + status + "."
                : error.message;
            display(message);
            onUnavailable?.();
            control.pushResponseStacktrace(control, error.body || { error: { message } }, { preserveSummary: true });
        }
        async function read(request) {
            for (let attempt = 0; isCurrent(); attempt += 1) {
                try {
                    const data = await request();
                    if (isCurrent()) {
                        display("");
                        return data;
                    }
                } catch (error) {
                    if (!isCurrent()) {
                        break;
                    }
                    if (!isCurrentBuild || error.status !== 404 ||
                        error.body?.error?.code !== "delineation_map_unavailable") {
                        throw error;
                    }
                    if (attempt === delineationDelays.length) {
                        onUnavailable?.();
                        display("The " + label + " map file is still unavailable. Reload the page to check again.");
                        return null;
                    }
                    if (attempt === 0) {
                        display("Waiting for the " + label + " map file…");
                    }
                    await new Promise(resolve => setTimeout(resolve, delineationDelays[attempt]));
                }
            }
            if (id === generation) {
                display("");
            }
            return null;
        }
        return { read, isCurrent, fail };
    };
};

// Polling restores retained job IDs even if the run now has different layers.
// As in climate.js, the initial read already covers work finished before navigation.
window.isHistoricalDelineation = function (jobId, payload) {
    // RQ truncates the end time to seconds. A job in the navigation second
    // may still have finished after the page opened.
    const navigationSecond = Math.floor(window.performance.timeOrigin / 1000) * 1000;
    return jobId && payload?.source === "poll" && payload.job_id === jobId &&
        Date.parse(payload.status?.ended_at) < navigationSecond;
};

window.refreshSubcatchmentMaps = function (sub) {
    const build = sub._completion_seen;
    if (build.mapsRequested) {
        return;
    }
    build.mapsRequested = true;
    const jobId = sub.rq_job_id;
    const isCurrentBuild = () => sub._completion_seen === build && sub.rq_job_id === jobId;
    sub.show({ isCurrentBuild });
    try {
        window.ChannelDelineation?.getInstance()?.show?.({ subcatchmentBuild: isCurrentBuild });
    } catch (error) {
        console.warn("[Subcatchment] Unable to show channel delineation", error);
    }
};

if (typeof globalThis !== "undefined") {
    globalThis.url_for_run = url_for_run;
}
if (typeof window !== "undefined") {
    window.url_for_run = url_for_run;
}

function pass() {
    return undefined;

} const fromHex = (rgbHex, alpha = 0.5) => {
    // Validate hex input
    if (!rgbHex || typeof rgbHex !== 'string') {
        console.warn(`Invalid hex value: ${rgbHex}. Returning default color.`);
        return { r: 0, g: 0, b: 0, a: 1 };
    }

    // Ensure hex is a valid hex string
    let hex = rgbHex.replace(/^#/, '');
    if (!/^[0-9A-Fa-f]{6}$/.test(hex)) {
        console.warn(`Invalid hex format: ${hex}. Returning default color.`);
        return { r: 0, g: 0, b: 0, a: 1 };
    }

    // Validate alpha
    if (typeof alpha !== 'number' || alpha < 0 || alpha > 1) {
        console.warn(`Invalid alpha value: ${alpha}. Using default alpha: 1.`);
        alpha = 1;
    }

    // Convert hex to RGB and normalize to 0-1 range
    const r = parseInt(hex.substring(0, 2), 16) / 255;
    const g = parseInt(hex.substring(2, 4), 16) / 255;
    const b = parseInt(hex.substring(4, 6), 16) / 255;

    return { r, g, b, a: alpha };
};


function linearToLog(value, minLog, maxLog, maxLinear) {
    if (isNaN(value)) return minLog;
    value = Math.max(0, Math.min(value, maxLinear));

    // Logarithmic mapping: minLog * (maxLog / minLog) ^ (value / maxLinear)
    return minLog * Math.pow(maxLog / minLog, value / maxLinear);
}


function lockButton(buttonId, lockImageId) {
    const button = document.getElementById(buttonId);
    const lockImage = document.getElementById(lockImageId);

    // Disable the button and show the lock image
    button.disabled = true;
    lockImage.style.display = 'inline';
}


function unlockButton(buttonId, lockImageId) {
    const button = document.getElementById(buttonId);
    const lockImage = document.getElementById(lockImageId);

    // Re-enable the button and hide the lock image
    button.disabled = false;
    lockImage.style.display = 'none';
}

// Normalize HTML/text writes across DOM elements, jQuery-style wrappers, and legacy adapters
function applyLabelHtml(label, html) {
    if (!label) {
        return;
    }
    var textFallback = function () {
        try {
            if (label && "textContent" in label) {
                label.textContent = String(html);
            }
        } catch (noop) {
            // ignore
        }
    };

    try {
        var maybeHtml = label && label.html;
        if (typeof maybeHtml === "function") {
            maybeHtml.call(label, html);
            return;
        }
        if ("innerHTML" in label) {
            label.innerHTML = html;
            return;
        }
        if ("textContent" in label) {
            label.textContent = html;
            return;
        }
        textFallback();
    } catch (err) {
        console.warn("applyLabelHtml: failed to write label content, falling back to textContent", err);
        textFallback();
    }
}
if (typeof globalThis !== "undefined") {
    globalThis.applyLabelHtml = applyLabelHtml;
}


const updateRangeMaxLabel_mm = function (r, labelMax) {
    UnitizerClient.ready()
        .then(function (client) {
            var html = client.renderValue(r, 'mm', { includeUnits: true });
            applyLabelHtml(labelMax, html);
        })
        .catch(function (error) {
            console.error("Failed to update unitizer label (mm)", error);
            applyLabelHtml(labelMax, r + ' mm');
        });
};


const updateRangeMaxLabel_kgha = function (r, labelMax) {
    UnitizerClient.ready()
        .then(function (client) {
            var html = client.renderValue(r, 'kg/ha', { includeUnits: true });
            applyLabelHtml(labelMax, html);
        })
        .catch(function (error) {
            console.error("Failed to update unitizer label (kg/ha)", error);
            applyLabelHtml(labelMax, r + ' kg/ha');
        });
};


const updateRangeMaxLabel_tonneha = function (r, labelMax) {
    UnitizerClient.ready()
        .then(function (client) {
            var html = client.renderValue(r, 'tonne/ha', { includeUnits: true });
            applyLabelHtml(labelMax, html);
        })
        .catch(function (error) {
            console.error("Failed to update unitizer label (tonne/ha)", error);
            applyLabelHtml(labelMax, r + ' tonne/ha');
        });
};


function parseBboxText(text) {
    // Keep digits, signs, decimal, scientific notation, commas and spaces
    const toks = text
        .replace(/[^\d\s,.\-+eE]/g, '')
        .split(/[\s,]+/)
        .filter(Boolean)
        .map(Number);

    if (toks.length !== 4 || toks.some(Number.isNaN)) {
        throw new Error("Extent must have exactly 4 numeric values: minLon, minLat, maxLon, maxLat.");
    }

    let [x1, y1, x2, y2] = toks;
    // Normalize (user might give two corners in any order)
    const minLon = Math.min(x1, x2);
    const minLat = Math.min(y1, y2);
    const maxLon = Math.max(x1, x2);
    const maxLat = Math.max(y1, y2);

    // Basic sanity check
    if (minLon >= maxLon || minLat >= maxLat) {
        throw new Error("Invalid extent: ensure minLon < maxLon and minLat < maxLat.");
    }
    return [minLon, minLat, maxLon, maxLat];
}
