# Task submission panels

Base revision 52d2be9e0045039f9cc62aa4a8ce334c0c486340. The operator requested a base-controller reset of Summary and Exceptions whenever Pure NoDb controls submit a new RQ task, and explicitly included Climate and Landuse. Existing controllers variably clear one, both or neither. Use the dispatch boundary so a pending request immediately retires old feedback and a rejection can show its own diagnostics. Keep input metadata, report files, result configuration and neighboring controls intact. Post-fire's accepted input map table is distinct from its result Summary.

The controller contract under “Clear before enqueue” and the Climate and Landuse sections of the RQ controller state contract govern this amendment. Implementation is pending. Preserve authentication, backend operations, job IDs, bootstrap and polling. Test actual body clearing, panel isolation, delayed responses, retained structure, and the generated bundle.

Two independent read-only reviews approved the scope. Incorporated their clarifications on existing status clearing, Climate report refresh, custom result leaves, sibling forms and continued access to the last post-fire report.
