# Independent contract reviews

Both read-only reviewers examined the decision, current route and proposed contract amendments against base 932ad0b3c on 2026-12-18 UTC.

- 21:09:54 security reviewer accepted. Preserve destination authorization precedence and place the check before legacy receipt recovery. Disable registry cleanup on inspection. Keep messages generic. Accepted all recommendations for implementation and tests.
- 21:09:57 correctness reviewer accepted. Preserve stricter single-input behavior with fork-specific wording. Check unrecorded started jobs using project identity rather than incidental arguments. Existing console error handling already presents the refusal and restores submit. Accepted all recommendations.

No blocking findings. Implementation and its security review remain pending.
