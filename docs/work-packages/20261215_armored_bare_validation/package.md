# Armored Bare classification and Soils control

Completed locally on 15 December 2026 at 18:14 UTC.

**Recommendation — keep automatic assignment off by default.** The Blackwood unit 1652136 passes a stronger check that also admits eight overlooked units. The current soil-data-access API lacks fields needed to apply that check reliably. A user should be able to opt in under **Soils → Advanced options** when Disturbed is enabled, and a configuration should be able to set the initial choice. The [proposed control contract](../../ui-docs/contracts/armored-bare.md) specifies behavior. No switch, model parameter, soil service or project has been changed.

This work package validates the [earlier feasibility screen](../20261215_armored_bare/package.md) for Disturbed users, soil-data-access maintainers and model developers. It covers live data, survey disagreements and base-soil compatibility. Security impact is none for this read-only study. No dedicated security review is required. The complexity budget permits existing tools, bounded HTTP requests and scratch builds. See the [tracker](tracker.md) and [contract decision](artifacts/20261215_contract_decision.md).

## Decision for Blackwood

The national source and live component data agree on Rock outcrop, volcanic (1652136). Component 28362193 has 90% representative share. It is the only major component, with Barren land / Rock cover, R and BR at 0 cm and a lithic restriction at 0 cm. The generated base soil selected that component. The 25% Melody and 40% Ellispeak rock complexes remain excluded. The prior raster audit found 296 bare, 245 forest and 68 shrub cells in the volcanic unit. Only H547 had a majority of cells meeting both spatial conditions. Keep H334, H535, H550 and H556 for site review. The survey evidence cannot locate individual components within a map unit.

The proposed **Soils** setting uses `[soils] armored_bare_enabled`. Explicit run choices win over config defaults. Missing config and legacy project values default off. Preserve vegetation, treatments and edits in either state. Review [Default, saved preference and effective state](../../ui-docs/contracts/armored-bare.md#default-saved-preference-and-effective-state) and [Assignment boundary](../../ui-docs/contracts/armored-bare.md#assignment-boundary) for omission, rebuild and reversal behavior.

## What the live service verified

On 15 December 2026 the development mirror served `forest-us-ssurgo-20261001-statsgo2-20161013-v1` under `wepppy-json-v1`. The [observed revision and source manifest](artifacts/metadata.json) matched the [profile pass](artifacts/profile_metadata.json). The [SHA-256 of the local GeoPackage](artifacts/source.sha256) matched the service manifest. WEPPpy ran at 2df8d289ac266d9ada1ab1c3c1f34aa3dff24f37, with soil-data-access contract files at 7626a9a11e67bd94ecb81c6fdee92150e231c618. The server reported revision 3b339c4a0cf44124e3a8d7f2b3a65abf7e925121. The host has Intel Xeon E5-2697 v2 CPUs. This was a functional comparison against the October 2026 national SSURGO GeoPackage. It makes no claim about performance, other releases or live USDA service equivalence.

- All **331,762 map units** passed through the actual WEPPpy component helper and JSON client in [415 requests](artifacts/requests.csv). Against the local source, the 1,204,944 parsed component records had **zero differences** in MUKEY, COKEY, component name, representative percentage and aggregate map name. This is a field comparison after WEPPpy extraction. It does not certify raw ordering or unused fields.
- The [profile pass](artifacts/profile_requests.csv) covered 5,608 components in 1,878 units, including all positive candidates and comparison groups. WEPPpy returned 10,564 horizons, 3,586 surface texture records and 3,044 restriction kinds. The service exposes no component kind, major flag, map-unit kind, earth cover codes, representative texture indicator or restriction depth through these queries. The client keeps the first texture per horizon and first restriction per component.
- Independently, [full-source SQL](artifacts/audit.sql) aggregated horizon and restriction rows before summing percentages. [Live projection SQL](artifacts/compare.sql) used the client-returned values. [Checks](artifacts/checks.csv), [metrics](artifacts/metrics.csv), [case membership](artifacts/cases.csv) and [named counterexamples](artifacts/examples.csv) retain the denominators and decisions. The scripts verify the sorted requested key sets against batch hashes.

## Misses and false alarms

The reference is the earlier **172-unit survey screen**, reproduced before assessing alternatives. It requires distinct component IDs, bounded shares totaling 100, a consociation with exactly one major component, more than 50% exact Rock outcrop of kind Miscellaneous area, a map name equal to Rock outcrop or beginning with Rock outcrop followed by a comma, and surface evidence on the major rock component. That evidence is an R horizon at 0 cm, representative BR texture at 0 cm or a lithic restriction at 0 cm. Normalization trims and ignores case for names.

| Screen | Selected | Shared with 172 | Additional | Missed vs 172 | Cover conflicts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original full-source rule | 172 | 172 | 0 | 0 | 4 |
| API majority component and anchored map name | 317 | 172 | 145 | 0 | 5 |
| API plus majority with surface R or first BR | 124 | 117 | 7 | 55 | 3 |
| API also accepting lithic restriction at unknown depth | 181 | 172 | 9 | 0 | 4 |
| API surface check with mixed and disturbed names excluded | 117 | 117 | 0 | 55 | 3 |
| Full source without name anchor, screening extraction sites | 193 | 172 | 21 | 0 | 6 |
| Full source requiring same-component rock cover and bedrock | 60 | 52 | 8 | 120 | 0 |

“Additional” and “missed” measure disagreement with the original rule. They are **not field error rates**. The metrics count cover support and conflict independently of the name and consociation tests, using more than 50% Barren land / Rock or more than 50% contrasting vegetation, crop or water cover, respectively. The API surface screen with name exclusions retains 68% of the original list. All 55 lost units depended on restriction depth alone. The exclusions were explored on these same records. Zero additional matches does not demonstrate transferability.

### Likely misses

- **Alternative names.** Of 24 otherwise qualifying units rejected by the name anchor, three were quarry units. Eight others also had positive Barren land / Rock evidence on the qualifying component. They are 376377, 423342, 425551, 426367, 426555, 464212, 696629 and 2370782. Examples include Wisconsin Rock land and California Basic igneous rock land. Seven generated soils from the rock component. Keep additional aliases such as Basalt rock outcrop (71296) visible for review where cover evidence is missing.
- **Missing evidence.** Of 301 strict units with anchored names, 129 failed the surface test. In 125, more than half the unit had no horizon starting at zero. Unit 54128 has 85% rock and matching cover but no usable base soil. Missing observations should be reported separately from negative evidence.
- **Incomplete shares.** Another 172 rock-majority units have totals of 75–95%. Of these, 137 also have majority surface evidence. Granitic outcrop 464673 has 90% reported rock, a total of 90% and lithic bedrock at zero. Flag for review without renormalization. This unit is outside the prior Blackwood hillslope-cell footprint.

### Likely false alarms

- **Vegetation.** The [NRCS earth cover fields](https://www.nrcs.usda.gov/sites/default/files/2022-08/SSURGO-Metadata-Table-Column-Descriptions-Report.pdf#page=36) were withheld from the earlier rule. Of the 172, 52 have majority Barren land / Rock, 110 lack majority cover information, six are barren without Rock detail or with Other barren, and **four have majority shrub cover** (80854, 81806, 82662 and 1406248). These four are conflicts with a bare-land assignment. They may genuinely contain bedrock. Keep vegetation and send conflicting sources to review.
- **Mixed units.** The simple API rule admits 14 non-consociations. Seven complexes still pass the surface check, including 59735 at 75% rock. The current soil builder even selects the rock component there. That cannot establish a homogeneous footprint.
- **Quarries and mines.** Removing the name anchor alone admits 417993, 446072 and 2586481 despite their quarry names. The simple API rule admits phosphate strip mine 465510. A name exclusion is useful for review but cannot establish natural origin.
- **Buried rock.** Substituting restriction kind for depth adds 295681 and 355784 with lithic depths of 13 cm and 2 cm. The latter has a Cr surface horizon. Never equate a restriction somewhere in a profile with exposed bedrock.

## Stronger candidate test

For evaluation, keep complete percentages, a single-major consociation and explicit extraction exclusions. Drop dependence on the exact map name prefix. Require **the same majority component** to be Rock outcrop of kind Miscellaneous area, have Barren land / Rock cover and meet the surface evidence test. Preserve other names and incomplete, contradictory or missing records in a review group. The audit's text exclusions are heuristics. Check actual land use independently.

Of 119 strict units with matching cover and no flagged extraction name, 52 passed the earlier test. Of the other 67, eight have supporting bedrock evidence under alternative names and 59 lack the required combination. The revised test selects 60. Its zero cover conflicts follow from its definition. It deliberately sacrifices coverage where observations are absent. The 60 and the 51 build-compatible subset are research cohorts, not permanent allowlists. Classifier thresholds, management values and automatic assignment remain unapproved.

The existing API is adequate for screening. Full qualification would require the missing fields from a consistent source through a reviewed query and cache contract, or independently verified release-bound evidence. Never silently downgrade to the API proxy, substitute unknown depth or merge records across suppliers. A field check of exposed rock, erodible fines and vegetation stratified across positives, exclusions and ambiguous cases is still needed to estimate real assignment error.

## Base-soil check

[Paired builds](artifacts/builds.csv) exercised SurgoSoilCollection with a fresh cache and then the same cache without new synchronization. The 345 strict units plus controls 1652062, 1652105, 464673 and 59735 used initial saturation 0.75, ksflag off, standard horizon defaults and version 7778. Each record reports the selected COKEY, its percentage, missing-soil reason where applicable, and the hashes of both files. All 349 statuses and selected components agreed. All 211 valid file pairs had identical bytes after excluding just the Build Date line. Each artifact's original hash was checked against its provenance sidecar.

| Cohort | Tested | Qualifying rock selected | Another component | No valid soil |
| --- | ---: | ---: | ---: | ---: |
| Prior rule | 172 | 137 | 4 | 31 |
| API surface with name exclusions | 117 | 102 | 1 | 14 |
| Same-component evidence | 60 | 51 | 2 | 7 |

These groups overlap. For example, the builder selected **1% Arcadian** for 800728 despite a 98% rock share. The two mismatches in the stronger group were 426555 (7% Plainbo) and 2911778 (4% Lunada). The latter passed the original screen too. Require the selected COKEY to match the qualifying rock component. A successful file for the same MUKEY is insufficient.

One more reason to require component identity appeared outside the original screen. MUKEY 507881 has 85% Rock outcrop, but the builder emitted the default water soil with no selected COKEY. It is recorded as other in builds.csv. No such fallback qualifies.

Across all 349, 137 invalid cases lacked a usable major component. One additional worker failure occurred for 353237, outside both the prior and stronger screens. Rosetta rejected 66.8% sand with 55% clay because the derived silt was negative. That rejection is retained as a distinct failure. The study did not change the builder. Blackwood's 1652136 base file still uses a sandy loam approximation with estimated properties. Passing the component test does not validate those parameters.

No Disturbed remap, prepared WEPP inputs, production queue, hydrologic replay or UI behavior is claimed in this package. The study stops at stand-alone base soils and a written contract.

## Reproduction

From the study worktree on the development host, use the pinned local GeoPackage and the existing running soil-api container. The commands use ordinary read-only service requests and a fresh writable scratch directory on /workdir. They do not import data or modify a project. The component sweep uses sequential batches of up to 800 keys. Run each step once per scratch directory. Retain failed output and use a new directory for a complete retry.

```bash
set -euo pipefail
a=docs/work-packages/20261215_armored_bare_validation/artifacts
(cd /workdir/soil-data-access/data/national/extracted && sha256sum -c "$OLDPWD/$a/source.sha256")
py=/workdir/wepppy/.venv/bin/python
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 TMPDIR=/workdir
work=$(mktemp -d /workdir/armored-validation.XXXXXXXX)
ip=$(docker inspect -f '{{(index .NetworkSettings.Networks "wepppy-net").IPAddress}}' docker-soil-api-1)
url="http://${ip}:8080/Tabular/post.rest"
"$py" "$a/collect.py" "$work" "$url"
"$py" "$a/survey.py" "$work" "$url"
"$py" "$a/analyze.py" "$work"
"$py" "$a/profiles.py" "$work" "$url"
"$py" "$a/report.py" "$work"
"$py" "$a/build.py" "$work" "$url" 2>"$work/cold.log"
"$py" "$a/build.py" "$work" "$url" warm 2>"$work/warm.log"
"$py" "$a/verify_builds.py" "$work"
for f in checks metrics cases examples; do diff -u "$a/$f.csv" "$work/$f.csv"; done
```

Expect the totals above. Audit request timestamps and hashes within each run. Raw response order can differ, and file hashes include timestamps. Compare selected keys and statuses across runs. The analysis scripts use assertions and require normal Python execution. See [execution plan](prompts/completed/validation.md) for scope and decision history.
