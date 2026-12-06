# ADR-0171 — Palouse cropping defaults by fallow frequency

## Decision and provenance

On December 5, 2026 (Pacific time), the interface owner prioritized fallow occurrence and paired Reference N and Reduced N treatments over reconstructing exact historical crops. For newly created Palouse projects, classify the delineated watershed at Build Landuse using native CAF centers on generic cultivated cropland. Assign only original code 82 hillslopes. Persist the counts, reason, LFS source digest and default treatment beside the original landcover classes in the same Landuse write. PalouseAg owns the calculation; keeping both records under the Landuse lock prevents a second controller write from publishing a conflicting assignment.

| Fallow harvests in 10 | Representative physical management | Reference / reduced key |
|---|---|---|
| 0 | Existing spring lentil / winter wheat cycle | 222 / 221 |
| 2 | Two repeats of winter wheat, three spring barley harvests, fallow | 231 / 232 |
| 3 | Wheat, barley, fallow; wheat, barley, fallow; wheat, barley, barley, fallow | 233 / 234 |
| 5 | Winter wheat alternating with fallow | 235 / 236 |

Wheat in the cereal/fallow calendars is winter wheat. All fallow years lead into autumn planting for the next wheat harvest. Additional spring barley years keep a spring planting window and use the existing no-till management. These are beta scenarios: barley recropping uses the existing reference budget as a simplifying assumption and can change yield and N response.

The transition class starts with three fallows as a representative choice. Two remains available through treatment selection. Annual cropping is the default for tied or empty eligible votes. The CAF source cannot determine an individual field's crop order. The Wilke histories remain supporting scientific evidence. [Field-year review](../work-packages/20261205_palouse_rotation_redesign/artifacts/field-year-sequences.md)

For the cereal/fallow families, reference doses are 65 lb N/ac on winter wheat and 60 on spring barley. Reduced uses 32.5 and 30, respectively. Both use the same urea, date and placement, with no fertilizer assigned to a fallow harvest. Autumn N belongs to the following wheat harvest. Annual cropping retains its experimental 90/45 lb N/ac wheat treatments and no routine N on lentil. These model inputs come from the operating beta. [Cereal treatment basis](ADR-0161-palouse-class-82-rotation.md) · [Annual treatment basis](ADR-0162-palouse-wheat-lentil-calendar.md)

## Acceptance and rollback

Inspect native harvest years, identical physical inputs within each pair, dated fertilizer delivery at both decade boundaries and completed chemistry outputs. Preserve explicit treatments and noncrop hillslopes on a classified project. Earlier project snapshots keep their configured modules. Removing the new preset module restores the legacy code-82 behavior for newly created projects.
