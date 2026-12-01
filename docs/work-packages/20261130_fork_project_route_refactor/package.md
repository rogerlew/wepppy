# Fork project route refactor

Reduce the 653-line fork handler by extracting the phases of destination admission and user registration. Preserve the HTTP contract, authorization, receipt writes, replacement guards, queue arguments, and claim handoff. Use the existing fork/archive route and vector retention/recovery tests for acceptance.

Security impact is high because this public handler authorizes replacement of a destination tree. Record a by-surface review in the package.

[Tracker](tracker.md)

Closed locally on 2026-11-30 UTC. [Security review](artifacts/security_review.md)
