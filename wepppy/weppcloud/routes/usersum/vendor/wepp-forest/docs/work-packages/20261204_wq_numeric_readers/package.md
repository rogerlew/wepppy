# Soil and database numeric input repair

The Linux Forest WQ chemistry host accepted malformed required numbers in soil parameter, fertilizer database and pesticide database records. A successful run could therefore publish daily chemistry from a partial input. The repair requires a finite value for each of the eleven soil scalars and each consumed database numeric field. A short database row fails at that physical record. Historical soil sentinel defaults, inline fertilizer and selection by fertilizer database row retain their existing meaning.

The three WP1 reproductions and a fertilizer application that actually selects database row 1 drive acceptance. Compare every generated native file on valid cases. Require a nonzero exit, original record, field and no newly generated daily chemistry on corruptions. Both native roles build the same corrected library.

[Execution plan](prompts/completed/execute.md) · [Tracker](tracker.md) · [Verification and reproduction](evidence/results.md)
