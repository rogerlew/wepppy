# More menu correctness and user experience

2026-12-23 21:40 UTC. Independent reviewer more_contract approved the diff against checkpoint `65c342991` on `fix/more-menu-readiness`. No blocking or medium findings. [Decision and scope](20261223_contract_decision.md) · [More menu readiness](../../../ui-docs/controller-contract.md#more-menu-readiness)

2026-12-23 22:01 UTC. The same independent reviewer approved the shared header macros, scoped styles, rendered image and Theme Lab results at `4d1626239`. A low finding identified that an absent SVG stroke could pass using inherited text color. The test now samples the visible path and rejects missing or transparent strokes. Chromium negative controls failed as expected for both missing and transparent paint.

## User outcome and failure class

A native disclosure could open while deferred JavaScript was downloading. Two trusted unchecks in Chromium at 6 Mbps and 100 ms latency on Forest sent no request. The disabled button now occupies the disclosure’s place until the shared Project initialization completes. Only one More control is visible. No focus transfer or stored click occurs.

## Theme review

![Ready More with an arrow and disabled More with an hourglass, Loading and a dashed outline in 14 themes](more-by-theme.png)

Chromium rendered both states from the run header at native size on each theme's header surface. The two columns are a comparison. Users see only one state at a time. The controls occupied identical space in each theme. The updated image has SHA-256 `9faf99fa5bbbacc644ed62c57b8e39d43ef8fdaa8d28e9b6238e1fd454fed01a`.

Two independent usability agents, theme_visual_a and theme_visual_b, reviewed every pair. Both found the hourglass, loading message, dashed outline and missing arrow clear without color. Both flagged the light Ayu variants at 4.23:1. Using the theme text token for this button brought both to 5.681:1. Both agents accepted the corrected image and independently checked the rendered colors. No clipping or remaining visual findings.

### Measured contrast

The isolated candidate gallery used the Flask view context, Jinja templates, rebuilt assets and Chromium. The [Theme Lab test](../../../ui-docs/theme-metrics.spec.md#more-menu-readiness) passed 70 More checks in 14 themes. Ratios below are relative to the corresponding button fill. The three text columns require 4.5:1 and the last two require 3:1.

| Theme | Enabled | Disabled | Loading | Hourglass | Border |
| --- | ---: | ---: | ---: | ---: | ---: |
| default | 15.798 | 13.935 | 13.935 | 13.935 | 13.935 |
| light-high-contrast | 18.226 | 15.482 | 15.482 | 15.482 | 15.482 |
| onedark | 6.568 | 7.222 | 7.222 | 7.222 | 7.222 |
| dark-modern | 10.264 | 11.057 | 11.057 | 11.057 | 11.057 |
| ayu-dark | 10.274 | 9.899 | 9.899 | 9.899 | 9.899 |
| ayu-mirage | 9.454 | 9.828 | 9.828 | 9.828 | 9.828 |
| ayu-light | 5.935 | 5.681 | 5.681 | 5.681 | 5.681 |
| ayu-dark-bordered | 10.121 | 9.899 | 9.899 | 9.899 | 9.899 |
| ayu-mirage-bordered | 8.852 | 9.828 | 9.828 | 9.828 | 9.828 |
| ayu-light-bordered | 6.098 | 5.681 | 5.681 | 5.681 | 5.681 |
| cursor-dark-anysphere | 12.883 | 13.637 | 13.637 | 13.637 | 13.637 |
| cursor-dark-midnight | 4.515 | 4.777 | 4.777 | 4.777 | 4.777 |
| cursor-dark-high-contrast | 14.655 | 14.655 | 14.655 | 14.655 | 14.655 |
| cursor-light | 14.359 | 13.410 | 13.410 | 13.410 | 13.410 |

The full report contained 1,638 measurements. All enforced checks passed. It recorded 61 informational misses outside More. An exploratory application of alpha compositing to unrelated targets exposed 11 additional failures in enforced themes. Five help, hint and muted text pairs in each Ayu Mirage variant and the Cursor Dark Midnight CAP checkbox border need separate review. This change opts More into compositing over its opaque fill and preserves other targets' calculations. The picker reset hidden Cursor Light to Default before sampling. The harness now reapplies the requested theme and checks its identity.

## State and interaction coverage

- Both header templates and the legacy report container rendered for signed-in and anonymous viewers. The Pure report already renders Readonly and Public to anonymous viewers. That difference from the run header remains, with mutation authorization enforced by the server. The TTL control stays limited to authenticated viewers.
- Chromium used the actual rendered Pure and legacy report shells and rebuilt bundle with delayed delivery. Both viewer types retained focus, then opened More with Enter, Space and pointer. Escape and outside clicks dismissed it. A failed bundle download left More disabled with unrelated navigation still available.
- Existing Project tests exercise absent headers, optional and malformed TTL data, and disabled actions. The new test failed before release logic existed. Repeated singleton access leaves an open menu open. No optional setting, map, worker, or other controller is required for release.
- Before visual refinement on Forest, the test browser alone received the candidate Jinja-rendered More markup and controller bundle. During delayed load the button was disabled, the disclosure was hidden and early interaction sent nothing. After release, one check and one uncheck submitted one POST each. Jobs `ef894a82-a950-4e8a-9886-124094babcf5` and `315565d2-694a-491d-bc30-3b5c57b21fec` finished. READONLY and manifest.db appeared together and then disappeared. Reload matched both states. Cleanup job `62f519ae-51dc-4fdf-910e-579d781c6bb3` finished.

## Limits

This is browser and implementation evidence. No production access, deployment, or manual screen reader pass. Publish the templates, foundation CSS and rebuilt controller assets together. A missing controller leaves More disabled. Existing browser diagnostics and unrelated page content remain available.
