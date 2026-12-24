# How far does the platform claim hold?

**WEPPcloud is a credible contender among sophisticated platforms for post-fire watershed experimentation.** The combination worth testing is a path from a mapped burn through process-based erosion and routing to a reproducible challenge to the underlying model. A world ranking would require a common task, comparably skilled operators and independent results. This review of documented capabilities establishes a reason to run that comparison.

## A decision that exercises the whole stack

A utility wants to know whether a proposed treatment changes the sediment delivered to its intake after fire. A reviewer wants to know whether changing storm timing could reverse the decision. The engineer needs to distinguish a real response from a routing defect.

| Test | Evidence in this ecosystem | What remains unproved |
| --- | --- | --- |
| Reconstruct terrain, soils, cover and forcing | [Automated preprocessing and delineation](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/readme.md#L10-L36), [bounded immutable elevation build](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/docs/work-packages/20261110_declarative_dem_vertical_slice/artifacts/receiving_acceptance.md#L1-L44) | Reproducing the entire chain from a single declaration |
| Change management while retaining a comparison | [Ash, roads, treatment and scenario capabilities](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/wepppy/weppcloud/routes/usersum/weppcloud/mods-overview.md#L16-L83), [Topanga changes across 1,368 histories](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/docs/work-packages/20261220_topanga_mutations/package.md#L1-L12) | Reliable treatment rankings in a new burned basin |
| Follow sediment between storms and identify its origin | [Released bed exchange and optional tracing](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/46a71e61447d2da7e3290ef2eb051d0a99aeaf71/README.md#L3-L25) | That stored material can be assigned an exact deposition date or that changing channel geometry is reproduced |
| Challenge a result with different evidence | [Storm-seed study](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/docs/investigations/2026-10-06-topanga-cligen-seed-recurrence/README.md#L1-L21), [field comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/46a71e61447d2da7e3290ef2eb051d0a99aeaf71/docs/work-packages/20261215_blackwood_calibration/package.md#L1-L17), [independent routing arithmetic](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/46a71e61447d2da7e3290ef2eb051d0a99aeaf71/docs/work-packages/20261216_grand_lake_balance/package.md#L33-L198) | Transfer of older field performance to a new executable |
| Reuse the results at scale | [Large routing replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/46a71e61447d2da7e3290ef2eb051d0a99aeaf71/docs/work-packages/20261214_watershed_scale/package.md#L50-L128), [machine-readable exports](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/wepppy/weppcloud/routes/usersum/weppcloud/wepp-interchange.md#L1-L20), [observed-data fitting](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/wepppy/weppcloud/routes/usersum/weppcloud/observed-model-fitting.md#L1-L51) | Simultaneous production availability of every research capability or superiority under common hardware |

These pieces span the service, linked code and research notebooks. The current browser product alone does not make every row a single operation.

## Strong alternatives

The sample deliberately includes an online watershed service, engineering and operational systems, a specialist hazard service and a research repository. Each makes a different part of the proposal harder to defend. No empty cell or missing documentation is evidence that a competitor lacks a capability.

| Rival and primary documentation | Where it sets a demanding standard | Consequence for our claim |
| --- | --- | --- |
| [EPA HAWQS](https://www.epa.gov/waterdata/hawqs-hydrologic-and-water-quality-system) | Browser-based SWAT modeling with preloaded data, maps, execution, storage and outputs | The closest general web comparator here. Automation and a map alone establish little. Compare effort to reproduce a treatment result with all assumptions visible. |
| [USACE HEC-WAT](https://www.hec.usace.army.mil/confluence/watdocs/watug/hec-wat-framework) | Pluggable watershed tools, nested Monte Carlo and separation of natural variability from knowledge uncertainty | A more compelling documented case for formal engineering risk analysis. A seed sweep covers only part of that question. |
| [Deltares Delft-FEWS](https://publicwiki.avi.deltares.nl/spaces/FEWSDOC/pages/149162816/About%2BDelft-FEWS) | Operational time series and orchestration across externally supplied models | Prefer its evidence when the decision centers on operational model integration. |
| [ECMWF EFAS and GloFAS](https://www.ecmwf.int/en/research/projects/efas) | Continental and global probabilistic flood forecasts with seasonal outlooks | A synthetic network benchmark cannot support a claim about forecast reach or warning skill. |
| [USGS post-fire hazard assessments](https://www.usgs.gov/programs/landslide-hazards/hazard-assessment-faq-frequently-asked-questions) | Storm-dependent debris-flow likelihood and volume assessments for specific fires | A relevant operational standard. Debris-flow hazard and modeled sediment yield are different quantities. |
| [CUAHSI HydroShare](https://help.hydroshare.org/modeling/) | Sharing hydrologic model resources and metadata for collaboration | Test whether an independent team can reuse the artifacts. Open hosting alone is insufficient. |

## The strongest low-cost alternative

EPA describes SWAT Check integration in HAWQS. [Texas A&M explains how the checker flags unusual output](https://swat.tamu.edu/software/swat/swat-check/). An experienced investigator with such a tool could beat an agent. Use a WEPP-specific checker with an experienced reviewer for an additional diagnostic baseline, using the same public observations, time ceiling and hidden evaluation. Track which faults the reviewer finds, which controls they would change and how long they take. SWAT Check itself reads SWAT outputs. No cross-model compatibility is implied.

A national forecast service with committed reviewers and a ready blind corpus would have a stronger case for immediate execution. WEPPcloud offers a different reason to start a trial. We can show the exact inputs that made an inherited error invisible to a passing software comparison and construct a test with a physically determined answer. If the practice cases cannot demonstrate that advantage, favor the better prepared partner.

## How another platform could win

Invite teams with comparable post-fire capabilities, including a HAWQS or SWAT workflow, to nominate a fair common endpoint. Preselect two contrasting basins with independent event loads and a third held out for transfer. Give each the same boundary, data rights, forcing, treatment specification and labor ceiling. Freeze versions. Let a second operator repeat the analysis. Record data substitutions, unsupported tasks, person-hours, elapsed compute, closure errors, changes of treatment ranking under storm perturbations, held-out event-load error and successful replay without the author. Publish separate outcomes for native and custom extensions. Reject the comparative claim if peers equal or improve the full workflow with comparable or better evidence at lower cost. If the endpoint cannot be harmonized, leave the ranking unresolved.

For the Voyager form, use the concrete discovery challenge. Worldwide status adds no information a reviewer can verify from the form.
