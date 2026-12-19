# Climate spatial mode hint

At `f31377141cb330dd5ed43ce985381644b3947f46`, disabled climate spatial
choices have no explanation. The operator requested a hint below the radios
whenever one or more are disabled, on the outlet branch without a PR or merge.
This is an intended presentation change to [Project-config run authority and
refresh](../../../ui-docs/controller-contract.md#project-config-run-authority-and-refresh).

Reuse the Pure radio group and field help. On initial display and dataset
switches, identify only the rendered modes unavailable with the current dataset
in this project. Use the displayed labels, including PRISM's nearest-cell label.
Ordinary Multiple climates remains available with Vanilla CLIGEN in the
reported case. A fixed list would misdescribe that choice. Keep the selected
mode explanation and the section's existing visibility rules.

The existing authority contract already requires disabled saved values to
stay disabled. Honor the server's compatibility flags when updating the radios,
including an unsupported checked value on reload. Preserve existing fallback
on switching away. Exclude controls disabled solely by read-only state.
No changes to transport, server authorization, catalog, defaults or storage.
No new HTML input or trust boundary. Insert text safely and tolerate missing
hint markup or dataset labels. Test the real template, one and multiple
unavailable modes, all enabled, compatibility state, dataset switching and
narrow screens. Review screenshots before local acceptance.

## Independent reviews on 2026-12-19 UTC

- 16:03:10 — pin_review approved correctness and UX. Preserve the saved
  disabled value at startup and separate availability from read-only state.
- 16:03:19 — pin_scope approved scope and security. Accepted the request to
  cite the unchanged [PRISM naming](../../../schemas/prism-historic-climate-contract.md)
  and [project authority](../../../schemas/project-owned-config-contract.md)
  contracts. No blocking findings remain.
