# Forest worker native release verification

On December 6, 2026 UTC, the live Forest batch worker used the daily-chemistry-only extension SHA-256 `94da623c1a9747a73606f1cccd05de2ab5cc41dffca50327ecd63bbe86833164`. Its existing Compose override bound `/var/tmp/forest-pr763/py312` above the shared WEPPpyo3 checkout at `/workdir/wepppyo3/release/linux/py312`. That shared mount serves the web, RQ, query and other Python services. Update the release bind as well as WEPPpy when rolling out the approved change.

The candidate package at `4ca542e3456718f3a6303b96549ab2fbb42860da` retains the preceding daily chemistry, Gregorian HBP and climate releases and adds the native Palouse function. A fresh shallow Git fetch of that exact commit from upstream returned shared object SHA-256 `b3ec18bc8f961b43b06bdc14f9dc76d28553f841bb8550005a6cf0c60160caf4`. A fresh offline release build reproduced the same object using the retained lock. [Pinned source and build procedure](https://github.com/wepp-in-the-woods/wepppyo3/blob/4ca542e3456718f3a6303b96549ab2fbb42860da/docs/release-provenance.md#palouse-surface-conductivity-2026-12-06) · [Native package PR](https://github.com/wepp-in-the-woods/wepppyo3/pull/6)

The production startup preflight launched a second process with the candidate release in the Forest batch worker image (`sha256:27f3c409f45318dff99756cd854b7a03395f406da82c26dd3c0b6f9efbd4135b`) at UID 1000, GID 993. The same image and identity with private Redis and copied completed projects executed `Wepp._prep_soils` via the production subprocess pool. Source soil came from SSURGO map unit 68563. The receipt reads the resulting WEPP hillslope 2 soil deck on disk.

| Case | Original surface (mm/h) | Prepared 0–200 mm (mm/h) | Deeper horizon conductivity |
| --- | ---: | ---: | --- |
| Conventional, 201 | 32.4 | 1.914689 | Preserved |
| Mulch, 82 | 32.4 | 17.157344 | Preserved |

The full native Rust library suite passed 117 tests and the native interchange Python suite passed 189. The combined startup, daily chemistry and Palouse conductivity selection passed 18 tests. The running services retained their existing pin throughout verification. On rollout, jointly verify both app and native revision using the existing Forest Compose overlays and inspect a prepared conventional or mulch-till soil from the actual worker. [Rollout and rollback](../../../../docker/README.md)

The normal merge of [wepppyo3 PR #6](https://github.com/wepp-in-the-woods/wepppyo3/pull/6) placed the tested pin `4ca542e3456718f3a6303b96549ab2fbb42860da` on native main at `405afad19ecdd3581d701b9573316efdab34a8e9`. The merged interchange ELF matched SHA-256 `b3ec18bc8f961b43b06bdc14f9dc76d28553f841bb8550005a6cf0c60160caf4`.
