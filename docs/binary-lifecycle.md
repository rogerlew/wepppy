# WEPP and CLIGEN Binary Lifecycle

**Forest 261222 inventory.** The [Forest native contract](schemas/forest-native-contract.md#installation-and-choices) takes precedence for its scope. For Rust, the approved public release and paired runtime checks replace Fortran build and library requirements. WEPP Exec and Config Builder offer wepp_forest_rs_261222 after both roles pass verification. Both Palouse Agriculture presets use it. The six WQ beta pairs are retired. The legacy aliases and non-WQ defaults are unchanged.


## Scope

Release-sidecar MOFE and uploaded-input compatibility declarations follow
[CBEXEC-01](schemas/wepp-executable-selection-contract.md). Metadata-only remints
verify binary identity and preserve original build provenance; they are not
new executable builds. Sidecar capability changes must participate in Builder
registry freshness. The release generator on wepp-forest's default branch is
the source of vendored declarations.

Lifecycle policy for vendored watershed/hillslope binaries in `wepp_runner/bin`
and the Linux CLIGEN 5.3.2 executable in
`wepppy/climates/cligen/bin/cligen532`.

## Canonical Build Environment

- Canonical build host compiler: `/usr/bin/gfortran`
- Pin `PATH=/usr/bin:/bin:$PATH` for research and release builds as well as `FC`;
  the compiler locates assembler/linker tools through PATH. The native dated
  release builder already enforces this. Build watershed and hill targets sequentially.
- Disallowed toolchains for vendored builds: Homebrew, Conda, or user-local compiler/runtime stacks
- Required ELF interpreter: `/lib64/ld-linux-x86-64.so.2`
- Required `libgfortran` source: system package libraries (`/lib*` or `/usr/lib*`), not vendored runtime blobs

## Provenance Rejection Criteria

Automatic reject if interpreter, `RPATH/RUNPATH`, or resolved library paths include any of:
- `/home/linuxbrew/.linuxbrew/lib/ld.so`
- `/opt/homebrew/...`
- `/home/*/miniconda*/...`
- `/home/*/miniforge*/...`

Automatic reject if:
- interpreter differs from `/lib64/ld-linux-x86-64.so.2`
- `libgfortran` resolves outside system library prefixes
- non-system dynamic dependency paths are present

## Required Gate

All required release/vendoring gates must be reproducible using committed
resources, or generated outputs from committed inputs. Private run directories,
untracked holdouts and host-local datasets cannot be prerequisites. Record the
source commit for cross-repository fixtures. Preserve external scientific
studies as supplementary evidence, without making their storage locations
mandatory. The reconciled-condenser replay is retired. New defect gates require
a committed bounded reproduction or deterministic generator first.

Run for every candidate vendoring operation:

`tools/check_wepp_binary_provenance.sh <binary> [<binary> ...]`

The gate validates interpreter, compiler/runtime fingerprints, `RPATH/RUNPATH`, and `ldd` resolution paths.
Nonzero exit means the binary is not eligible for vendoring.

## Vendoring Enforcement

`tools/rebuild_vendor_wepp_260319.sh` enforces provenance twice:
1. on `wepp-forest/release` build outputs before install into `wepp_runner/bin`
2. again on vendored targets after install

This prevents non-compliant binaries from passing the vendoring path.

Finalize and validate sidecar JSON before exposing a new release to discovery.
When updating installed metadata, write a complete temporary file in the same
directory and atomically replace the sidecar; never truncate it in place. Hold
release files fixed while running discovery/Builder validation.

## Runtime Enforcement

`wepp_runner` now enforces this provenance contract at runtime before launching any
hillslope, flowpath, or watershed WEPP executable. The runtime guard checks:

- ELF interpreter equals `/lib64/ld-linux-x86-64.so.2`
- no Homebrew/Conda path fingerprints in interpreter or resolved dependencies
- `RPATH/RUNPATH` entries remain in system library prefixes only
- dynamic binaries resolve `libgfortran` from system library prefixes

The guard intentionally fails fast with an explicit remediation error if a selected
binary violates policy. For emergency triage only, operators can bypass the guard by
setting `WEPP_RUNNER_SKIP_BINARY_PROVENANCE_CHECK=1`.

Legacy static binaries (`ldd` reports `not a dynamic executable`) are permitted for
backward compatibility, but all dynamically linked binaries are enforced against the
full provenance policy.

## CLIGEN 5.3.2 Release Pair

CLIGEN source releases are built in `/home/workdir/jimf-cligen532` with:

    RELEASE_LABEL=<reviewed-label> \
      COMPILER=/usr/bin/gfortran \
      tools/build_cligen_release.sh

That command builds in a disposable directory and creates
`release/linux/gfortran/cligen532` plus the adjacent `cligen532.json`. The
`cligen-binary-provenance-v1` sidecar records the binary SHA-256 and size,
CLIGEN version, source commit and tree, canonical source-file manifest,
compiler identity, flags, build time, and ELF metadata. The source build
rejects dirty `.f`, `.inc`, and makefile inputs.

From `/workdir/wepppy`, validate and install the pair with:

    python3 tools/vendor_cligen_release.py \
      --source-root /home/workdir/jimf-cligen532 \
      --expect-source-commit <full-commit> \
      --expect-release-label <reviewed-label>

The vendor tool requires the source checkout to match its remote-default
branch, validates every source-manifest entry, checks the system compiler and
ELF interpreter, stages both files, and installs modes `0755` and `0644`.
Separate files cannot be replaced in one atomic filesystem operation. The tool
therefore validates before replacement, restores both prior files after a
caught failure, and relies on strict runtime verification to reject any mixed
pair left by an external interruption.

Every packaged `cligen532` launch requires the adjacent sidecar and verifies
the binary digest, size, optimized role, clean-source claim, source identities,
and canonical manifest digest before process creation. The run-local CLIGEN log
records the CLIGEN version, release label, binary and sidecar digests, source
commit/tree/manifest digest, and `binary_identity_status=verified`. Historical
`cligen43`, `cligen52`, and `cligen53` executables remain runnable without
sidecars but are explicitly logged as `legacy_unverified`.

The JSON hashes provide integrity and connect the binary to claimed source
bytes. They do not authenticate the publisher. Publisher authentication needs
a separately governed and verified signature over the sidecar.

### CLIGEN seeds and storm timing

WEPPpy bundles `5.323-k10.1`. Its [Fortran burn loop](https://github.com/rogerlew/jimf-cligen532/blob/f7f337b026dc2eee18e098a3c5de72cd0c601a2e/cligen532/cligen.f#L723-L738)
discards N draws on streams K1 through K10 for `-rN`. K10 controls
relative time to peak, the fraction of storm duration before peak intensity.
The faithful [CLIGEN Rust 6.0.0 loop](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/crates/cligen/src/cbk7.rs#L145-L175)
advances K1 through K9. With the same positive burn, storm timing can
therefore differ even when precipitation totals agree. For reproducibility
retain the generator release and digest, station and weather inputs, mode,
requested seed and effective burn. The seed alone cannot identify a storm.

**Blank can still mean a positive burn.** WEPPpy’s modified stochastic
PRISM, E-OBS and AGDC wrappers forward the optional override to
[`par_mod`](../wepppy/climates/cligen/cligen.py), which uses
12345 when it receives `None`. Explicit zero stays zero. Vanilla and
ordinary observed generation can omit the argument entirely. Historical
PRISM 800 m and the Daymet-backed ObservedPRISM follow observed paths.
Check the actual invocation when reproducing an automatic run.

In a [paired Linux comparison](work-packages/20261223_cligen_rs_integration/artifacts/comparison.md)
with aligned command headers, omission and zero each matched across
generators. At 12345 only the time-to-peak field changed on 2,243 generated
days and 683 observed-input days. These are two fixed station examples.
They establish neither a universal parity guarantee nor the effect on
WEPP runoff. The [current seed contract](ui-docs/contracts/climate-cligen-seed-contract.md)
continues to govern deployed WEPPpy.

## Vendored WEPP Release Log

On December 10, 2026 both Palouse Agriculture presets adopted `wepp_261210_wqbeta6` and the seven presets previously using `wepp_261207` adopted `wepp_261210`. Each dated alias is byte-identical to its beta 6 counterpart with WQ disabled by its own sidecar. The paired reader comes from wepppyo3 commit `f0677d5a8e283337f14ddcee7d7e2129559afe1b`. [Binary metadata](https://github.com/rogerlew/wepppy/blob/8801193413fe034ec9ee430e3aa456751b39b06b/wepp_runner/bin/wepp_261210_wqbeta6.json) · [Integration evidence](work-packages/20261210_palouse_beta6_integration/tracker.md)


WEPP 261010 pairs the model with the existing component-v3 native reader.
See [the v3 compatibility contract](schemas/pass-components-v3-contract.md).
Regenerate every contributing PASS file with the same selected build; do not
mix legacy and v3 files during Roads or AgFields integration. Existing binary
defaults remain unchanged. Mutation, disturbed rankings and Cedar water
verification are complete for the promoted candidate; vendoring alone is
not deployment approval. See [ADR-0084](adrs/ADR-0084-chrqin-source-normalization-release.md).

| Date | Release | Source | Binary SHA-256 | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-07 | `wepp_261207`, `wepp_261207_hill` | Forest `cb4984d8a0`, alias of beta 5 revision 6 | watershed `322c0cdf00605a8e1b60d75d723f46a9962d5a63059194d36075f3368a44b6d7`, hillslope `3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7` | Watershed breakpoint climate repair. Both sidecars disable WQ. Replaces the 261118 preset selection in `disturbed-mofe`, `disturbed9002-10-mofe`, `disturbed9002-10m-wbt`, `disturbed9002-wbt-mofe`, `disturbed9002_wbt`, `i-crews`, `i-crews-mofe`. [Release notes](../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261207_release_notes.md) |
| 2026-12-07 | `wepp_261204_wqbeta5`, `wepp_261204_wqbeta5_hill`, beta 5 revision 6 | Forest `cb4984d8a0d6fcf962e8d97efb3b36ca9886bc2a`, WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` | watershed `322c0cdf00605a8e1b60d75d723f46a9962d5a63059194d36075f3368a44b6d7`, hillslope `3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7` | Restores dry-soil nitrification response and corrects tile capacity and perched drainage. Includes revision 5 harvest-residue accounting. Restore WEPPpy `7edd520ea` for the preceding master pair (revision 4), or `28c4527ae` for revision 5. [Release notes](../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-6) |
| 2026-12-06 | `wepp_261204_wqbeta5`, `wepp_261204_wqbeta5_hill`, beta 5 revision 5 | Forest `0e106128b72de573d63ab127c8b04584219b1811`, WEPP-WQ `3a0b1752d2a573333e77fb1235633625258124ff` | watershed `4ca0bcb83992c9be104078110bae053cb5e1550862c7acd061829fd906d97405`, hillslope `88d5a401193c0cc310dfabdd0733841e8f30d3ffe36b7e3570483d51c057875e` | Removes duplicate nutrient inputs when crop residue is buried. For revision 4 restore both binaries and sidecars from WEPPpy `0cd90c86a`. [Release notes](../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-5) |
| 2026-12-06 | `wepp_261204_wqbeta5`, `wepp_261204_wqbeta5_hill`, beta 5 revision 4 | Forest `5e0e9702e012ca0b2f92590c3e41fbda172c6a76`, WEPP-WQ `316eb7f3a4f74a78b52fd57aac4235ec45945f65` | watershed `0ddc851517c0a2f1ba8e8f39c7e344599c46a9ffabee1947e99eb7236e9f62d7`, hillslope `3a2f358bbc0e2cea794f7e2286824f7848940467fbd7ebb0f2cd8e294af3e0f1` | Repair ammonium partition near 5 °C and long-term stable organic nitrogen accounting. For revision 3 restore both binaries and sidecars from WEPPpy `bb8d33dff52803f96f0892993e8e45ce9908f618`. [Release notes](../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-4) |
| 2026-12-05 | `wepp_261204_wqbeta5`, `wepp_261204_wqbeta5_hill`, beta 5 revision 3 | Forest `012b046940bfc80fb3465aa97d5135b56df88df1`, WEPP-WQ `de93921040d4efa812249a35b6cad5f2d34da129` | watershed `f5fe1e69c488f3074c1d7a5d292dc87cbf5075a22341f9df16015209760f25af`, hillslope `5aaf5c34f9f96448a62e13b5072e1d380455108e1ef5257c54d426546e2108ad` | Shared phosphorus accounting. Revisions 2 and 3 use the same filenames. [Release notes](../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md) |
| 2026-11-21 | `wepp_261121`, `wepp_261121_hill` | WEPP-Forest default-branch source `d53f84e4e552bb5a97561ae26e6d7e0c8b971e3a` | watershed `9a7716f4aea9f1ca0555cedeb4f3b5ef6327d5ae4fae96607019a3c2c93fa495`; hillslope `f9f9a9e11ea8b60c082e43eff0f315d345f68f3f89ca0d1883c9109a89a39e36` | Linux watershed capacity is 50,000 hillslopes, 25,000 channels and 75,025 combined elements. Both watershed plant-type arrays allow 25,000 slots. The input reader was tested at capacity and with an excess channel. Ten matched-pair watershed cases produced byte-identical outputs to 261118. Available through explicit WEPP Exec selection. [ADR-0155](adrs/ADR-0155-wepp-linux-watershed-capacity.md). |
| 2026-11-19 | `wepp_261118`, `wepp_261118_hill` | verified on the WEPP-Forest default branch at `464a5e5e15e1fbcdd4e8232260ecf79ad2645200` | watershed `bd421e39dfe742ed500c69596ef91a6232254587001ec49b09b2ec0ca5ec9f32`; hillslope `9843f250b25f2f2dab342d2418cd9d5b5b43d9e685b6db1216031c1a0958fa81` | 23 input horizons with ten calculation layers. The five presets formerly defaulting to `wepp_261029` now default to this pair. Matching sidecars bind capacity to the pair. Legacy controls preserve output bytes. [Scope and gates](work-packages/20261118_soil_input_capacity_23/package.md), [ADR-0150](adrs/ADR-0150-native-soil-input-capacity.md), [WEPP-Forest Change Log](../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/change-log.md). Vendored on the WEPPpy task branch. |
| 2026-11-03 | `wepp_261029`, `wepp_261029_hill`, artifact revision 7 | default-branch source `e0abe0581` | watershed `4a9da3980d1a9249e566626c01de920de7dba5088ec25324dc1c6dd6eff8c825`; hillslope `210d48da09ff60707ba2404dd32af1f0a74e95437d2cb900c5408121141a1936` | Faithful specialized 9005/RAP reference port under ADR-0134; prior FC/HK and PMET behavior retained. Native 1750 tests, 31 watchlist, exact ordinary controls/observer parity and complete 72-hill configured workflow pass. Inherited graphics disturbance-age overflow and scientific limitations remain disclosed. [Report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261029/wepp_261029_release-notes-r7.pdf) and [manifest](/weppcloud/static/reports/wepp/release-notes/wepp_261029/publication-manifest-r7.json). No deployment/default switch/Windows release/Rust promotion. |
| 2026-11-02 | `wepp_261029`, `wepp_261029_hill`, artifact revision 6 | default-branch source `b581352b6` | watershed `611a145b02955d1e71d6dfadb3a0810c09b5ad883bd375093f7f5f27131f248a`; hillslope `ef8a23f494b595fba48208c196b3f673f6834feea90d3a024179c7028eecea31` | Bounded FC/HK layer/OFE ownership correction; existing PMET capacities/indexing verified. Native 1416 tests plus four guarded-HK cases, 31 watchlist, exact observer/control parity, 48 PMET crop-year mappings, installed runner pair and 72-hill copied-project report readback pass. Specialized9005/revegetation/RAP readers remain unsupported; scientific limits remain explicit. [Report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261029/wepp_261029_release-notes-r6.pdf) and [manifest](/weppcloud/static/reports/wepp/release-notes/wepp_261029/publication-manifest-r6.json). No deployment/default switch/Windows release. |
| 2026-11-02 | `wepp_261029`, `wepp_261029_hill`, artifact revision 5 | default-branch source `d2e14d96af5942409c9a315dc8594fcc164a702a` | watershed `d81ade664de4b3af080b79192df29cb63b5d6ae210ea2a2fe1ba1c6593e19897`; hillslope `a031713759b3bed0412a9a2b7413d1fbabe9869f66d7611d7c4684042589a933` | Local known-defect artifact with bounded validation: conservative interception allocation, explicit snow exhaustion, donor-limited freeze restoration and readable soil-water output. **Unrestricted heterogeneous-use readiness HOLD:** S01 confirms cross-OFE FC/HK ownership defects under both retention policies; no repair or broader safe-use class is established. Package closure remains blocked. Roads parameterization still fails 744/840; thermal/field/full-budget validity is not claimed. [Report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261029/wepp_261029_release-notes-r5.pdf) and [manifest](/weppcloud/static/reports/wepp/release-notes/wepp_261029/publication-manifest-r5.json). No deployment, default switch or new Windows support. |
| 2026-10-31 | `wepp_261029`, `wepp_261029_hill`, artifact revision 4 | default-branch source `b01a739957bef5aacf35b4a89bc13eddc9d94804` | watershed `2a3f9f2b9efd202365c6ef27222bc9f4836918bd16e865c1e3cd54b14c297b48`; hillslope `9ef6b62677407a66255a2b95becc9f350c87ef8e4cf67ab4e543ddb89ed4a010` | Bounded deposition search, complete erosion support, stiff integration, consistent capacity/load boundaries and rounded PARAM sign repair. Earlier strict fraction and terminal-capacity limitations remain documented. Owner-authorized undeployed same-name replacement; Roads magnitude remains unmet. [Issued report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261029/wepp_261029_release-notes-r4.pdf) and [publication manifest](/weppcloud/static/reports/wepp/release-notes/wepp_261029/publication-manifest-r4.json). Historical evidence; no deployment or default switch. |
| 2026-10-31 | `wepp_261029`, `wepp_261029_hill`, artifact revision 3 | default-branch source `6112b68bce0e21a77f510bde5c24af067a47a647` | watershed `1d07f5e47692a543e653f449feea23cf298093a9fd664d7a01a1b71dc5e01531`; hillslope `568edf8130c33e1d81dc045344cddbfb7106496ef4bda62dfe734d5e1b73b66d` | Equivalent-plane/source ownership, runoff and sediment-interface repairs with bounded event evidence. Signed exchanges and global physical closure remain open. Owner-authorized undeployed same-name replacement; Roads magnitude remains unmet. [Issued report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261029/wepp_261029_release-notes-r3.pdf) and [publication manifest](/weppcloud/static/reports/wepp/release-notes/wepp_261029/publication-manifest-r3.json). Historical evidence; no deployment or default switch. |
| 2026-10-30 | `wepp_261029`, `wepp_261029_hill`, artifact revision 2 | default-branch source `ba9f2ad91b5165d5cd2954bd64b5df608798541e` | watershed `819b91721f67c4a86a5ecea14c5beb840e9a705025da2a2cedf2b97a5e067715`; hillslope `21d8480041d2efed942abb8471271ce1a11c5f72190d45c0c42dbe0028c019ed` | Owner-authorized reissue of undeployed original. Repairs current-event sediment state, equivalent melt support, storage accumulation, deposition, channel source/support and shared Yalin precision; retains prior repairs and portability. Native 1,059 tests, 840 Roads physical cases, 99 Disturbed tests and 18 watchlist cases pass. Independent Cedar review accepts bounded repairs with zero negative/nonfinite class transfers and exact observation parity; outlet sediment increases 187.456% versus original from recovered transport. Roads magnitude remains unmet. Regenerate every contributing output with the matched pair. [Reissue gates](work-packages/20261030_wepp_261029_rerelease/package.md), [illustrated report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261029/wepp_261029_release-notes-r2.pdf). No default switch or deployment. |
| 2026-10-30 | `wepp_261029`, `wepp_261029_hill`, original edition (superseded before deployment) | default-branch source `631aed1d1c89ed8fa76c5dc3f2e4258a8f199504` | watershed `53628775e0e97d03f3f8c12e0d99b0f25842efa429d3ce869bf37ee382974461`; hillslope `080adc9b7b4065f5cba2c2b290369121ea76c042693b74b616ff651117457cd4` | Retains local inputs, proportional source-time return partition, updated-stock ET and root integral; compact overflow-only PeakRO printing preserves fixed widths. Retains portability. Independent AI scientific/implementation reviews accepted; 663 native tests, 13 watchlist cases, 99 Disturbed tests and 96/96 Roads development cases pass. Fresh Cedar paired replay passes with event-level differences disclosed. Regenerate all contributing outputs with the matched pair. [Release gates](work-packages/20261030_wepp_261029_release/package.md), [decision](adrs/ADR-0112-native-negative-balance-local-inputs.md), [illustrated report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261029/wepp_261029_release-notes-r1.pdf). No default switch or deployment. |
| 2026-10-26 | `wepp_261026`, `wepp_261026_hill` | default-branch source `b73e93b19a724d1991d341d38a18d11e742231bd` | watershed `a6351d371030f702be5eb0d727d8e7181eeb9d60e9ddf6ce05d9616e5d759d48`; hillslope `0955134900c63378d7990a1c36a477dd9056e4c7db8de7528a9b486192f6976d` | Late hourly return-only SRC3 metadata; preserves midnight effective support and physical hillslope peaks. Inherits 261021 revision-2 repairs. Native 534 tests and 12 watchlist cases pass. Regenerate all contributing outputs with the matched pair. [Release gates](work-packages/20261026_wepp_261026_release/package.md), [decision](adrs/ADR-0107-late-return-source-effective-support.md). No default switch or deployment. |
| 2026-10-21 | `wepp_261021`, `wepp_261021_hill`, artifact revision 2 | default-branch source `d354e3c998f81955f9d9e5ca7d01ca56e1a9f04b` | watershed `e2c83b1a691fad3ffe29acf1588dadbecfeec9b027391df8b7fddcf4908d2971`; hillslope `81591bf0301604aa25002d641e3c8e5d22e15c747b179f1613e7c329233f4965` | Authorized same-name reissue of the undeployed edition below. Adds groundwater/hourly allocation, channel source, retained state/reference, publication and working-flux repairs; preserves Gregorian fixes and ASCII PASS v3. Regenerate all hillslope and watershed outputs with the matched pair. MC storage authority is unchanged; signed exchange/clipping remain open. Exact code equivalence to the Cedar-tested candidate. [Reissue gates](work-packages/20261021_wepp_261021_rerelease/package.md) and [approved illustrated report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261021/wepp_261021_release-notes-r1.pdf). No default switch or deployment. |
| 2026-10-21 | `wepp_261021`, `wepp_261021_hill`, original edition (superseded) | default-branch Forest source `a87925df9ffe6ebb928e126395dd159d484285fa` | watershed `fe7a8d7b93deb2329536b9cc937b9f51a5c747b19fd3b95584347639046fa385`; hillslope `6e4ec397551175ffd71337eeea04f5b3150a544f247382c863956fb50d7e59d1` | Gregorian century-year execution and PASS/EBE date alignment; strict climate EOF and daily PASS validation. Retains 261010 ASCII PASS v3 and existing interchange. Native 232 tests and 12 watchlist cases pass; host/container smokes and post-vendor checks pass. Fresh 400-year replay has 146,097 aligned days. WEPPpy segmented coverage: 11,052 passed/122 skipped; test-order/browser-path limits retained in release evidence. Regenerate all contributing hillslope and watershed outputs with the paired release. No default switch or deployment. [Release evidence](work-packages/20261021_wepp_261021_release/package.md). |
| 2026-10-12 | 260803 and261010 paired sidecar refresh | Native default-branch metadata commit `917265bb5`; WEPPpy selection implementation `3c114719b` | Executable hashes unchanged; see [remint receipt](work-packages/20261012_wepp_executable_capabilities/artifacts/sidecar-remint.json) | Add explicit MOFE and single-input-reader capability flags. Preserve source/build provenance and PASS declarations. Native 30-case format/OFE matrix and live selected-release worker execution pass. [Validation](work-packages/20261012_wepp_executable_capabilities/artifacts/validation.md). |
| 2026-10-10 | `wepp_261010`, `wepp_261010_hill` | default-branch Forest source `7471bb5e981d14d0b8c1cdb88a16af305aed1b67`; existing paired v3 interchange unchanged | watershed `1dd1ca75cf53f9a0606cf5a598312d4e680e161df631156360d4a20dbcb6f17e`; hillslope `d8ea3a07a29ef1e754c5362bd7931cc3a93486d75faa32df5c5f2e821c22d698` | Promotes validated CHRQIN first-sample normalization fix, retaining hourly MIXPEAK, PASS v3 and channel-state continuation. Replaces never-deployed 261009; historical studies remain unchanged. Forest tests 163 pass; watchlist 12/12; candidate executable equivalence is exact excluding debug/build ID. Fresh 96-case release rankings pass. Detailed post-vendor evidence and limitations are recorded in the Topanga investigation's release handoff. No general default switch or production deployment. |
| 2026-10-09 | `wepp_261009`, `wepp_261009_hill` | default-branch model source `5a01758b7b998d54cccc47d7eea01847b04d866b`; paired wepppyo3 source `c3d8481d1c7dcaf59dceb37d9ea2e860b89f4307`, artifact commit `bd63094` | watershed `e1b1c244107216ca9edf4ccbaeb8d390e98440418d87beac2d5153b98191c7cc`; hillslope `37d8deaf7a4c78e83104db4d896db3ee10b77a5f5d3f3abe5ad718390e2cc228` | Hourly MIXPEAK, PASS v3 return-support assembly and channel-profile continuation, superseding the experimental 261007 patch bundle. Matching reader and Roads/AgFields composition are required. Forest tests 155 passed; watchlist 12/12; both vendored host/container smokes and provenance pass using committed fixtures. External fresh watershed studies are supplementary, not required gates. Broad WEPPpy sweep was interrupted after 2,375 passes; targeted workflows passed. No default switch or deployment; mutation and disturbed studies remain pre-deployment checks. |
| 2026-10-07 | `wepp_261007`, `wepp_261007_hill` | `wepp-forest` source commit `669ff4106a4158e49dc79e038026e4d63a489923`, recut and merged to default branch `wepp_260430_negmeltfix_comparator` by `7e49614c` | watershed `ad5ef3e31be7e6da2517567fb211fe350cb7ff0ea9320282368182cb6157127b`; hillslope `cba2927f489a324774180164f1b8065118fb3a1fa6b64737710b46b0f96036df` | Combined channel hydrograph volume repair and surface-return peak estimator release. Vendored sidecars: `7596787c0eafd75cec2c1287d3ac1b8c9ae21d3a696ff049947c851078e5a214` and `678242f7ab030f5b08e8be49945235dafbb95c8de8888db654141cbe24d6b60b`. Source-side evidence: focused tests 7/7, full pytest 92/92, source and release host smoke, hillslope watchlist 12/12, artifact policy, JSON/hash checks, `surpeak_` symbol checks, and system ELF interpreter checks. WEPPpy evidence: provenance, host smoke, and runner/output regressions passed. |

## Withdrawn Releases

- `wepp_261009` and `wepp_261009_hill`, including their sidecars, were
  replaced by `wepp_261010` on 2026-10-10 at Roger's explicit request.
  They were never deployed. No silent alias or production migration is added;
  local projects selecting 261009 must select 261010 and regenerate matching
  hillslope passes. Historical provenance and the release-log row are retained.
- `wepp_261007` and `wepp_261007_hill`, including their provenance sidecars,
  were removed from the WEPPpy vendor set on 2026-10-09 at operator request.
  The release had not been deployed to wepp.cloud, so direct removal requires
  no production migration. Existing binary defaults remain unchanged; the
  release log and completed study artifacts are retained as historical evidence.
- `wepp_260727` and `wepp_260727_hill` were removed from the WEPPpy vendor set
  on 2026-08-05. Their sidecars select the HBP pass family exclusively, so the
  generated `H*.hbp` files cannot participate in workflows that merge them with
  legacy flat-file `H*.pass.dat` inputs, including AgFields integrated-watershed
  assembly when another required source remains legacy-pass.
- Do not mix pass families or silently substitute another executable. A project
  that persisted `wepp_260727` must explicitly select an installed compatible
  binary and regenerate the dependent hillslope/pass artifacts before watershed
  integration.

## CLIGEN Rust installation

[CLIGEN-01](schemas/cligen-executable-selection-contract.md) requires the pinned installation below. Import the published Linux x86-64 v6.0.0 ZIP offline.
Verify the pinned archive, final executable and final JSON digests. Keep
license and notices with the program in a protected installation. Verify
version, generator role and capabilities before activation. Reject symlinks,
tampering or worker-writable installations. Never fetch at runtime or
substitute a newer release. Preserve historical results on withdrawal.

### Install, qualify and retire

The tracked distribution lives in
`wepppy/climates/cligen/bin/cligen-rs-6.0.0/`. The owned Rust generator
adds no Python dependency. Preserve the entire Apache-2.0 distribution,
including its notices, third-party license material, citation, credits
and source instructions. Only the generator runs in WEPPpy.
For a clean import into a checkout without this directory, run
`python3 tools/vendor_cligen_rs_release.py /path/to/published-linux.zip`.
It refuses replacement and checks the complete archive before extracting.
Compare the receipt with the
[release inventory](https://github.com/rogerlew/cligen-rs/blob/6041eee3f49e4175877747942e11339148afe9ca/release/records/v6.0.0.json).
Never replace a release in place or discard earlier identities.

The worker image copies the distribution into `/opt/cligen-rs-6.0.0/`.
With the actual service UID and mounts, run
`python -c 'from wepppy.climates.cligen.rust_release import verify_release; print(verify_release())'`.
Expect `/opt/cligen-rs-6.0.0/cligen`. Check every worker pool including batch.
Only explicit `development` and `test` deployment profiles use the checkout.
Never enable these profiles to get around a failed production check.

1. Use compatible readers and workers across the fleet before exposing
   the Builder inventory. Keep existing deployment flags and defaults.
   Builder creation requires the project reader and Builder writer.
   Preset creation with explicit selections requires the preset writer.
2. Check mount ownership and sharing with the normal run, Browse and
   archive identities. Attempts and receipts are private to their creator
   by default. Check free space for raw and prepared products and retries.
3. Rebuild assets and restart registry readers as part of ordinary
   deployment. Use [the qualification checklist](work-packages/20261223_cligen_rs_integration/artifacts/verification.md#deployment-boundary)
   before admitting traffic. Local tests do not authorize deployment.
4. On withdrawal, suspend affected creation and jobs. Keep project configs,
   manifests, attempts and accepted products intact. Restore compatible
   application and verified release together. Revalidate worker identity
   and resubmit from project state. Never use a reader that ignores pins.

### Source links in the upstream archive

The published ZIP places upstream Markdown files at the top level.
Its relative source links retain their original paths. Read the matching
[credits](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/CREDITS.md),
[software management](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/docs/software-management.md)
and [distribution guide](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/release/source-distribution.md)
in the tagged source tree to follow those links. Preserve the archive
members byte for byte when importing the release.
