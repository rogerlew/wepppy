# Agriculture report security review

Independent reviewer wq_security examined the route, NoDb and UI against the [report contract](../../../schemas/agriculture-scenario-report.md) on 2026-12-04 UTC. Revision `24a6298b1` incorporates all findings. The new mutation affects one parent report assumption.

| Finding or boundary | Disposition |
| --- | --- |
| Parent path alias could diverge from the project used for authorization. | Fixed. Resolve the authorized and canonical parent to the same permitted physical location. Reject aliases, nested targets, invalid identifiers and unknown selected scenarios. Child output resolution stays inside the selected target. |
| Hydrating a legacy controller during a report read could initialize its version marker. | Fixed. Parent-scoped read inspection preserves existing project schema and NoDb state throughout GET and HEAD, including shell rendering. Reads of older controllers return the fixed default. Normal authorized saves use the regular transaction. |
| Root-only nonowners could save through the new handler. | Fixed. Shared edit eligibility requires an authenticated Admin or parent owner and a writable, unprotected project. Ordinary public and authorized private readers can see the report. |
| Browser request and failed writes | Normal CSRF applies. Real Flask sessions tested valid owner edits, missing CSRF, outsiders, public read-only access, readonly projects, legacy missing price, absent controller and child-context denial. Rejected edits preserve stored state. |
| Concurrent writes and price persistence | Scalar validation precedes a short transaction with durable refresh and stale-state handling. A new browser session read the editor's saved zero and both children retained their controls and model inputs. |

The independent reviewer closed the medium and high findings. The final low-severity malformed identifier case now returns 404. The [session and persistence tests](../../../../tests/weppcloud/routes/test_agriculture_report_price.py) and [browser evidence](20261204_correctness_review.md) exercise the changed boundaries. No production permissions or project data were changed in qualification.
