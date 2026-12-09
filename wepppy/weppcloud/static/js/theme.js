/* ----------------------------------------------------------------------------
 * Theme Switcher standalone bundle
 * NOTE: Generated via build_controllers_js.py from
 *       wepppy/weppcloud/controllers_js/theme.js
 * ----------------------------------------------------------------------------
 */
/* ----------------------------------------------------------------------------
 * Theme Switcher
 * ----------------------------------------------------------------------------
 */
(function (global) {
    "use strict";

    if (global.__wcThemeSwitcherBound) {
        return;
    }
    global.__wcThemeSwitcherBound = true;

    var STORAGE_KEY = "wc-theme";
    var SELECTOR = "[data-theme-select]";
    var root = global.document ? global.document.documentElement : null;

    function emitThemeChange(theme) {
        if (!global.document) {
            return;
        }
        var detail = { theme: theme && theme !== "" ? theme : "default" };
        global.document.dispatchEvent(new CustomEvent("wc-theme:change", { detail: detail }));
    }

    function getStoredTheme() {
        try {
            return global.localStorage.getItem(STORAGE_KEY);
        } catch (err) {
            return null;
        }
    }

    function storeTheme(theme) {
        try {
            if (!theme || theme === "default") {
                global.localStorage.removeItem(STORAGE_KEY);
            } else {
                global.localStorage.setItem(STORAGE_KEY, theme);
            }
        } catch (err) {
            // ignore storage errors (private mode, etc.)
        }
    }

    function applyTheme(theme) {
        if (!root) {
            return;
        }
        if (!theme || theme === "default") {
            root.removeAttribute("data-theme");
        } else {
            root.setAttribute("data-theme", theme);
        }
    }

    function syncSelects(theme) {
        var value = theme && theme !== "" ? theme : "default";
        var selects = global.document.querySelectorAll(SELECTOR);
        selects.forEach(function (select) {
            if (select.value !== value) {
                select.value = value;
            }
        });
    }

    function listAvailableThemes(selects) {
        var values = ["default"];
        if (!selects || !selects.length) {
            return values;
        }
        selects.forEach(function (select) {
            var options = select && select.options ? select.options : [];
            for (var i = 0; i < options.length; i += 1) {
                var value = options[i].value || "default";
                if (values.indexOf(value) === -1) {
                    values.push(value);
                }
            }
        });
        return values;
    }

    function handleChange(event) {
        var select = event.target;
        if (!select || select.matches(SELECTOR) === false) {
            return;
        }
        var theme = select.value;
        applyTheme(theme);
        storeTheme(theme);
        syncSelects(theme);
        emitThemeChange(theme);
    }

    function bindPalettePicker(select) {
        var picker = select.closest(".wc-theme-picker");
        if (!picker) {
            return; // The Theme Lab uses a regular select.
        }
        var menu = picker.querySelector("[popover]");
        if (!menu || typeof menu.showPopover !== "function") {
            return; // Keep the native select usable on browsers without popovers.
        }
        var trigger = picker.querySelector("[popovertarget]");
        var template = picker.querySelector("template");
        var rows = Array.from(select.options, function (option) {
            var row = template.content.firstElementChild.cloneNode(true);
            row.value = option.value;
            row.querySelector("[data-theme-preview]").dataset.themePreview = option.value;
            row.querySelector("[data-theme-name]").textContent = option.text;
            menu.appendChild(row);
            return row;
        });

        function markSelection() {
            var selected = select.selectedOptions[0];
            if (selected) {
                trigger.setAttribute("aria-description", selected.text);
            }
            rows.forEach(function (row) {
                row.setAttribute("aria-selected", String(row.value === select.value));
            });
        }

        function positionMenu(event) {
            if (event && event.target === menu) {
                return;
            }
            var anchor = trigger.getBoundingClientRect();
            var height = root.clientHeight;
            var gutter = 6;
            var below = height - anchor.bottom - 2 * gutter;
            var above = anchor.top - 2 * gutter;
            if (anchor.bottom <= 0 || anchor.top >= height) {
                menu.hidePopover();
                return;
            }
            var openUp = below < Math.min(menu.scrollHeight, above);
            menu.style.top = openUp ? "auto" : (anchor.bottom + gutter) + "px";
            menu.style.bottom = openUp ? (height - anchor.top + gutter) + "px" : "auto";
            menu.style.maxHeight = Math.max(0, openUp ? above : below) + "px";
            menu.style.right = Math.max(gutter, Math.min(root.clientWidth - anchor.right,
                root.clientWidth - menu.offsetWidth - gutter)) + "px";
        }

        var tabbingOut = false;
        var search = "";
        var lastKeyTime = 0;
        menu.addEventListener("toggle", function () {
            if (menu.matches(":popover-open")) {
                tabbingOut = false;
                search = "";
                positionMenu();
                rows[select.selectedIndex].focus();
                global.addEventListener("resize", positionMenu);
                global.addEventListener("scroll", positionMenu, true);
            } else {
                global.removeEventListener("resize", positionMenu);
                global.removeEventListener("scroll", positionMenu, true);
            }
        });
        trigger.addEventListener("keydown", function (event) {
            if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                event.preventDefault();
                menu.showPopover();
            }
        });
        menu.addEventListener("click", function (event) {
            var row = event.target.closest("[role=option]");
            if (!row) {
                return;
            }
            if (row.value !== select.value) {
                select.value = row.value;
                select.dispatchEvent(new Event("change", { bubbles: true }));
            }
            menu.hidePopover();
            trigger.focus({ preventScroll: true });
        });
        menu.addEventListener("focusout", function (event) {
            // The invoker handles its own pointer toggle. Tab can also leave the document.
            if (tabbingOut || (event.relatedTarget && event.relatedTarget !== trigger && !menu.contains(event.relatedTarget))) {
                menu.hidePopover();
            }
        });

        menu.addEventListener("keydown", function (event) {
            var index = rows.indexOf(event.target);
            var next;
            var continuing = search.length > 0 && event.timeStamp - lastKeyTime < 650;
            switch (event.key) {
            case "ArrowDown": next = (index + 1) % rows.length; break;
            case "ArrowUp": next = (index + rows.length - 1) % rows.length; break;
            case "Home": next = 0; break;
            case "End": next = rows.length - 1; break;
            case "Tab":
                tabbingOut = true;
                return;
            case "Escape":
                event.preventDefault();
                menu.hidePopover();
                trigger.focus({ preventScroll: true });
                return;
            default:
                if (event.key.length !== 1 || (event.key === " " && !continuing) || event.ctrlKey || event.metaKey || event.altKey) {
                    return;
                }
                var key = event.key.toLowerCase();
                var extend = continuing && search !== key;
                search = extend ? search + key : key;
                lastKeyTime = event.timeStamp;
                var first = extend ? 0 : 1;
                for (var step = first; step < first + rows.length; step += 1) {
                    var candidate = (index + step) % rows.length;
                    if (select.options[candidate].text.toLowerCase().startsWith(search)) {
                        next = candidate;
                        break;
                    }
                }
            }
            if (event.key.length > 1) {
                search = "";
            }
            event.preventDefault();
            if (next !== undefined) {
                rows[next].focus();
            }
        });
        global.document.addEventListener("wc-theme:change", markSelection);
        markSelection();
        select.hidden = true;
        trigger.hidden = false;
    }

    function init() {
        if (!root || !global.document) {
            return;
        }
        var selects = global.document.querySelectorAll(SELECTOR);
        if (!selects.length) {
            return;
        }

        var availableThemes = listAvailableThemes(selects);
        var stored = getStoredTheme();
        var initial = stored || root.getAttribute("data-theme") || "default";
        if (availableThemes.indexOf(initial) === -1) {
            initial = "default";
            storeTheme(initial);
        }
        applyTheme(initial);
        syncSelects(initial);
        selects.forEach(bindPalettePicker);
        emitThemeChange(initial);

        global.document.addEventListener("change", handleChange, { passive: true });
    }

    if (typeof global.document !== "undefined") {
        if (global.document.readyState === "loading") {
            global.document.addEventListener("DOMContentLoaded", init, { once: true });
        } else {
            init();
        }
    }
}(typeof globalThis !== "undefined" ? globalThis : window));
