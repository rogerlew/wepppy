# Jim F. WEPP 2023 Diff Audit

> Audit of source content present in `/workdir/jimf-wepp-2023` that is absent,
> missing by exact filename, or materially divergent in `/workdir/wepp-forest/src`.

## Scope

This audit compares Jim's SVN working copy at `/workdir/jimf-wepp-2023` against
the current `/workdir/wepp-forest/src` working tree on 2026-05-03.

The comparison normalizes CRLF line endings in Jim's checkout before comparing
content. Without that normalization, nearly every file appears different only
because Jim's SVN copy uses CRLF and `wepp-forest` uses LF.

Important local state:

- Jim source root: `/workdir/jimf-wepp-2023`
- Forest source root: `/workdir/wepp-forest/src`
- Jim SVN checkout URL:
  `http://oakville.nserl.purdue.edu/svn/weppnrcs/fortran/wepp/trunk`
- Jim working copy revision: `r1375`
- Latest current-file last-changed revision in Jim's checkout: `r1353`
- Latest current-file last-changed file in Jim's checkout: `inidat.for`
- The upstream SVN server timed out during earlier inspection, so this audit uses
  local `.svn/wc.db` metadata and local file content.
- `/workdir/wepp-forest` had unrelated dirty source, binary, and ablation-doc
  changes before this audit. Those files were not modified by this audit, but
  the comparison is against the current working tree content.

## Method

Source files considered:

- Jim: top-level `*.for`, `*.inc`, `makefile`, and `tolower`
- Forest: `src/*.for`, `src/*.inc`, `src/*.f90`, `src/makefile`, and `src/tolower`
- Build outputs, binaries, object files, and `AGENTS.md` were excluded.

Comparison facts after CRLF normalization:

| Metric | Count |
| --- | ---: |
| Jim source files considered | 476 |
| Forest exact-name `.for`/`.inc`/`makefile`/`tolower` files considered | 469 |
| Forest source files including `.f90` clean-room replacements | 474 |
| Exact-name common source files | 463 |
| Exact-name common files with normalized content differences | 126 |
| Exact-name common files matching after normalization | 337 |
| Jim exact-name-only files | 13 |
| Forest exact-name-only `.for`/`.inc`/`makefile`/`tolower` files | 6 |
| Jim files with SVN last-changed revision after the 2017 `r13` import | 57 |

Direction convention in this document:

- "Jim-only" means content found in `/workdir/jimf-wepp-2023`.
- "Forest" means content found in `/workdir/wepp-forest/src`.
- Diff statistics, where mentioned, are from `diff -u forest Jim` after CRLF
  normalization, so added lines are Jim-side lines and deleted lines are
  Forest-side lines.

## Executive Findings

Jim's post-import history is not a small patch stack. It is a coordinated NRCS
variant touching management parsing, crop growth, residue pools, SCI reporting,
CO2 response, contour handling, channel erodibility, rainfall breakpoints, and
capacity constants.

The most important feature groups in Jim that are not present as-is in Forest
are:

1. NRCS management-file extensions gated mostly by `manver .ge. 2016.3`.
2. Cutting/grazing/residue management options beyond Forest's current schema.
3. Released cover-crop canopy cover (`rcc`) initialization and senescence logic.
4. SCI organic-matter subfactor accumulation and report output.
5. Optional CO2 crop-growth and evapotranspiration response via `wepp-co2.txt`.
6. Contour/ridge interval handling and contour failure logic.
7. Channel erosion using temporally adjusted daily rill erodibility (`dailykr`).
8. Larger crop/tillage/grazing/rainfall breakpoint capacities.

Do not port Jim's tree wholesale into Forest. Forest has later project-specific
changes that Jim does not have, including clean-room `.f90` Numerical Recipes
replacements, output-field widening, 9002/9003 soil parsing, `wepp_observe`
instrumentation, numerical-stability work, and hill-focused capacity controls.
Porting needs feature-by-feature reconciliation.

## Divergence Timeline and Interpretation

There is no single clean fork commit visible from the available local evidence.
The two trees appear to have diverged through source drops and institutional
working copies before either side has a complete public history. The safest
interpretation is that Jim and Forest are sibling variants that share an older
WEPP watershed/frost/channel baseline, then accumulated different product
requirements.

The earliest strong Jim-side divergence marker is March 21, 2016. Jim contains
repeated `A. Srivastava 3/21/2016` comments and `manver .ge. 2016.3` gates for
NRCS contouring and management behavior in `contin.for`, `input.for`,
`soil.for`, `tfail.for`, `xinflo.for`, `cnew.inc`, and `ccntour.inc`. The date
alone is not unique to Jim because Forest still has some March 2016
channel/shear-stress comments, but the `manver >= 2016.3` NRCS management and
contour feature line is Jim-only in the current trees. A local Forest
`git log -S'2016.3' -- src` search found no history containing that marker.

Jim's SVN metadata then shows a repository visibility point rather than the
true origin of the code: `r13` on 2017-02-21 imported 419 current source files,
including some files that already contain 2016-dated NRCS work. Jim's recorded
post-import source history starts the next day at `r29` on 2017-02-22 and runs
through `r1353` on 2023-01-17. Those post-import changes continue the NRCS
line: released-cover-crop state, SCI output, residue-operation variants,
CO2 response, contour/ridge behavior, daily channel erodibility, and larger
management/rainfall capacities.

The earliest strong Forest-side divergence marker found in the source is the
banner `PHOSPHORUS AND BASEFLOW - JULY 19, 2018` in `main.for`, along with
Forest-only `gwcoeff.txt` linear-reservoir baseflow/deep-seepage logic and
phosphorus routing state in `main.for` and `cchrt1.inc`. Forest git starts later
on 2020-08-25, but that first tracked source drop already contains the
phosphorus/baseflow line and lacks Jim's `manver >= 2016.3` NRCS feature line.
Forest then continues along a WEPPcloud/forest operations path: 9002/9003 soil
formats, wider watershed outputs, `wepp_hill`, clean-room `.f90` replacements,
runtime observability, qcap diagnostics, and numerical hardening.

Practical conclusion: the divergence likely began before Jim's 2017 SVN import
and before Forest's 2020 git history. The best current marker for the Jim/NRCS
branch is 2016-03-21; the best current marker for the Forest branch is
2018-07-19. Because both markers are embedded source-code dates rather than
shared repository commits, reconciliation should treat them as provenance
anchors, not as exact fork commits.

## Primary Historical Delta

These 57 files are the current files in Jim's checkout whose SVN last-changed
revision is after the 2017 `r13` baseline import. All 57 are either missing by
exact filename in Forest or are content-divergent after line-ending
normalization.

| File | Jim rev | Forest status | What Jim contains that Forest does not have as-is |
| --- | ---: | --- | --- |
| `ccrpvr3a.inc` | `r29` | Different | Adds `rcc(ntype)`, the released canopy-cover percent used by NRCS cover-crop initialization. |
| `cperen.inc` | `r41` | Different | Adds `cutht(mxcut,mxcrop,mxplan)` so cutting schedules can store cutting-height or percent-removal style data. |
| `cutgrz.for` | `r41` | Different | Extends cutting/grazing progression to `mgtopt=4` and adds annual cutting date/height advancement through `jdancut` and `ancutht`. |
| `ccrpvr1.inc` | `r164` | Different | Adds `allbiomass_sum`, `allerosion_sum`, `days_sum`, and `resur`, supporting SCI OM accumulation and residue resurfacing fractions. |
| `ctemp.inc` | `r213` | Different | Adds `scisand1` and `sciclay1`, top-layer sand/clay storage used by SCI reporting. |
| `scireport.for` | `r213` | Missing | New SCI OM report writer. It classifies texture from sand/clay, length-weights OFE biomass, computes adjusted Renner OM, and writes the SCI OM factor. |
| `pmxcrp.inc` | `r321` | Different | Raises `mxcrop` from Forest's `6` to Jim's `40`. |
| `pmxtil.inc` | `r321` | Different | Raises `mxtill` from Forest's `20` to Jim's `40`. |
| `pmxgrz.inc` | `r323` | Different | Raises `mxgraz` from Forest's `10` to Jim's `20`. |
| `cends4.inc` | `r845` | Different | Adds `rspace2(mxplan)`, used by NRCS contour/ridge-spacing logic. |
| `xinflo.for` | `r845` | Different | Switches contour checks from `conseq` to `contrs`, reads `riinit`/`manver`, and uses NRCS ridge interval logic including `rspace2`. |
| `ccrpvr2.inc` | `r852` | Different | Adds `newcf(ntype)` and `cfwt` for weighted residue cover factors. |
| `cdecvar.inc` | `r852` | Different | Adds weighted decomposition-rate state: `neworatea`, `neworater`, `orateawt`, `oraterwt`, `cntres`, and related flags. |
| `ccover.inc` | `r932` | Different | Adds `usinrc` and `usrilc` for fixed woody understory/interrill-rill cover contributions. |
| `tilage.for` | `r932` | Different | Preserves management parameters for NRCS versions, wires `cutht`, supports `mgtopt=4/5/6/7`, and reads percent-removal grazing variants. |
| `covcal.for` | `r1008` | Different | Uses weighted `newcf` for residue cover calculations and adds woody understory cover into ridge/rill cover. |
| `brkpt.for` | `r1017` | Different | Raises rainfall breakpoint scratch capacity to `pptcum(3000)`. Forest currently has `1500`. |
| `cdiss12.inc` | `r1017` | Different | Raises rainfall breakpoint arrays `intsty` and `timem` to `3000`. Forest currently has `1500`. |
| `pmxtim.inc` | `r1018` | Different | Raises `mxtime` to `3000`. Forest currently has `1500`. |
| `init1.for` | `r1092` | Different | Initializes perennial root depth differently after senescence, using canopy height relative to maximum height when `jdsene` is set. |
| `initgr.for` | `r1092` | Different | Initializes perennial/rangeland LAI from canopy cover after senescence rather than always deriving it from `vdmt`. |
| `initgrrcc.for` | `r1092` | Missing | New released-cover-crop initialization routine. It derives `vdmt`, canopy height, LAI, and `sumgdd` from `rcc`. |
| `watbal.for` | `r1092` | Different | Jim calls `evap(elevm,nowcrp)` and retains older soil/water-balance output formats. Forest has added observability, domain guards, and extra water-balance output fields that Jim lacks. |
| `watbal_hourly.for` | `r1092` | Different | Jim calls `evap(elevm,nowcrp)`, handles `solwpv=7778` lateral flow without `anisrt`, and lacks Forest's current observability/qcap/stability code. |
| `resup.for` | `r1098` | Different | Adds root-mass harvest-index support, weighted residue/decomposition factor shifting, submerged-residue preservation on residue addition, and same-day cover recalculation. |
| `ptgrp.for` | `r1188` | Different | Adds NRCS perennial/rangeland management behavior, `resup2` calls for some cut/graze cases, and `initgrrcc` for released cover crops. |
| `grow.for` | `r1201` | Different | Adds CO2 biomass adjustment, root-mass harvest-index handling, altered canopy/LAI/root-depth senescence behavior, and guards against negative senescence state. |
| `swu.for` | `r1201` | Different | Small hydrology divergence around soil water use; exact behavior needs targeted review before porting because both trees have only a small diff. |
| `stmtim.for` | `r1219` | Different | Small storm-timing divergence; appears tied to rainfall/time handling and should be reviewed with `brkpt.for` and `cdiss12.inc`. |
| `resup2.for` | `r1268` | Missing | New alternate residue updater used by Jim's cutting/grazing code. It accepts yield `pyld` and handles cutting residue additions, root-mass harvests, and residue-pool shifting. |
| `ccrpprm.inc` | `r1272` | Different | Adds `jdsene`, `ancutht`, `frfmove`, and `frsmove` to crop-management state. |
| `cinpop.inc` | `r1272` | Different | Adds flat and standing residue-removal fractions `frfmov1` and `frsmov1` for NRCS residue management options 18/19. |
| `decomp.for` | `r1272` | Different | Major residue/decomposition rewrite: tracks multiple root pools, uses weighted decomposition rates and cover factors, supports NRCS residue operations, and applies resurfacing fractions. |
| `input.for` | `r1272` | Different | Wires management inputs into model state: ridge interval per tillage, resurfacing fractions, residue options 14-19, soil-thickness handling, SCI top-layer sand/clay, and older soil-format handling than Forest. |
| `frcfac.for` | `r1284` | Different | Changes rill friction cover calculations, including use of `rilcov` and altered aggregation of rock/residue/basal/roughness terms. |
| `sedout.for` | `r1285` | Different | Calls `scireport`, changes contour runoff scaling behavior, and writes contour-related offsite effect messages/details. |
| `contin.for` | `r1286` | Different | Adds `sciomeradd()` accumulation, NRCS contour toggles, daily cutting/grazing integration, and crop-yield calibration output. |
| `cseddet.inc` | `r1287` | Different | Sediment-detail common-block divergence; Jim side supports contour/interrill detail used by later sediment output changes. |
| `outfil.for` | `r1288` | Different | Adds or preserves output-file handling for crop yield, soil properties, water balance, and contour/plant-residue outputs relative to Forest. |
| `sedseg.for` | `r1289` | Different | Changes contour failure messaging and segment sediment output messaging for NRCS contour behavior. |
| `cchkr.inc` | `r1304` | Missing | New common block `dailykr(mxplan)` for storing daily adjusted rill erodibility used by channel detachment capacity when `ch_run` is active. |
| `wshdrv.for` | `r1305` | Different | Adds NRCS contour handling in watershed flow and a channel sediment initialization fix to prevent carryover to following storms. |
| `cchvar.inc` | `r1306` | Different | Adds `ch_run`, a flag to switch channel erosion to temporal per-plane erodibility. |
| `soil.for` | `r1308` | Different | Adds ridge interval updates, NRCS contour enable/disable rules, daily adjusted `kr` storage in `dailykr`, and contour failure checks based on ridge state. |
| `crinpt1.inc` | `r1311` | Different | Adds `perremo`, `perremo3`, and `perremo5` arrays for percent-removal grazing/cutting management modes. |
| `cinpman1.inc` | `r1312` | Different | Adds management-input arrays for percent removal and cutting height: `perremo1`, `perremo2`, `perremo4`, and `cutht1`. |
| `chnrt.for` | `r1313` | Different | Changes channel critical shear behavior to use adjusted plane shear when `ch_run` is active; passes through revised channel routing calls. |
| `evap.for` | `r1315` | Different | Adds `nowcrp`, includes CO2 parameters, and applies optional CO2/VPD canopy-resistance adjustments when `co2run` is enabled. |
| `dcap.for` | `r1316` | Different | Uses `dailykr(ichan)` instead of static channel erodibility when `ch_run` is active for detachment and width-change calculations. |
| `ptgra.for` | `r1317` | Different | Large annual crop management rewrite for silage, herbicide/harvest interactions, cutting percent/height modes, `resup2`, and `initgrrcc`. |
| `yldopt.for` | `r1318` | Different | Passes `nowcrp` through `growop`, enabling crop-state-aware growth-option calculations. |
| `growop.for` | `r1319` | Different | Adds crop/OFE context and canopy-cover-based LAI behavior when senescence date state is set. |
| `chnero.for` | `r1331` | Different | Updates call signature to pass `year` into `chnrt`, aligning channel routing with Jim's channel-erodibility changes. |
| `wathour.inc` | `r1332` | Different | Jim uses 100x366 hourly arrays. Forest has a different hourly water state layout tied to newer local changes. |
| `main.for` | `r1333` | Different | Updates banner/output formatting and closes unit 66; Jim does not include Forest's current hill/output widening choices. |
| `infile.for` | `r1334` | Different | Major parser extension: crop yield calibration (`beinpcalib.txt`/`cropyld.txt`), root-mass harvest index via negative `hi`, released cover crop `rcc`, NRCS residue options 14-19, new cut/graze parsing via `getdat2`, and optional `wepp-co2.txt`. |
| `inidat.for` | `r1353` | Different | Sets version to `2023.017`, initializes SCI accumulators and contour flags, and resets added NRCS management state. |

## Jim Exact-Name-Only Files

These files exist by exact filename in Jim's checkout but not in
`/workdir/wepp-forest/src`.

| File | Jim rev | Interpretation |
| --- | ---: | --- |
| `cchkr.inc` | `r1304` | True missing Jim include. Required by Jim's `soil.for` and `dcap.for` daily-`kr` channel pathway. |
| `cco2.inc` | `r13` | True missing Jim include for optional CO2 response. Used by Jim's `infile.for`, `grow.for`, and `evap.for`. |
| `getdat2.for` | `r13` | True missing helper for reading a Julian date plus a real value, used by Jim's cut/graze management parser. |
| `readin2.for` | `r13` | True missing helper behind `getdat2`; reads an integer/real pair with bounds checking. |
| `initgrrcc.for` | `r1092` | True missing source unit for released-cover-crop initialization from `rcc`. |
| `resup2.for` | `r1268` | True missing alternate residue updater for cutting/grazing variants. |
| `sciomadd.for` | `r13` | True missing SCI accumulator. Jim's `contin.for` calls `sciomeradd()`. |
| `scireport.for` | `r213` | True missing SCI report writer. Jim's `sedout.for` calls `scireport`. |
| `imppol.for` | `r13` | Exact filename absent, but Forest has `imppol.f90`, a clean-room replacement. Do not reintroduce Jim's Numerical Recipes-derived implementation. |
| `imppow.for` | `r13` | Exact filename absent, but Forest has `imppow.f90`, a clean-room replacement. |
| `impris.for` | `r13` | Exact filename absent, but Forest has `impris.f90`, a clean-room replacement. |
| `impsvb.for` | `r13` | Exact filename absent, but Forest has `impsvb.f90`, a clean-room replacement. |
| `impsvd.for` | `r13` | Exact filename absent, but Forest has `impsvd.f90`, a clean-room replacement. |

## Forest-Only Sources Relevant to Reconciliation

Forest has source units or includes that Jim does not have by exact filename.
These are important because a Jim import could accidentally remove them.

| Forest file | Reconciliation note |
| --- | --- |
| `cvgpar.inc` | Forest soil/Van Genuchten parameter state; Jim's `input.for` lacks Forest's newer 9002/9003 parsing path. |
| `wepp_observe.for` | Forest observability hook used by current numerical stability/debugging work. Jim has no equivalent. |
| `pmxelm_hill.inc`, `pmxhil_hill.inc`, `pmxpln_hill.inc`, `pntype_hill.inc` | Forest hill-specific capacity includes. Jim uses larger watershed-oriented constants in the base include filenames. |
| `imppol.f90`, `imppow.f90`, `impris.f90`, `impsvb.f90`, `impsvd.f90` | Clean-room replacements for Numerical Recipes-derived impoundment fitting/SVD routines. These should remain authoritative in Forest. |

## Forest Features Not Present in Jim

This is the reverse inventory: features in current `/workdir/wepp-forest/src`
that are absent, older, or materially narrower in `/workdir/jimf-wepp-2023`.
Some are exact forest-only filenames; others are Forest-side behavior inside
shared filenames. These features should be preserved during any Jim feature port.

| Forest feature | Forest evidence | Jim status / difference | Reconciliation concern |
| --- | --- | --- | --- |
| Dual baseflow modes, including linear-reservoir groundwater and deep seepage | `main.for` reads optional `gwcoeff.txt`; `cchrt1.inc` defines `lr_bf`, `bfcoeff`, `dscoeff`, `bftharea`, groundwater storage, baseflow, and deep-seepage state; `contin.for`, `wshcqi.for`, and `watbalprint.for` route the linear-reservoir path. | Jim has the legacy Li unit-area baseflow path through `cbase`/`qBase`, but no `lr_bf`, `gwcoeff.txt`, `bfcoeff`, `dscoeff`, or `bftharea` symbols. | Both trees have baseflow, but only Forest has the newer `gwcoeff.txt` groundwater/baseflow/deep-seepage mode. Do not replace Forest's baseflow code with Jim's older single-mode implementation. |
| Phosphorus concentration routing and phosphorus output fields | `main.for` reads `srp`, `slfp`, `bfp`, and `scp`; `cchrt1.inc` defines phosphorus routing state; `wshdrv.for`, `wshcqi.for`, `wshchr.for`, `annchn.for`, `monchn.for`, `endchn.for`, `sedout.for`, and `wshrun.for` propagate dissolved and sediment-bound phosphorus. | Jim has no `p_flag`, `srp`, `slfp`, `bfp`, `scp`, `pvol*`, `tmppvol`, `bflwp*`, `hsrp`, or `hpp` pathway. | Any port touching channel, sediment, watershed, or output files must retain Forest's phosphorus mass and output contract. |
| Clean-room impoundment fitting and SVD routines | `imppol.f90`, `imppow.f90`, `impris.f90`, `impsvb.f90`, and `impsvd.f90` carry `SPDX-License-Identifier: CC0-1.0`, `Origin-Class: Numerical-Recipes-Replacement`, and `Clean-Room-Status: active`; `makefile` builds the `.f90` units. | Jim has exact-name `.for` implementations of these routines from the older baseline. | Forest's clean-room `.f90` units should remain authoritative; do not reintroduce Jim's Numerical Recipes-derived `.for` files. |
| Two-binary Forest build, including `wepp_hill` | `makefile` defines `PROGRAM=wepp`, `PROGRAM_HILL=wepp_hill`, separate watershed/hill object lists, `prepare_watershed_includes`, `prepare_hill_includes`, and `_hill` object rules. | Jim has a single-target source/build layout and no `wepp_hill` build graph. | Any makefile or include-capacity port must preserve the dual binary contract used by Forest and WEPPcloud. |
| Hill-specific include overlay and capacity split | Forest has `pmxelm_hill.inc`, `pmxhil_hill.inc`, `pmxpln_hill.inc`, `pntype_hill.inc`, plus `includes_hill/` and `includes_watershed/` generated include roots. | Jim has only the base include filenames and larger watershed-oriented values in several of them. | Capacity reconciliation is not a simple "take Jim's larger constants" change; Forest separates watershed and hill compilation contexts. |
| Forest-specific channel segment and slope capacities | `pmxcsg.inc` uses `mxcseg=101`; `pmxslp.inc` uses `mxslp=100`. | Jim has `mxcseg=21` and `mxslp=20`. | Jim increases other capacities, but Forest already has larger channel-segment and slope-point limits that must not be regressed. |
| Pinned and hardened Fortran build flags | `makefile` pins `/usr/bin/gfortran` when present, supports `ifx`, sets fixed/free-form flags, uses `-ffpe-trap=invalid,zero,overflow`, `-fbacktrace`, `-finit-local-zero`, and sequential `all_gfortran`/`all_ifx` targets. | Jim's makefile is older and does not contain the Forest compiler pinning, `.f90` rules, FPE trap setup, or dual compiler workflow. | Build modernization is part of Forest's runtime safety surface; do not downgrade it while importing source changes. |
| Opt-in runtime observability hooks | `wepp_observe.for` writes `wepp_observe.log` when `wepp_observe.on` is present and supports qcap-only/frost-scoped switches; Forest has many `wepp_observe(...)` call sites across water balance, routing, frost, snow, percolation, solver, and storm paths. | Jim has no `wepp_observe.for` and no `wepp_observe(...)` calls. | Forest's diagnostic hooks are used to investigate numerical and hydrologic behavior without changing normal outputs. |
| Hourly runoff capacity soft limiter and qcap diagnostics | `watbal_hourly.for` defines bounded qcap soft-limiter parameters, records pre/post runoff and qcap state, and writes optional `qcap_diagnostic.csv`. | Jim's `watbal_hourly.for` lacks the qcap soft-limiter state and diagnostic CSV pathway. | Directly replacing `watbal_hourly.for` with Jim's version would remove recent runoff anomaly mitigation and diagnostic evidence. |
| Guarded hydraulic-conductivity/log-domain calculations | Forest `watbal.for` and `watbal_hourly.for` observe `fc/ul` ratios and guard `alog10` domain failures before assigning `hk`. | Jim uses the older direct hydraulic-conductivity calculation and lacks Forest's `WB*_HK*` observability tags. | This is numerical hardening in a high-risk hydrology path and should be retained when reconciling Jim's evapotranspiration and water-balance edits. |
| 9002/9003 soil parsing with Van Genuchten, Ksat, and effective-conductivity state | `cvgpar.inc` defines Van Genuchten water-retention and hydraulic-conductivity state; `input.for` reads `ksatadj`, `ksatfac`, `ksatrec`, `burncode`, `lkeff`, and VG layer fields for `solwpv` 9002/9003. | Jim does not have `cvgpar.inc` and lacks Forest's newer 9002/9003 parser branches and symbols. | Jim's `input.for` is older in this area; porting management parsing must not erase Forest's WEPPcloud soil-format support. |
| Forest soil-layer preservation and top-layer hydraulic handling | Forest `input.for` adjusts soil-layer handling for newer soil formats, including additional layer handling and top-layer Ksat behavior. | Jim's `input.for` carries NRCS management/SCI additions but not the same 9002/9003 soil-layer behavior. | `input.for` is a major merge hotspot because each tree owns different, user-visible parser behavior. |
| Expanded water-balance and soil-storage outputs | `watbal.for`, `watbal_hourly.for`, and `watbalprint.for` compute and output `sat_frac`, total soil moisture fraction, profile depth, porosity storage, field-capacity storage, wilting-point storage, and `lcwbflg`-controlled channel/OFE water balance rows. | Jim retains older water-balance output formats and has no matching `lcwbflg`, profile-storage, or qcap-output symbols. | Output consumers may depend on Forest's extra fields; reconcile schemas before changing water-balance print formats. |
| Wider watershed/channel output and pass-file formatting | `annchn.for`, `monchn.for`, `endchn.for`, `wshchr.for`, `wshcqi.for`, `wshinp.for`, and `wshpas.for` contain Forest-side channel, hillslope, and pass-file formatting changes. | Jim's corresponding files predate Forest's current output widening work. | These are WEPPcloud compatibility changes for larger runs and output parsing; treat format edits as contract changes. |
| Frost, snow, ET, percolation, and solver stability instrumentation | Forest divergences in `frostn.for`, `frsoil.for`, `frwatc.for`, `frzng.for`, `frznw.for`, `melt.for`, `mlttp.for`, `evappm.for`, `perc.for`, `locate.for`, `newton.for`, `stmget.for`, and related call sites include observability or robustness changes absent from Jim. | Jim's corresponding files are older baseline variants without the Forest diagnostic call sites and local guard work. | These changes are broad numerical-hardening work; avoid replacing them as collateral damage while porting Jim's management, SCI, or contour features. |

## Functional Interpretation

### NRCS Management Schema

Jim's management parser is centered on `manver .ge. 2016.3`. The schema adds:

- released cover crop canopy cover (`rcc`) in crop records,
- cutting height/percent-removal variants,
- grazing percent-removal variants,
- residue operations 14-19,
- flat/standing residue-removal fractions,
- resurfacing fractions for fragile and non-fragile residues,
- root-mass harvest-index behavior through negative `hi`,
- optional crop yield calibration through `beinpcalib.txt`.

Primary files:

- `infile.for`
- `input.for`
- `ccrpprm.inc`
- `cinpop.inc`
- `cinpman1.inc`
- `crinpt1.inc`
- `cperen.inc`
- `cutgrz.for`
- `tilage.for`
- `ptgra.for`
- `ptgrp.for`
- `resup.for`
- `resup2.for`

Porting risk: very high. This is a file-format and model-behavior change, not a
single numerical fix. It must be reconciled with Forest's current input contract,
tests, and downstream WEPPcloud parsers before any code is moved.

### Residue, SCI, and Cover Accounting

Jim adds SCI organic-matter accounting and report output:

- `sciomadd.for` accumulates biomass returned to soil each day.
- `scireport.for` writes the SCI OM section using texture and biomass.
- `ccrpvr1.inc`, `ctemp.inc`, `cyield.inc`, `contin.for`, `sedout.for`,
  `input.for`, and `inidat.for` provide the supporting state and calls.

Jim also changes residue decomposition:

- tracks weighted surface/root decomposition rates,
- handles up to three residue/root pools explicitly,
- keeps submerged residue from being zeroed on residue-addition days,
- allows resurfacing fractions to offset buried residue,
- uses weighted `newcf` in cover calculations.

Primary files:

- `decomp.for`
- `resup.for`
- `resup2.for`
- `cdecvar.inc`
- `ccrpvr2.inc`
- `ccrpvr1.inc`
- `covcal.for`
- `sciomadd.for`
- `scireport.for`

Porting risk: high. This changes conservation outputs and residue state
evolution. It needs fixture-level output comparisons and explicit acceptance
criteria.

### CO2 Response

Jim has an optional CO2 pathway:

- `cco2.inc` defines CO2/VPD/crop response state.
- `infile.for` reads `wepp-co2.txt` if present.
- `grow.for` adjusts biomass energy conversion.
- `evap.for` adjusts canopy resistance/ET terms.

Forest does not have the exact Jim CO2 pathway. This is potentially useful but
should be treated as an optional feature with an explicit file contract.

### Contours, Ridge Interval, and Channel Erodibility

Jim changes contour and channel behavior in several linked files:

- `xinflo.for` uses `contrs` and NRCS ridge interval state.
- `soil.for` updates `rhinit`/`riinit`, switches contours on/off, and stores
  `dailykr`.
- `cchkr.inc`, `cchvar.inc`, `dcap.for`, `chnrt.for`, and `chnero.for` switch
  channel detachment calculations to daily adjusted erodibility when `ch_run`
  is active.
- `sedout.for` and `sedseg.for` change contour output scaling/messages.
- `wshdrv.for` carries contour logic into watershed execution and includes a
  channel sediment initialization fix.

Porting risk: high. Forest has recent watershed stability work and output
contract changes; Jim's contour changes need scenario-based parity checks rather
than direct replacement.

### Capacity Changes

Jim increases several capacities relative to current Forest:

| Include | Forest current | Jim value | Meaning |
| --- | ---: | ---: | --- |
| `pmxcrp.inc` | `mxcrop=6` | `40` | Crop scenarios |
| `pmxtil.inc` | `mxtill=20` | `40` | Tillage operations |
| `pmxgrz.inc` | `mxgraz=10` | `20` | Grazing cycles |
| `pmxtim.inc` | `mxtime=1500` | `3000` | Rainfall breakpoints/time points |
| `cdiss12.inc` | `1500` arrays | `3000` arrays | Rainfall intensity/time arrays |
| `brkpt.for` | `pptcum(1500)` | `pptcum(3000)` | Breakpoint cumulative precipitation |
| `pmxelm.inc` | `mxelem=85` | `175` | Watershed elements |
| `pmxhil.inc` | `mxhill=45` | `75` | Hillslope profiles |
| `pmxpln.inc` | `mxplan=20` | `75` | OFEs/channels |
| `pntype.inc` | `ntype=20`, `ntype2=20` | `100`, `100` | Plant/management lookup counts |

The capacity files are contract-sensitive in Forest. Root `AGENTS.md` says
`pmxelm.inc`, `pmxhil.inc`, `pmxpln.inc`, and `pntype.inc` must remain aligned
when dirty. Do not port only one of these.

## Baseline Divergences Not Attributable to Jim's Post-Import SVN Changes

The following 73 common exact-name files differ after normalization, but Jim's
current file metadata says they were last changed in the 2017 `r13` import.
These are still real tree differences, but they are not part of the preserved
post-import Jim SVN change history. In practice, many appear to be Forest's
later local changes relative to Jim's older baseline.

| File | Functional area / likely reconciliation concern |
| --- | --- |
| `annchn.for` | Annual channel/impoundment summary output; Forest has widened/channel-output changes not in Jim. |
| `case12.for` | Channel routing case handling; tied to Forest channel/output changes. |
| `case34.for` | Channel routing case handling; tied to Forest channel/output changes. |
| `cchrt1.inc` | Channel routing state; Forest has additional or altered routing/output state. |
| `cclim.inc` | Climate common state; small scalar/layout difference. |
| `ccntour.inc` | Contour common state; Jim baseline differs from Forest's current contour state. |
| `ccrpgro.inc` | Crop growth common state; likely related to Forest growth/output changes. |
| `cerrid.inc` | Error/id common state; one-line divergence. |
| `chnpar.for` | Channel parameter setup; small divergence. |
| `chnvar.for` | Channel variable initialization; small divergence. |
| `close.for` | Output close handling; Forest has output/binary lifecycle changes. |
| `cnew.inc` | New-version/common state; small Jim-only baseline field. |
| `conrun.for` | Continuous run driver; Forest has local run/control changes. |
| `coutchn.inc` | Channel output common state. |
| `cslinit.inc` | Slope/initial condition state; tied to contour/ridge interval logic. |
| `cstore1.inc` | Storage common state; small layout difference. |
| `cstore2.inc` | Storage common state; Forest has additional local fields. |
| `ctillge.inc` | Tillage common state; tied to ridge/residue management. |
| `cupdate.inc` | Runtime update state; Jim/Forest differ around counters and flags. |
| `cwshed.inc` | Watershed common state; one-line divergence. |
| `cyield.inc` | Yield summary state; Jim baseline includes crop-yield calibration accumulators. |
| `depend.for` | Dependency/date helper; one-line divergence. |
| `endchn.for` | End-of-channel output; Forest has output field widening and channel table edits. |
| `evappm.for` | Penman-Monteith ET; Forest has local changes absent from Jim. |
| `frostn.for` | Frost/thaw numerics; Forest has local stability or format changes absent from Jim. |
| `frsoil.for` | Frozen soil calculations; Forest has local changes absent from Jim. |
| `frwatc.for` | Frozen water content; Forest has local changes absent from Jim. |
| `frzng.for` | Freezing calculations; Forest has local changes absent from Jim. |
| `frznw.for` | Frozen water/snow support; Forest has local changes absent from Jim. |
| `furadv.for` | Furrow advance; small divergence. |
| `hydchn.for` | Channel hydrology; small divergence. |
| `hydout.for` | Hydrology output; small divergence. |
| `infpar.for` | Infiltration parameter calculation; Forest has local changes absent from Jim. |
| `irs.for` | Irrigation/sprinkler support; Forest has local changes absent from Jim. |
| `locate.for` | Search/location helper; Forest has local robustness changes absent from Jim. |
| `makefile` | Forest has hill builds, `.f90` clean-room replacements, and different object lists. |
| `mann.for` | Manning calculation; Forest has small local changes absent from Jim. |
| `melt.for` | Snow melt; Forest has local changes absent from Jim. |
| `mltbtm.for` | Bottom melt/frost logic; Forest has local changes absent from Jim. |
| `mlttp.for` | Top melt/frost logic; Forest has local changes absent from Jim. |
| `monchn.for` | Monthly channel output; Forest has channel/output field changes. |
| `newton.for` | Newton solver; Forest has local guard/stability changes absent from Jim. |
| `open.for` | File open behavior; Forest has local I/O changes. |
| `param.for` | Parameter setup; Forest has local changes absent from Jim. |
| `perc.for` | Percolation; Forest has local numerical/stability changes absent from Jim. |
| `pmxcsg.inc` | Max channel segments; Forest currently uses larger `mxcseg=101`; Jim has `21`. |
| `pmxelm.inc` | Capacity include; Forest uses hill-focused value `85`, Jim watershed value is `175`. |
| `pmxhil.inc` | Capacity include; Forest uses `45`, Jim uses `75`. |
| `pmxpln.inc` | Capacity include; Forest uses `20`, Jim uses `75`. |
| `pmxslp.inc` | Max slope points; Forest uses `100`, Jim uses `20`. |
| `pntype.inc` | Plant/management count; Forest uses `20`, Jim uses `100`. |
| `print.for` | Output printer; local output formatting divergence. |
| `rdat.for` | Read/data helper; small divergence. |
| `runout.for` | Run output; local output formatting divergence. |
| `saxfun.for` | Slope/shape function; Forest has local changes absent from Jim. |
| `scenhd.for` | Scenario header reader; one-line divergence. |
| `sloss.for` | Soil loss calculations/output; Forest has local changes absent from Jim. |
| `snowd.for` | Snow depth/density; small divergence. |
| `stmget.for` | Storm input/read support; Forest has local changes absent from Jim. |
| `strout.for` | Storm output; one-line divergence. |
| `tfail.for` | Contour failure; Jim baseline differs from Forest's current contour failure code. |
| `trncap.for` | Transport capacity; Forest has local changes absent from Jim. |
| `watbalprint.for` | Water-balance print output; Forest has local formatting/field changes. |
| `watdst.for` | Water distribution; Forest has local changes absent from Jim. |
| `winter.for` | Winter process driver; Forest has local changes absent from Jim. |
| `writeyearlylossbypoint.for` | Yearly point loss output; output formatting divergence. |
| `wshchr.for` | Watershed pass/character output; Forest has wider IDs/pass changes. |
| `wshcqi.for` | Watershed channel/impoundment pass input; Forest has wider IDs/pass changes. |
| `wshini.for` | Watershed initialization; Forest has local changes absent from Jim. |
| `wshinp.for` | Watershed input/pass parsing; Forest has local changes absent from Jim. |
| `wshpas.for` | Watershed pass-file writer; Forest has wider IDs/pass changes. |
| `wshred.for` | Watershed read support; Forest has local changes absent from Jim. |
| `wshrun.for` | Watershed run driver; Forest has local changes absent from Jim. |

## Porting Guidance

Recommended order if Jim features are considered for Forest:

1. Preserve Forest clean-room `.f90` impoundment routines. Do not reintroduce
   Numerical Recipes-derived `.for` files.
2. Decide whether NRCS `manver .ge. 2016.3` input support is a product
   requirement. If yes, document the management-file contract before code edits.
3. Port the capacity constants only as an explicit release-cycle contract change,
   keeping `pmxelm.inc`, `pmxhil.inc`, `pmxpln.inc`, and `pntype.inc` aligned.
4. Treat SCI reporting as a separate feature slice: `sciomadd`, `scireport`,
   supporting commons, initialization, and `contin`/`sedout` call sites.
5. Treat CO2 support as a separate optional feature with a documented
   `wepp-co2.txt` contract.
6. Treat contour/channel-daily-`kr` changes as an ablation-backed numerical
   change. Reconcile against Forest's current watershed stability fixes before
   implementation.
7. Avoid replacing Forest's water-balance, soil parsing, output widening, and
   observability changes with Jim's older versions.

Minimum validation for any selected port:

- `cd src && make clean && make wepp && make wepp_hill`
- `tools/smoke_wepp_binary_host.sh /workdir/wepp-forest/src/wepp`
- `tools/smoke_wepp_binary_host.sh /workdir/wepp-forest/src/wepp_hill`
- Targeted fixture comparisons for any changed outputs or management-file
  behavior
- A documented pass/output compatibility review if any format strings or file
  schemas change
