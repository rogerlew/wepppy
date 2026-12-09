# Palouse Agriculture toe buffers

Implement one established perennial grass buffer for multi-OFE Palouse Agriculture. OFEs are consecutive sections of a hillslope. Classify the parent hillslope using the existing Agriculture rule, apply its rotation to the cropped sections and retain grass at the buffered toe. Agriculture scenarios inherit the parent geometry and cover. Compare strip widths in separate projects.

Qualify the default annual rotation at two lengths with the native WEPP-WQ executable. Retain per-OFE lengths, fertilizer application, harvest and simulation coverage. Security impact is low for the local harness and catalog. Any interface exposure must reuse the existing Palouse entitlement. [Execution plan](prompts/completed/implementation.md)

Implemented and verified locally on December 9, 2026. [Native and parent/Omni verification](artifacts/verification.md) · [Correctness review](artifacts/20261209_correctness_review.md) · [Progress and test results](tracker.md)
