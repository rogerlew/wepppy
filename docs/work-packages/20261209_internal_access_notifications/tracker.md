# Internal access notifications tracker

## Progress

2026-12-09 21:04 UTC. Recorded the contract and compatibility plan before implementation.

2026-12-09 21:10 UTC. The isolated HTTP and SMTP acceptance run produced three private inbox notices and three multipart emails for the affected account. The account received an acknowledgment receipt while opted out. Repeated requests generated zero extra messages. Reviewers identified and the implementation addressed mobile overflow, checkbox alignment, and confirmation placement. Final screenshot captures, security and correctness disposition, and regression gates are underway.

## Validation matrix

| State | Required observation |
| --- | --- |
| Legacy or new account without a preference row | Membership delivery enabled in Profile and at the event. |
| Member added, removed and added again | Each actual decision reaches the affected account with the corresponding reason. |
| Repeated add, removal or current statement acknowledgment | No duplicate inbox entries or email. |
| User opts out before an add or removal | Audit and access decisions persist. Both membership delivery channels are silent. |
| New statement acceptance while opted out | An inbox and email receipt identify the statement version. |
| No eligible mailbox or mail transport unavailable | The inbox receipt and original decision survive. |
| User returns to Profile after saving | Same preference, visible confirmation and working section navigation. |
| Another account, unexpected preference value or failed CSRF | No recipient data disclosure or preference change. |
| Long reason with punctuation, newlines and markup | Plain readable content in the inbox and both email parts. |
| Desktop and narrow screen | Matching Profile headings and navigation, readable cards and shared email branding without horizontal overflow. |

## Local closeout

2026-12-09 21:19 UTC. Independent correctness and security reviews passed. The 576-test focused Python gate, frontend lint, 1,137 Jest tests and 9 Node tests passed. The separate full-suite gate remains red. Both the candidate and unmodified upstream fail the batch-deletion test that expects one catalog lock and observes two. The serial run was stopped after the failing comparison. The [validation receipts](artifacts/regression-gates.json) distinguish the focused gate, the failing partition, and the interrupted run.

The production code and focused tests are on the task branch at `14e196580`. The [visual review](artifacts/visual-review.md), [mail acceptance](artifacts/acceptance.md), and [completed ExecPlan](prompts/completed/implementation.md) are retained locally. Production activation requires the additive account-preference migration and a normal application release.
