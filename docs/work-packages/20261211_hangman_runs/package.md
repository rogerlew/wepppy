# Hangman Creek AgFields runs

**Closed 2026-12-12.** Roger accepted the disposition of Mariana’s report and owns follow-up when a qualifying WEPP-Forest release is ready.

Opened 2026-12-11 19:45 UTC. Mariana Dobre reported the discrepancy on December 6 to Roger Lew and Erin Brooks. Her report links directly to the [Hangman project](https://wepp.cloud/weppcloud/runs/mdobre-undimmed-cellulite/ag-fields/).

Mariana lowered the basal crop coefficient (Kcb) from 0.95 to 0.5 across fields and managements to reduce evapotranspiration and investigate low outlet discharge in the combined agricultural and forest simulation. Concept 2 completed with the same outlet series. Concept 1 failed in July and December. Hybrid completed in July and failed in December.

## Investigation and exit criteria

1. Establish which Kcb values the agricultural hillslopes consumed. Trace a controlled coefficient change from the edited plant settings through generated inputs, field water balance and PASS files to the routed outlet series for element 4847.
2. Explain the two December job failures independently. Compare the same inputs under the July and December executables before attributing either failure to a release change. Retain the native diagnostic, input and build identity for each comparison.
3. Give Mariana and Erin a disposition for each routing scheme and identify which fresh outputs can support a repeat comparison with USGS station 12422990. Any repair claim requires a replay through the failed boundary and a readable fresh outlet series.

The [streamflow report](artifacts/streamflow.html) covers 2008–2024. The [field report](artifacts/ag-fields.html) groups modeled sediment delivery by two- and three-year crop sequences and dry or wet years. Unequal field counts matter when interpreting those comparisons. Both HTML attachments are preserved as supplied. Their linked companion downloads were outside the transfer.

Security impact is high for the added crop-loop read/write endpoints and generated native inputs. The package includes an independent security review. The complexity budget covers artifact inspection and isolated replays with existing tooling. The authorized implementation covers WEPPpy execution checks and routing orchestration plus native HBP aggregation in wepppyo3. A separate agent owns the WEPP-Forest producer fix.

## Disposition for Mariana and Erin

The December agricultural field runs lacked the working-directory PMET table, so editing the parent Kcb table did not change field evapotranspiration. The AgFields changes supply crop-loop Kcb and RAWP values to the field decks and route their output using native HBP. At fixed RAWP 0.80, lowering Kcb from 0.95 to 0.50 increased mean discharge at outlet 4847 over 6,210 days from 1.828 to 1.901 m³/s for Concept 2 (+3.98%) and from 1.887 to 1.988 m³/s for Hybrid (+5.32%). These fresh outlet series support a new comparison with the gauge. The comparison reported in the original attachment used earlier runs.

December Hybrid rejected a negative particle concentration already present in its source. December Concept 1 encountered a native residue-decomposition arithmetic fault at parent 1246. In the 261210 replays Concept 1 stopped at parent 281 on a negative concentration at Kcb 0.50 and at parent 1246 on the arithmetic fault at Kcb 0.95. Concept 1 produced no fresh outlet series. Roger will qualify the Forest fixes after the defect hunt using the retained decks and replays. Forest release and production deployment remain deferred.

See the [tracker](tracker.md) and [completed investigation ExecPlan](prompts/completed/investigation.md).
