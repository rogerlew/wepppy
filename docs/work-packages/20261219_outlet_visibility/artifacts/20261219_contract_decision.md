# Saved outlet pin visibility

The operator requested “let's make it hot pink and add minsize” after seeing
the 32 px replay. This is an intended presentation change from
`ce8d3cc3d80f6d75fcb1b9a5c68ef2ad34ece978`. The existing blue pin blended
into channels at zoom 11. A different color alone leaves it tiny at wider extents.

The sole affected contract is [Report pages and optional Outlet controls](../../../ui-docs/controller-contract.md#report-pages-and-optional-outlet-controls).
Keep the existing Deck.gl IconLayer, local atlas, bottom anchor, and 360 m
size above a 32 CSS pixel minimum. Tint the saved marker hot pink (#FF69B4).
The shared marker image, temporary selection, viewport, coordinates, and
other layers stay unchanged. No controls, dependencies, inputs, permissions
or security boundaries change.

Check the masked icon color and minimum in Jest, rebuild the controller bundle
and compare the same coordinates before and after delineation in Chromium.
Existing and new saved outlets share the renderer. Missing, empty and invalid
outlet responses retain their existing handling and cannot supply styling.

## Independent reviews on 2026-12-19 UTC

- 15:54:06 — pin_review approved correctness and regression coverage.
- 15:54:17 — pin_scope approved scope, security and compatibility.

Both reviews were read-only. Neither raised findings. Accepted as reviewed.
