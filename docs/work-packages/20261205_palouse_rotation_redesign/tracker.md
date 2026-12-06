# Rotation redesign tracker

- Implemented watershed assignment and paired Reference and Reduced N management for 0, 2, 3 and 5 fallow years in ten. Transition cropland defaults to three. [Decision and assumptions](../../adrs/ADR-0171-palouse-fallow-frequency-defaults.md)
- Verified eight 30-year native cases, each using the production preparation and reporting paths. [Qualification and independent review](artifacts/correctness-review.md)
- Qualified the previous wheat/barley/fallow tillage treatments across 36 regional cases. [Regional results](../20261205_palouse_tillage_validation/artifacts/qualification/regional-20261206/README.md)
- The historical Wilke field sequences document the choice of frequencies. Exact field reconstruction and field calibration are outside the operating beta requirement. [Field-year review](artifacts/field-year-sequences.md)
- Independent implementation and agronomy reviews identified cereal drill geometry, the two-fallow barley sequence, the unrequested report change, a failing upload fixture and missing end-to-end evidence. Hold release for disposition and requalification. [Review and actions](artifacts/implementation-agronomy-review.md)
- The owner expanded the work to include the shared native phosphorus solver. The five-fallow Reduced N beta 5 case fails period P conservation, including with the previous crop inputs. The beta 5 evidence remains the pre-correction baseline. [Eight treatment receipts](artifacts/corrected-qualification/frequency-results.json)
- The owner selected **WEPP-WQ beta 5 revision 3** for the shared correction. Release evidence must identify the full and hillslope binaries and the matching upstream and vendored changelog.
