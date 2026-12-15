# Armored Bare visibility

Completed 2026-12-15 19:34 UTC. The operator requested that configs supply a Disturbed property controlling the Soils advanced checkbox. See [Configured visibility](../../ui-docs/contracts/armored-bare.md#configured-visibility) and the [default matrix](../../ui-docs/contracts/armored-bare.md#default-saved-preference-and-effective-state). These amend the earlier locale-only visibility proposal.

The proposed read-only property is Disturbed.show_armored_bare. Default visibility is false. Keep the Continental United States and Disturbed scope. A preset author can present an unchecked option or preselect it. Treating visibility separately preserves the requested build behavior when a control is hidden. A saved or preset true preference can therefore still apply on an eligible run.

This is a documentation-only decision for preset authors and UI developers. Security impact is none. No dedicated security review is required. The complexity budget is an amendment and local checks with existing tools. No production files or model parameters changed.

The [tracker](tracker.md) records checks of the INI example, truth table and documentation. Runtime acceptance remains in the proposed contract. The current NoDb config_get_bool accepts strings beginning with true, so the future validation cases should include malformed values such as trueish.
