# WEPP-WQ hillslope inputs

WEPP-WQ is a selectable internal beta using the registry's existing developer-role policy. WQ-capable binaries remain available through the ordinary executable selector. A release declares its executable support with the boolean feature `wq_supported`. Missing declarations mean false.

The run-scoped WeppWq NoDb controller owns a mapping of positive WEPP hillslope IDs to WQ control-file text. In the WEPP controller a dedicated WEPP-WQ section lets a beta operator enter the WEPP hillslope ID and prepared WQ control text and save or remove the input. Identify the current run or scenario, show saved IDs, provide feedback, and explain that referenced chemistry inputs must already be staged. Saving settings does not launch a simulation. Link to end-user instructions and describe current binary availability.

Preparing a selected continuous hillslope atomically materializes its saved text as p<ID>.wq under that scenario's runs directory. Only enabled mod state and a saved entry select a manifest. Disabling the mod preserves settings for reuse and ignores leftover files. Legacy runs have no settings. A watershed contrast consumes its selected hillslope passes without generating or selecting chemistry inputs. Single-storm chemistry remains unsupported. Standard WEPP execution and the public binary selector retain their existing access policies.

Verification covers mod visibility, save/remove and persisted state, generated file contents and invocation selection, disabling, scenario-local materialization, and a rendered controller with human-factors review.

## Native input format

The beta 2 native reader takes a positional text manifest. Emit six introductory lines, then the crop, pesticide and fertilizer database paths in that order. Three label lines precede the atmosphere path, and three more precede the integer OFE count. Each OFE contributes six records: three label lines, a chemical management path, a soil chemistry path, and one residue-fraction line. Thus a one-OFE file has 23 records. File path fields have a native width of 100 characters. Relative paths resolve from the manifest directory, which also contains the fixed crop-name map.

NoDb stores nonempty control text. Saving it checks the hillslope identifier and stores the selection. The runner checks the continuous mode, selected file and executable capability; Forest reads the chemistry files and checks the OFE and layer layout when it runs. Each active OFE requires the same stable layer count (1–10). Supply exactly one space- or tab-separated finite fraction in [0, 1] per active layer, top first. The sum tolerance is 0.000001. The reader normalizes accepted roundoff. Relative paths start at the manifest directory; use plain left-aligned filenames on the path records. Each OFE block requires its own burial line when adapting an upstream control file. [End-user instructions](../../wepppy/weppcloud/routes/usersum/weppcloud/wepp-wq.md)

## Review and implementation evidence

The independent usability and human-factors reviewer approved the design and rendered implementation on December 1, 2026. Review covered placement above Run WEPP, run and hillslope identification, saved-record selection, confirmation before removal, visible labels, live status, and preservation of edits on failed saves. The WEPP controller delegates editor actions so the same controls work after dynamic Mods-menu mounting.

The beta native writer opens two run-scoped siblings of the materialized manifest, `p<ID>.wq.dailyChemicals.txt` and `p<ID>.wq.chemgraph.txt`. Scenario preparation detaches inherited symbolic links at those two output names. The model can then replace its own files without changing source-scenario results.

Full-period chemistry ledgers are offline validation diagnostics. The native executable accepts a fresh output pathname through `WEPP_WQ_BUDGET_FILE`. Runner child processes clear any inherited budget pathname so retries and concurrent scenario jobs cannot select a shared diagnostic output.
