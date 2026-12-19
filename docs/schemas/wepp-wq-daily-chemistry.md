# Daily hillslope chemistry

**Conformance pending.** The [Forest native contract](forest-native-contract.md#reporting) takes precedence for its scope. Apply the native schema, generation and coverage rules to Rust. Historical layouts remain specific to their original producers.


The beta 4 continuous writer prints one row per physical date, OFE and active soil layer. Parent and Agriculture child directories each own their query catalog entry `wepp/output/interchange/H.wq.daily.parquet`. The key consists of integer `wepp_id`, Arrow date32 `date`, integer `ofe_id` and integer `soil_layer`. Other scalar fields use the native header in lowercase with underscores. Each pesticide field has a one-based native slot suffix. The writer repeats anonymous labels, so slot numbers alone cannot identify compounds across runs.

Float64 values preserve each printed decimal to the nearest binary64 value. No unit conversion is applied. The native units line supplies Arrow field metadata (`units`). Length and width are meters, depth and flow are millimeters, bulk density and sediment concentration are kg/m³, sediment yield is kg per OFE, temperature is °C, carbon is percent, porosity and stresses are fractions, and nutrient, pesticide and residue masses are kg/ha. Multiply a surface flux by its OFE area in hectares to obtain kg. Count a surface flux once per OFE and date. Enrichment ratio is dimensionless.

Forest's patched writeChemicalOutput formats 3000/3001 print every surface field. Formats 4000/4001 omit surface residue, stresses, weather, surface and tile fluxes, whole-plant and deposition fields. For each deep pesticide slot only SOC, vertical and lateral values are printed. Blank positions and absent slots are null. A printed zero, including the writer's default pesticide slot, is numeric zero. Most fields have three decimal places (native rounding up to 0.0005 in field units). Large sediment loads may use scientific notation with seven significant digits.

## Compatibility and regression plan

Use the materialized `p<ID>.wq` controls for shape and the IDs selected for native execution. Retained runs predating the selection receipt use their materialized controls. Validate all dates against the continuous run deck and climate, and each day's OFEs and layers against the controls. Accept the beta 4 fixed-width header and units signature. Other writer versions with that exact layout can be decoded, but only beta 4 is qualified here. Keep native files, the empty legacy chemistry graph, and optional model budget ledger distinct. Publish by atomic replacement after complete validation, withdraw obsolete output and refresh the run catalog on failure or an empty selection. Existing hydrologic datasets retain their contracts.

Validate the qualified mixed parent and all eight Agriculture children, leap dates, native values, matched fertilizer treatments, missing/truncated files, unequal OFE layers and repeated pesticide slots.

## Comparing two fertilizer treatments

From the parent run directory, query the 100 mm surface layer of the same hillslope in the reduced (221) and reference (222) wheat–lentil scenarios. A positive difference means more modeled surface nitrate in the reference treatment on that physical date.

```sql
SELECT date, lo.nitrate_n AS reduced_kg_ha, hi.nitrate_n AS reference_kg_ha,
       hi.nitrate_n - lo.nitrate_n AS difference_kg_ha
FROM read_parquet('_pups/omni/scenarios/agriculture_221/wepp/output/interchange/H.wq.daily.parquet') lo
JOIN read_parquet('_pups/omni/scenarios/agriculture_222/wepp/output/interchange/H.wq.daily.parquet') hi
USING (wepp_id, date, ofe_id, soil_layer)
WHERE wepp_id = 1 AND ofe_id = 1 AND soil_layer = 1
  AND date BETWEEN DATE '2008-10-13' AND DATE '2008-10-15'
ORDER BY date;
```

On a managed or manual rerun, `wepp/runs/wq-selected-hillslopes.txt` reads `pending` during native execution. After success it contains one selected WEPP ID per line. An empty file represents an all-disabled run. Legacy discovery uses locally materialized controls and ignores inherited scenario links. The interchange version and native units travel with the Parquet schema. A failed selected conversion withdraws the chemistry dataset, requests a catalog refresh and reports the input path and physical record number.
