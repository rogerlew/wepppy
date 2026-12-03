# Palouse specification review findings

Three independent reviewers examined runtime behavior, agricultural inputs and the tester workflow. Findings below were checked against the repository, the retained Hangman managements and the native beta 2 documentation. The [revised specification](../../schemas/palouse-agriculture-mvp.md) records implementation requirements and acceptance cases.

| Priority | Finding and evidence | Disposition in the draft |
| --- | --- | --- |
| High | Both uploaded and gridded rasters enter `Landuse._build_NLCD`. The map loader also resolves a new name containing `palouse` to the legacy map. | Bind original classes to the actual NLCD source and delineation. Resolve the new catalog explicitly. Test an upload containing 82 and reused hillslope IDs. |
| High | Omni clones the parent's WQ control state. Both execution paths can skip work based on baseline erosion artifacts. The generic WQ panel also permits manual control edits. | Reconcile controls from child assignments, stage native inputs locally, and regenerate on explicit Agriculture runs. Make the catalog authoritative in this preset. |
| High | Both native betas declare WQ capability. Hangman lentil management emits `L97_Pea_`, and native chemistry looks up emitted plant names. | Default to the beta 2 release pair or a verified successor. Verify crop IDs, pulse proxy and initial chemistry before publishing each program. |
| High | The generic `run-omni` handler checks scope and run access. Omni currently opens Disturbed in the child and the general builder describes fire scenarios. | Provide a Palouse-specific Agriculture path with existing WQ beta action permissions, including direct submissions. |
| Medium | Hangman field sources specify mulch-till winter wheat and no-till lentils. Autumn wheat fertilizer can occur in the lentil harvest year. | Correct the selector example and check target crop, application date and native applied N across the rotation boundary. |
| Medium | The Omni summary links a scenario name and reports discharge and soil loss. It provides no direct interpretation of fertilizer comparisons. | Show the treatment description and use the child run browser. Check same-hillslope, same-date surface nitrate-N exports in kg N/ha. |

The agronomic review verified the published Pullman wheat rates and found different fertilizer placement methods by tillage. The class-82 default, the source for fertilizer placement under Hangman mulch till, the crop chemistry proxy, and regional starting soil nutrient and deposition inputs remain open. The catalog can add other combinations as their schedules and input sources are documented.

Closed 2026-12-02 21:01 UTC. Review evidence is from source code, field management files and literature. Native runs, rendered UI observations and field validation of the proposed preset remain pending implementation. [Review plan and outcome](prompts/completed/review.md)
