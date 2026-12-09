# Extend the fallow tillage catalog and regional qualification

## Progress

The 2026-12-06 UTC contract preserves the annual, mixed-tillage treatment, all old keys and default mappings. The added treatment keys are enumerated in ADR-0174. At each N level the variants must share the same harvest sequence, ordered fertilizer events, rates and crop dimensions.

## Execution

Read the three existing ten-year rotations and matched regional tillage sources in the Palouse management directory. Assemble six new physical decks, add the catalog rows, and check catalog, management parsing, crop identities, operations and upload/scenario selection. Run ordinary staged jobs with the paired WEPP runtime in a private validation instance. Read the consumed files and model outputs. Compare complete decades across the three stations and four soils and inspect harvests, fallow, paired N and native chemistry on the detailed Pullman set. Publish the report, conditions and exceptions. Obtain a separate agronomic disposition for operations and modeled responses.

## Surprises and discoveries

The conventional regional source uses an anhydrous applicator as a physical implement. The new calendars have a fixed surface urea program. Their autumn fallow sequence uses an actual double-disk drill on winter wheat planting day.

## Decision log

Score years 11–30 for the decadal treatments. Two complete cycles give equal weight to every crop and fallow position. A tied or reversed erosion comparison is a result to explain.

## Outcomes and retrospective

All twelve new catalog selections are implemented. The [study report](../../artifacts/study-report.md) covers 216 regional treatments, two annual controls, an independent repeat and the mixed-landcover scenario check. All regional daily and 30-year N and P budgets passed. The [agronomy review](../../artifacts/agronomy-review.md) supports using these treatments for beta comparisons and documents the limits of the modeled cereal yields. Revision 5 was qualified with the application through a pinned private runtime.

### Execution update

The six cropped/fallow calendars and all paired catalog rows are implemented. Distinct harrow/drill dates resolve the native same-day limitation found by independent review. Source-and-management checks on the isolated study runtime passed. Queue stages, frequency verification, regional comparisons and the mixed upload/Omni exercise are being checked on the complete runtime.

### Native residue investigation and qualification

The owner authorized extending this work on 2026-12-06 after the released writer returned asterisks in the first soil layer. Distinguish the simulated buried stock from a single implement's transferred mass. Freeze the revision 4 cohort, and use the native ablation protocol for separate formatting and chemistry lanes. Independently balance aboveground, buried and root dry masses across the implement day. Trace the harvested plant, exported grain and fresh organic N/P through harvest and tillage. A permissive parser or a clean existing ledger cannot qualify the change. Run the native release gates, paired controls and a fresh regional cohort for the integrated candidate. Publish scientific interpretation, any failure and scope limits before considering the candidate shippable.

### Autumn wheat establishment

Read back the native phase assignments and first autumn crop growth for all fallow years. The original field calendar suppressed autumn growth on every regional treatment. Keep its outputs for the matched revision 4 versus revision 5 native comparison. Use the nine corrected calendars only in a separate final cohort. Record establishment, harvests, residue and treatment comparisons, and distinguish experimental field observations from internally consistent modeled responses.

### Default-branch release

The owner approved merging the native fixes and vendoring revision 5 on the Palouse feature branch. The Forest default-branch build matches the executable bytes used for the regional qualification. The release carries the original selector name and refreshed lineage sidecars. See the [validation and release record](../../tracker.md).

### December 8 integration

Recovered the qualified feature branch onto current WEPPpy with its vendored revision 6 pair. Verified fresh management rendering and dated fertilizer inputs for all 18 treatments and repeated the 30-year hillslope and watershed simulations at Pullman. The [replay procedure and results](../../artifacts/reproduce.md#revision-6-compatibility-replay) distinguish this check from the regional revision 5 study.

The owner requested integration with the Palouse test harness and regeneration of the study with agronomic interpretation. The release replay uses the regional collector, report publisher and independent witness. All 216 regional cases completed on revision 6. The [report](../../artifacts/revision6/regional/report.md) gives the modeled tillage, nutrient and yield results. The [interpretation](../../artifacts/revision6/interpretation.md) documents low cereal yields and quantifies release sensitivity.

### December 9 annual rotation trial

Run the three wheat-first PCW single-OFE annual decks with paired Reference and Reduced N at Pullman on soil 68563 using revision 6. Keep the supplied crop calendars and verify native crop identity, annual yields, and dated fertilizer applications. Publish the six trials alongside the regional evidence with a report section per rotation set. The 90/45 lb N/ac wheat-after-pea rates are an exploratory transfer of the existing annual wheat pair. Barley after wheat uses 60/30 and harvested pea receives zero. Keep these study inputs isolated from catalog defaults.

The owner subsequently authorized the catalog implementation and conventional Reference N default on successful trials. Implemented keys 223–228 and the annual matrix in the revision 6 release replay. Native readback resolved the PCW pea alias to FPEA; all 180 Pullman pilot harvests produced grain, N and P. Regional qualification repeated all six treatments at each of twelve climate–soil combinations. Across 72 regional cases, all 2,160 harvests produced grain and exported nutrients, all 720 autumn wheat plantings showed growth, and every daily and full-period constituent budget passed. The earlier Hangman zero-wheat result concerned its same-day sowing and harvest. PCW barley yields are low, the unmodified cropped row widths are 0.8–1.2 m, and the tillages use different sowing dates. Interpret the PCW results as comparisons of complete management systems. The historical fallow results continue to use their own regional cohort and warm-up window.
