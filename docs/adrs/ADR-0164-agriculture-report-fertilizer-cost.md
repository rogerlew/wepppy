# ADR-0164: Nitrogen material cost in the agriculture scenario report

Status: Accepted for implementation
Date: 2026-12-03

## Decision and rationale

Introduce one parent project nitrogen material price in USD/kg actual N, initially 1.19 / 0.45359237. USD/lb N follows regional enterprise budgeting and costs can be compared even when products have different grades. Apply the editable price to N mass from each executed product schedule. Report cost per matched agricultural area and per receiving crop occurrence. For otherwise matched wheat phases divide the higher-rate treatment's extra cost per acre by a positive grower-supplied wheat price per bushel. This states a yield threshold without requiring calibrated crop revenue. The full aggregation and rounding examples are in the [report specification](../schemas/agriculture-scenario-report.md).

The annual hillslope loss table reports area in hectares to three decimal places. Compare area from this table and from executed OFE dimensions allowing the rounding interval at the printed precision, with a 0.00051 ha absolute tolerance. Match the modeled hillslope and mapped land identity as well. On Forest, hillslope 1 is 9.362 ha in the annual output and 9.361881 ha from native chemistry dimensions.

## Evidence and alternatives

USDA AMS report 3657 for the week ending 2026-11-27, issued 2026-11-30, lists Pacific Northwest distributor asking prices for urea (46-0-0) at $857.00–$1,350.00 per US short ton, averaging $1,094.25 FOB. The report PDF retrieved 2026-12-04 UTC had SHA-256 `c6ccd9788578edb31555dd160e6e450d8ce46f80c8f545f900271967065752f5`. One short ton contains 920 lb actual N at this grade. Rounding the quotient to cents yields $1.19/lb N. A live market price would change past comparisons. A single price per ton of product would assign identical value to different grades. This is a dated regional material-cost assumption, and users with a local price can replace it. [USDA AMS series 3657](https://www.ams.usda.gov/mnreports/ams_3657.pdf)

## Provenance and recovery

The project owner and Codex discussed these defaults in the Palouse report design conversation on December 3, 2026 Pacific. The owner requested an editable default, accepted the specification direction and directed serialization to WEPP-WQ NoDb. Codex prepared the calculations and implementation specification. Before this addition the report and its price did not exist. A future benchmark revision must retain explicit project prices and document its effective scope. Withdrawing the report leaves its additive property inert. [Work package](../work-packages/20261203_agriculture_scenario_report/package.md)
