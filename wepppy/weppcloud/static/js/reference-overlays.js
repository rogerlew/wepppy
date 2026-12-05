/* Configured reference imagery shared by the project map and GL dashboard. */
(function (global) {
    "use strict";

    function tileUrl(template, index) {
        const expanded = template.replace(/\{([xyz])\}/g, (_, axis) => index[axis]);
        const url = new URL(expanded);
        if (url.protocol !== "https:" || url.origin !== "https://tiles.arcgis.com" || url.username || url.password || url.search || url.hash) {
            throw new Error("Unapproved reference tile URL");
        }
        return url.href;
    }

    function tileLayer(deck, source, activation, onError) {
        return new deck.TileLayer({
            id: "reference-overlay-" + source.id + ":" + activation,
            minZoom: 0, maxZoom: source.max_zoom, tileSize: 256, maxRequests: 8,
            pickable: false,
            async getTileData({ index, signal }) {
                const response = await fetch(tileUrl(source.url, index), {
                    signal, mode: "cors", credentials: "omit", redirect: "error", referrerPolicy: "no-referrer"
                });
                if (response.status === 404 || response.status === 204) return null;
                if (!response.ok) throw new Error("Reference tile unavailable");
                return createImageBitmap(await response.blob());
            },
            onTileError: onError,
            renderSubLayers(props) {
                if (!props.data) return null;
                const { west, south, east, north } = props.tile.bbox;
                return new deck.BitmapLayer(props, {
                    id: props.id + "-image", image: props.data, data: null,
                    bounds: [west, south, east, north], opacity: source.opacity, pickable: false
                });
            }
        });
    }

    function element(tag, text, css) {
        const el = document.createElement(tag);
        if (text) el.textContent = text;
        if (css) el.className = css;
        return el;
    }

    function createLegend(source) {
        const section = element("section");
        section.append(element("h4", source.label));
        for (const entry of source.legend) {
            const row = element("div", "", "wc-legend-item");
            const swatch = element("span", "", "wc-legend-item__swatch");
            if (/^#[\da-f]{6}$/i.test(entry.color)) swatch.style.setProperty("--legend-color", entry.color);
            row.append(swatch, element("span", entry.label));
            section.append(row);
        }
        const credit = element("a", source.credit);
        const url = new URL(source.credit_url);
        if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) {
            throw new TypeError("Invalid reference credit link");
        }
        credit.href = url.href;
        credit.rel = "noreferrer";
        section.append(credit);
        return section;
    }

    function mount(deck, sources, redraw, pickerPanel) {
        const controls = document.getElementById("reference-overlay-controls");
        const legends = document.getElementById("reference-overlay-legends");
        const active = new Map();
        const group = element("fieldset");
        group.append(element("legend", "Reference overlays"));
        const pickerGroup = pickerPanel && element("fieldset", "", "wc-map-layer-control__section");
        if (pickerGroup) {
            pickerGroup.append(element("legend", "Reference overlays", "wc-map-layer-control__title"));
            pickerPanel.append(pickerGroup);
        }
        for (const source of sources) {
            if (!source || typeof source.id !== "string") {
                const warning = element("p", "A saved reference overlay has an invalid definition.");
                warning.setAttribute("role", "status");
                group.append(warning);
                continue;
            }
            const row = element("div");
            const label = element("label");
            const box = element("input");
            box.type = "checkbox";
            box.checked = source.visible;
            label.append(box, document.createTextNode(" " + source.label));
            const status = element("span");
            status.setAttribute("role", "status");
            row.append(label, status);
            group.append(row);
            status.id = "reference-status-" + source.id;
            box.setAttribute("aria-describedby", status.id);
            let pickerBox;
            if (pickerGroup) {
                const pickerLabel = element("label", "", "wc-map-layer-control__item");
                pickerBox = box.cloneNode(false);
                pickerLabel.append(pickerBox, document.createTextNode(" " + source.label));
                pickerGroup.append(pickerLabel);
            }
            let legend;
            try {
                legend = createLegend(source);
            } catch (error) {
                if (error.name !== "TypeError") throw error;
                box.disabled = true;
                box.checked = false;
                if (pickerBox) {
                    pickerBox.disabled = true;
                    pickerBox.checked = false;
                }
                status.textContent = source.label + ": invalid saved overlay.";
                continue;
            }
            legends.prepend(legend);
            let activation = 0;
            function update() {
                if (pickerBox) pickerBox.checked = box.checked;
                legend.hidden = !box.checked;
                status.textContent = "";
                if (box.checked) {
                    const layer = tileLayer(deck, source, ++activation, (err) => {
                        if (active.get(source.id) === layer && err?.name !== "AbortError") {
                            status.textContent = source.label + ": some tiles could not be loaded.";
                        }
                    });
                    active.set(source.id, layer);
                } else {
                    active.delete(source.id);
                }
                legends.hidden = !active.size;
            }
            update();
            function onChange(event) {
                box.checked = event.currentTarget.checked;
                update();
                redraw();
            }
            box.addEventListener("change", onChange);
            if (pickerBox) pickerBox.addEventListener("change", onChange);
        }
        controls.replaceChildren(group);
        return { layers: () => sources.map(source => active.get(source?.id)).filter(Boolean) };
    }

    global.ReferenceOverlays = { mount };
})(window);
