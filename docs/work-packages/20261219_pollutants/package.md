# Hillslope pollutants in WEPPcloud

**Validated locally and on Forest · 19 December 2026 UTC**
[Tracker](tracker.md) · [Execution plan](prompts/completed/implementation.md) · [Approved behavior and checks](artifacts/20261219_contract_decision.md) · [Rendered control](artifacts/advanced-options.png) · [Report](artifacts/outlet-report.png) · [Offline exercise](artifacts/control.html) · [Light](artifacts/control.png) · [Dark](artifacts/control-dark.png) · [Mobile](artifacts/control-mobile.png)

[Planning review and decisions](artifacts/20261219_review.md) · [Security review](artifacts/20261219_security_review.md)

[Acceptance evidence](artifacts/20261219_validation.md) · [Correctness](artifacts/20261219_correctness_review.md) · [Browser QA](artifacts/20261219_qa_review.md) · [User guide](../../../wepppy/weppcloud/routes/usersum/weppcloud/wepp-pollutants.md)

The [Forest development run](artifacts/20261219_forest.md) verified the 19 example tracers on a 100-year watershed. Remote integration and production deployment remain separate.

## User outcome

**Pollutants is a reduced-order tracer model.** Each constituent travels independently with water or sediment according to the concentrations supplied for that hillslope. The model does not simulate biogeochemical reactions or enforce a shared nutrient budget.

A modeler can estimate how much of a constituent exported from hillslopes reaches the watershed outlet, see which hills supplied it and locate reaches storing hillslope sediment. A field team can substitute measured concentrations for individual hills. Existing projects open and run with pollutants off.

The [released solver specification](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e4f806c7d790bd99fc71e43e85ade665824242ae/docs/requirements/pollutants.md) defines the science and file formats. WEPPpy owns configuration, preparation, run validation and presentation. The offline control preserves the design exercise. The live control uses the existing Advanced Options template and the verified release declarations.

## Using the feature

1. Use the existing WEPP Exec and WEPP UI controls unchanged. Advanced Options shows **Pollutants** for v1 and **Phosphorus** for a legacy executable with that feature. Keep WEPP-WQ independent.
2. Use **Add constituent**, choose an example or Custom, edit the four concentrations and remove unwanted rows as in Omni. An accepted full Run or Prep saves the list, including unfinished entries when **Run pollutants** is off. Enable it for a continuous hourly watershed run.
3. Open **WEPP Run Reports → Pollutant Report**. Select a constituent and switch between daily delivery and concentration. Drag the overview handles to inspect a storm, then read the [full-period delivery table](artifacts/evidence.md#example-table-for-the-proposed-report).
4. In **deck.gl → Pollutants**, map annual hillslope export, channel export and hillslope sediment retained in channel beds. Use Bootstrap for spatially varying concentrations. Run the committed inputs without prep. Replacing spatial edits during normal preparation requires confirmation.
5. Use the same [project-wide configuration for Omni scenarios and contrasts](artifacts/20261219_contract_decision.md#omni-scenarios-and-contrasts). Each scenario or contrast shows its own results.
6. Finish the Usersum guide against the working screens and actual generated outputs. Include a two-hill example, an explanation of units, limits on interpretation, troubleshooting and reproducible rerun steps.

## Starting values

Offer [19 editable examples and Custom](artifacts/constituents.md). Start with no selection. Two examples reproduce the solver reference. Eight use paired surface runoff and drainage observations. Nine use burned soil as a proxy for sediment. The guide and report must explain the proxy, excluded pathways and need for site calibration. Keep the exact values and provenance with the run.

## Choosing between Pollutants and WEPP-WQ

Use **Pollutants** to estimate hillslope-derived delivery under assumed concentrations. For example, 100 m³ of surface runoff at 0.5 mg/L nitrate as N exports 0.05 kg N. Doubling the concentration doubles that contribution for the same water volume. The [solver](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e4f806c7d790bd99fc71e43e85ade665824242ae/docs/requirements/pollutants.md#calculation-and-conservation) applies separate concentrations to runoff, lateral flow including tile, baseflow and exported dry sediment. Routing can delay delivery and remobilize hillslope sediment. The coefficients have no feedback on plant growth or soil nutrients. Channel erosion introduces no new pollutant mass.

Use **WEPP-WQ** to investigate how management, soil pools and plant uptake affect nitrogen and phosphorus losses. [Daily hillslope chemistry](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e4f806c7d790bd99fc71e43e85ade665824242ae/docs/run-files/v1/water-quality.md) can represent nitrification, denitrification and exchange between labile and sorbed P. Read nutrient losses in kg N/ha or kg P/ha at a single level in `H.wq.daily.parquet`. Optional OFE and soil-layer rows describe detail already represented in hillslope summaries.

The two models answer different questions. A Pollutants row named TP or NO3_N uses the concentrations entered by the user. It does not read WEPP-WQ losses. Never add overlapping estimates together. To compare the two, first align the hillslope boundary, period, mass basis, area and flow paths. The daily outlet includes routing effects.

## Completion criteria

A prepared two-hill run must support one Bootstrap coefficient edit, retain protected controls and produce matching maps, outlet totals and three solver tables. Turning pollutants off must reproduce the unconfigured references and leave no current pollutant links. Demonstrate a legacy round trip, a WQ run, an unavailable pair, no-prep and watershed-only requests, stale results and a failed publication. Compare a mixed-source Omni contrast with a fresh run of the selected hills. Verify scenario and contrast reports, maps and stale-source rejection. Final acceptance requires browser, worker and generated-output evidence. Native reader support alone does not establish application support.

## Review scope

The [four operator decisions](artifacts/20261219_review.md#operator-decisions) cover project scope, preserving spatial edits, overlapping phosphorus examples and when drafts persist. The offline prototype has no runtime impact. Production security impact is **high** because public handlers, Git files, worker inputs and query access are in scope. Keep the security review, independent correctness review and QA evidence separate. [ADR-0184](../../adrs/ADR-0184-pollutant-examples.md) covers the 19 editable examples.

## Boundaries

The model uses fixed concentrations on water and exported sediment. It has no chemical reaction, sorption equilibrium, depletion or new channel pollutant source. No legacy file conversion, daily hill or channel product, separate channel concentration editor, or new Omni pollutant objective is planned. Omni uses the parent pollutant configuration and existing contrast selection rules. Existing unrelated workflows retain their current behavior.
