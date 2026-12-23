# Opt-in recording on wepp1

Closed 2026-12-23 UTC. Implemented and verified the wepp1 override, browser and server behavior locally. Production rollout and measurements remain separate. See the [tuning record](../../infrastructure/weppcloud-tuning/recorder.md).

The operator requested turning off routine recording after reviewing the cost of recording background polls. Keep explicit capture, historical logs and playback. Verify that normal controllers still work, stale sends cannot write and the WEPPcloud production override alone changes defaults. No live deployment, logging replacement or other tuning is included.

Security impact is low. Existing route authorization, CSRF, payload checks, restricted files and promotion permissions stay in force. This reduces collection and adds no privilege. See the [tracker](tracker.md) and [decision](artifacts/20261222_contract_decision.md).
