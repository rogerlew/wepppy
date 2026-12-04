# Multiple Scaling Reference Location tracker

Completed local implementation and feature qualification on 2026-12-04 UTC.

- [x] Captured the existing centroid behavior and reproduced the native field-separator defect with both dry references.
- [x] Completed two independent reviews and ratified the [contract](../../schemas/climate-precipitation-scaling-contract.md#multiple-scaling-reference-location) at `186221e54` before changing runtime behavior.
- [x] Implemented WEPPpy acquisition, UI, queued upload and report at `80673c94d`. Fixed native serialization at wepppyo3 `977cd15` and packaged the tested Python 3.12 module at `ef8c684`.
- [x] Verified both locations with synthetic normals and a three-year uploaded station record through a real queue and WEPP. Verified failure recovery and the legacy default.

See the [completed plan](prompts/completed/implementation.md) and [correctness and qualification record](artifacts/20261204_correctness_review.md).
