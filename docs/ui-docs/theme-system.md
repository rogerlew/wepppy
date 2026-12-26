# VS Code Theme Integration – System Documentation
> **Status:** ✅ Production · **Last Updated:** 2026-03-30  
> **Work Package:** [`docs/work-packages/20251027_vscode_theme_integration/`](/workdir/wepppy/docs/work-packages/20251027_vscode_theme_integration/)  
> **Audience:** UI contributors, operations engineers, stakeholders evaluating theme additions

## Overview
The weppcloud theme system reuses curated VS Code themes to populate CSS custom properties so the interface inherits a complete palette without any bespoke design work. Thirteen generated themes ship today (plus the default base palette), the catalog is capped to keep choices intentional, and the pipeline—from token mapping to runtime persistence—does not require template or Pure control changes unless you want to expose new themes in the UI.

### Production Snapshot
| Category | Detail |
|----------|--------|
| Catalog | 13 generated themes (Ayu x6, Cursor x4, OneDark, Dark Modern, Light High Contrast) + default base palette in `ui-foundation.css` |
| Exposure | Header switcher exposes 12 non-default themes; Theme Lab selector uses a curated list; metrics covers every bundled theme |
| Mapping | `wepppy/weppcloud/themes/theme-mapping.json` drives token → CSS variable conversion with per-theme overrides |
| Payload | `static/css/themes/all-themes.css` ≈15.9 KB raw (≈2.2 KB gzipped), delivered once and cached |
| Persistence | `wc-theme` stored in `localStorage`; `controllers_js/theme.js` toggles `data-theme` |
| Accessibility | Token-based WCAG checks emitted by the converter; latest report (2025-10-28) covers 11 themes, 5 passing |

### User Experience
- Theme picker lives in the header; selections apply instantly and persist via `localStorage`.
- Default palette is the no-attribute state in `ui-foundation.css`; themes override variables in `all-themes.css`.
- FOUC prevention is applied in `base_pure.htm` via an inline `wc-theme` bootstrap before CSS loads, so most theme-aware pages paint with the persisted theme.

### Transactional email

WEPPcloud account emails use the Default (Light) palette from `ui-foundation.css`.
The shared email layout uses a text WEPPcloud wordmark, a single message heading,
a white card and the default blue accent. The darker default blue keeps the
white action label readable. Primary actions retain descriptive labels and a
copyable fallback URL. The matching plain-text bodies remain available.

Keep the email colors in sync with the default tokens when they change. Email
clients receive inline styles and presentation tables because external CSS, web
fonts and browser preferences are unavailable in many inboxes. Keep account
security links, conditional actions and notification copy tied to their existing
flows.

## Architecture

### Mapping Workflow
- VS Code color tokens feed CSS variables through a declarative config (`theme-mapping.json`).
- Each variable lists tokens in priority order plus a fallback value.
- Per-theme overrides live under `themes.<slug>.overrides` (optional per-variable overrides are also supported).

```json
{
  "--wc-color-surface": {
    "description": "Primary panel/card background",
    "fallback": "#ffffff",
    "tokens": ["editor.background", "editorWidget.background"]
  }
}
```

Example override:
```json
"themes": {
  "onedark": {
    "overrides": {
      "--wc-color-border": "#181A1F",
      "--wc-color-border-strong": "#0F1115"
    }
  }
}
```

### Build Pipeline
```text
VS Code theme JSON
    ↓ parse + validate
convert_vscode_theme.py  (static-src/scripts/)
    ↓ applies theme-mapping.json + overrides
static/css/themes/<theme>.css
    ↓ concatenated
static/css/themes/all-themes.css  (≈2.2 KB gzipped)
```

Key tooling (`wepppy/weppcloud/static-src/scripts/convert_vscode_theme.py`):
- `--theme <slug>` converts only the specified theme(s) (repeatable).
- `--validate-only` confirms required tokens resolve before writing files.
- `--output-dir <path>` overrides the output directory (per-theme files + combined bundle).
- `--combined-file <name>` overrides the combined bundle filename.
- `--report` / `--md-report` generate JSON or Markdown contrast summaries for audits.
- `--reset-mapping` restores the default mapping when experimentation goes sideways.

### Runtime Behavior
- `controllers_js/theme.js` reads/writes `wc-theme`, applies `data-theme`, and dispatches `wc-theme:change`.
- The far-right half-filled circle opens the theme list. Each row previews its own `--wc-color-page` and `--wc-color-primary` tokens. Transparent primary colors are drawn over the corresponding page color. The header and Theme Lab share their native option source. On browsers with popover support, the header enhances those options with the two swatches and a selection checkmark.
- Themes are derived from `<select data-theme-select>` options; selects are kept in sync.
- Default theme removes `data-theme` and clears `localStorage`.
- `base_pure.htm` applies the stored theme before stylesheet evaluation for pages that inherit the base template.

```javascript
(function (global) {
  var STORAGE_KEY = "wc-theme";
  var SELECTOR = "[data-theme-select]";
  var root = global.document ? global.document.documentElement : null;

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

  function init() {
    if (!root || !global.document) {
      return;
    }
    var selects = global.document.querySelectorAll(SELECTOR);
    if (!selects.length) {
      return;
    }
    var stored = global.localStorage.getItem(STORAGE_KEY);
    var initial = stored || root.getAttribute("data-theme") || "default";
    applyTheme(initial);
    // sync selects + listen for change...
  }

  if (global.document && global.document.readyState === "loading") {
    global.document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
}(typeof globalThis !== "undefined" ? globalThis : window));
```

### File Layout
```text
wepppy/weppcloud/
├── themes/
│   ├── theme-mapping.json         # Token mapping + overrides (author-editable)
│   ├── theme-mapping.defaults.json # Defaults used by --reset-mapping
│   ├── themes-contrast.json/md    # Optional contrast reports
│   ├── OneDark.json               # Source VS Code themes (examples)
│   └── …                          # Additional source JSON
├── static/
│   └── css/
│       ├── ui-foundation.css      # Default palette + base variables
│       └── themes/
│           ├── *.css              # Generated per-theme outputs
│           └── all-themes.css     # Combined bundle loaded on every page
└── controllers_js/
    └── theme.js                   # Runtime manager (bundled automatically)
```

## Operations

### Quick Start: Add a VS Code Theme
1. **Acquire the theme JSON**
   ```bash
   find ~/.vscode/extensions -path "*/themes/*" -name "*<theme-name>*.json"
   cp ~/.vscode/extensions/publisher.theme-1.0.0/themes/Theme.json \
      /workdir/wepppy/wepppy/weppcloud/themes/
   ```
2. **Add a mapping entry**
   - Add a `themes.<slug>` entry in `theme-mapping.json` with `label`, `source`, `variant`, and any overrides.
3. **Validate and convert**
   ```bash
   cd /workdir/wepppy/wepppy/weppcloud/static-src/scripts
   python convert_vscode_theme.py --theme <slug> --validate-only
   python convert_vscode_theme.py --theme <slug>
   ```
4. **Adjust mapping if colors miss the mark**  
   Edit `theme-mapping.json` to add overrides, then rerun the converter.
5. **Register the theme in the UI**  
   Add its name and value to `wepppy/weppcloud/templates/header/_theme_options.htm` for both the header and Theme Lab.
6. **Refresh and smoke-test**  
   - CSS changes take effect on reload.  
   - Template changes may require a restart depending on environment caching.  
   Confirm the theme across maps, tables, and forms.
7. **Document and archive**  
   Update the catalog tracker under `docs/work-packages/20251027_vscode_theme_integration/notes/` with accessibility notes.

### Maintenance Checklist
- All catalog themes produce outputs via the converter (no hand-edited CSS).
- `themes-contrast.md` regenerated whenever a theme or mapping changes.
- The shared option list exposes the intended theme names and variants.
- Theme Lab exclusions list stays current when intentionally skipping themes.
- `all-themes.css` rebuilt by the converter after any addition or removal.
- If print fallback is required, add `@media print` overrides in `ui-foundation.css`.

## Accessibility & Quality
- The converter runs token-based WCAG AA checks; failures emit actionable warnings before CSS is written.
- Latest stored report (2025-10-28) covers 11 themes with 5 passing (goal ≥ 75%). Rerun after catalog changes.
- Guardrails to watch:
  - `--wc-color-text` vs. `--wc-color-surface`
  - `--wc-color-link` vs. `--wc-color-page`
  - Focus outlines inherit `--wc-color-accent` (or optional `--wc-color-focus`) and should hold ≥3:1 contrast.
- When overrides cannot rescue a palette, ship an “Accessible” variant rather than diluting the base catalog.

### Theme Lab & Metrics
- `/weppcloud/ui/components/#theme-lab` hosts the canonical specimens (buttons, helper text, radios, checkboxes, Leaflet zoom controls, and themed standalone surfaces such as the browse parquet preview banner, browse directory tree rows, and Parquet Data Filter builder) that the automation harness inspects. Keep this page in sync with macro and standalone-template updates so the rendered sample always matches production markup.
- Metrics discovers themes from both the Theme Lab selector and the canonical `all-themes.css` bundle, including hidden `cursor-light`. The user-facing selector remains curated.
- Disabled/read-only input metrics use `ui.text_field` inside `.pure-form`, including the combined Scale factor map state. All three input-state pairs must meet 4.5 contrast in every bundled theme.
- Run the contrast suite locally with `npm run smoke:theme-metrics` from `wepppy/weppcloud/static-src/` or through the CLI via `wctl2 run-playwright --suite theme-metrics --env local`. The harness simply hits the Theme Lab and does **not** require run provisioning, but the backend must be running so the page renders.
- Results are written to `wepppy/weppcloud/static-src/test-results/theme-metrics/theme-contrast.{json,md}`. Attach the Markdown table to PRs when tweaking `theme-mapping.json` to prove contrast moved in the right direction.
- The [More menu check](theme-metrics.spec.md#more-menu-readiness) compares the ready disclosure with the disabled loading button in every bundled theme. Review both states in the Theme Lab at `/ui/components/#theme-lab`. See the [Chromium comparison](../work-packages/20261223_more_menu_readiness/artifacts/more-by-theme.png).
- Implementation details and expansion plan live in `docs/ui-docs/theme-metrics.spec.md`.

### Catalog Health
| Metric | Target | Current | Notes |
|--------|--------|---------|-------|
| Catalog size | 6 – 12 themes | 13 generated plus default (12 non-default in header; all 14 measured) | Above target; avoid decision fatigue |
| Guaranteed coverage | ≥1 light, ≥1 dark AA-compliant | ✅ (2025-10-28 report) | Cursor Light + Ayu dark variants |
| Accessibility pass rate | ≥75% AA compliant | 5/11 (45%) in latest converter report | Prioritize Ayu Light + Cursor variants |
| Bundle size | ≤15 KB gzipped | ≈2.2 KB gzipped (15.9 KB raw) | Plenty of headroom |

## Troubleshooting
- **Theme renders incorrectly:** Re-run the converter with `--validate-only` to confirm tokens; add per-theme overrides for missing or unsuitable values.
- **Theme missing from dropdown:** Ensure `header/_theme_options.htm` includes the key, then rebuild `all-themes.css`.
- **Contrast warnings:** Check `themes-contrast.md` (converter) and `static-src/test-results/theme-metrics/` (Playwright); patch `theme-mapping.json` overrides and regenerate the CSS.
- **FOUC on first load:** `base_pure.htm` now applies persisted theme before paint. If you add a template that does not inherit `base_pure.htm`, add an equivalent inline boot script in its `<head>` and register any new themed color surface in Theme Lab before relying on theme metrics coverage.
- **Print outputs unreadable:** No print-specific overrides exist today; add `@media print` rules in `ui-foundation.css` if needed.

## Zero-Aesthetic Alignment
| Principle | Result | Notes |
|-----------|--------|-------|
| No bespoke palettes | ✅ Themes imported from community JSON | Development workflow stays “copy → fill → ship”. |
| Minimal maintenance | ✅ Declarative mapping + converter CLI | Stakeholders tweak JSON; `--reset-mapping` provides escape hatch. |
| Pattern-first UI | ✅ Pure controls untouched | Only CSS variables change; layout and markup remain stable. |
| User choice, developer neutrality | ✅ Theme picker is user-facing | Default theme remains grayscale to honor original aesthetic. |

## Roadmap
- Optional per-user theme sync via profile settings (falls back to device-local storage).
- Respect `prefers-color-scheme` for first-run defaults.
- Ship accessible variants for popular dark themes (OneDark, Ayu Mirage).
- Add guided preview tooling (e.g., `/themes/preview/<id>`) for catalog reviews.
- Evaluate controlled custom uploads for power users with explicit support boundaries.

## References
- VS Code theme color reference: https://code.visualstudio.com/api/references/theme-color
- WCAG 2.1 contrast guidance: https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum
- UI foundation stylesheet: `wepppy/weppcloud/static/css/ui-foundation.css`
- Theme converter: `wepppy/weppcloud/static-src/scripts/convert_vscode_theme.py`
- Catalog tracker: `docs/work-packages/20251027_vscode_theme_integration/notes/themes_inventory.md`

---

**Document owner:** GitHub Copilot (AI Agent)  
**System status:** Production, monitored  
**Next review:** Align with next theme catalog update or accessibility audit

## Roads parameterization table headers

The Roads Parameterization tables use the shared `wc-table` presentation so
header backgrounds and text follow the selected theme, including dark themes.
Pure CSS's `pure-table` class alone supplies fixed light header colors.

This is a conformance repair under the controller contract's **Established
presentation conventions**; parameterization behavior is unchanged. Verify
computed header background and text against `--wc-color-surface-alt` and
`--wc-color-text` in the default palette and every bundled theme. The same
markup covers unavailable, populated, and editing states for all three roles.

Validation (2026-11-05): Chromium computed header colors matched both tokens
across all 15 stylesheet palettes (including default); frontend lint and all
124 Jest suites (1,067 tests) passed. Independent correctness review found no
issues. Verification used the actual table classes and shipped stylesheets in
an isolated browser document; a live run page was not exercised.
