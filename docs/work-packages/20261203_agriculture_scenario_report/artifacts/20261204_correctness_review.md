# Agriculture report correctness review

Implementation review pending on docs/palouse-agriculture-report. Evaluate the [report specification](../../../schemas/agriculture-scenario-report.md) and record reviewer, revision, date, retained evidence and findings at execution.

| User state or boundary | Required observation | Evidence |
| --- | --- | --- |
| Legacy property absent, stored zero, nonzero edit, invalid edit | Default without write, real controller reload, previous price retained on rejection | Pending |
| Different rates, rotations, areas and years | Native application and product grade → OFE mass → annual and crop-phase figures → displayed values | Pending |
| Complete, partial, zero and missing outputs | Same physical support for compared targets, honest absence and preserved zeros | Pending |
| Report interaction | Reference reversal, unit switch, print and accessible save feedback | Pending |

Record user-visible failures and recovery. Reconcile schedule and result provenance to the actual Forest browser report and replay the 45/90 case. Implementation closeout requires disposition of every medium/high finding.
