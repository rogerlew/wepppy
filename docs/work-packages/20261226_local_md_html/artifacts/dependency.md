# Browser Comrak dependency decision

Accept [comrak-wasm 0.0.13](https://github.com/jeremy-code/comrak-wasm/tree/v0.0.13) only for the standalone utility. The [existing adapter decision](../../20261120_comrak_markdown_migration/artifacts/20261120_dependency_evaluation.md) supports Python callers. A Python render would require uploading the text. Reuse the frontend distribution process used for jwt-decode. No service, framework, separate compiler, code highlighting or model path. Use only initialization and the synchronous string-to-string HTML function.

The [npm registry](https://registry.npmjs.org/comrak-wasm) listed one maintainer, 14 pre-1.0 releases from August through December 7, 2026 and zero npm dependencies. Funding, breaking change frequency and continuity are unknown. Pin the tarball by version and lockfile integrity. The alternative npm comrak release candidate binds an older 0.48 fork predating the [autolink](https://github.com/kivikakk/comrak/security/advisories/GHSA-xg9p-p4jc-c46g) and [table](https://github.com/kivikakk/comrak/security/advisories/GHSA-j7hq-qg5v-47jq) fixes.

## Advisory disposition

The [tagged Rust lockfile](https://github.com/jeremy-code/comrak-wasm/blob/v0.0.13/Cargo.lock) includes 136 packages including tests and Comrak 0.59.0, the same parser version as comrak-ext 0.2.8. On 2026-12-26 cargo audit reported three serde_json 1.0.154 advisories for [Value](https://rustsec.org/advisories/RUSTSEC-2026-0650), [RawValue](https://rustsec.org/advisories/RUSTSEC-2026-0649) and [boolean map keys](https://rustsec.org/advisories/RUSTSEC-2026-0659). The [binding](https://github.com/jeremy-code/comrak-wasm/blob/v0.0.13/src/lib.rs#L94-L103) passes user text as a Rust string directly to Comrak. Only fixed application options go through serde_wasm_bindgen. No JSON deserialization of user data, plugin invocation or untrusted themes. No reachable path to those findings identified here. The lock also has unmaintained bincode and yaml-rust and four yanked package warnings. Reassess the lock and the call path on upgrades or option changes. This review does not attest a reproducible binary build.

## Distribution readback

Clean npm ci with legacy peer dependencies and the production build emitted the loader (27,721 bytes), WASM (2,447,300 bytes) and BSD-2-Clause license. Compared each file in node_modules, dist/vendor and the HTTP response under /weppcloud/static/vendor/comrak-wasm/ byte for byte. The binary had the application/wasm media type. SHA-256 digests follow in that order.

    a3ef200bf9ab34a2cad3c9b46a4660f83f64b0a9f794ffbb7177a0f319507ba8
    32858f8d96ea775b96902f45346482248bd8c27120fb4917f973aff3be5f9df4
    b42ad94355f24bdd7fb3d0081a7f0c7e5915de5af2fd432546b89e376e28070c
