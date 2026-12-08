# WEPP-WTM: water-table-management research derivative

Status: confirmed source modification reported by the dissertation; implementation source not recovered or independently inspected. Summary prepared 2026-12-08 UTC.

WEPP-WTM substantially reorganized WEPP's hydrology for shallow-water-table cropland. It combines hourly water balance, water-table-dependent infiltration and capillary rise, and managed drainage/subirrigation with the existing WEPP erosion calculations. It is a distinct research derivative, not simply a drainage calibration. Its relationship to later NSERL and WEPP-Forest implementations remains unresolved; this record does not assert incorporation into either lineage. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 128–141.)

## Identity, people, institutions, and dates

| Field | Evidence-based record |
|---|---|
| Variant | WEPP-Water Table Management (WEPP-WTM) |
| Parent | WEPP version 97.3 |
| Researcher | Tekin Oztekin (Öztekin), dissertation author and researcher responsible for the described development |
| Research institution | The Ohio State University, Food, Agricultural, and Biological Engineering |
| Advisor | Larry C. Brown; advising does not independently establish personal code authorship |
| WEPP source provider | Dennis Flanagan, described in the acknowledgments as at Purdue University |
| Data support | Norman Fausey and Eric Desmond, credited for measured drain-flow, runoff, and water-table data |
| Dates | Dissertation completed in 2000; exact start and individual code-change dates are not established |
| Compiler | Digital Visual Fortran 5.0 |
| Later publication team | Oztekin, Brown, and Fausey, 2004; distinguish coauthorship from specific implementation credit |

Sources: [Oztekin (2000)](../references.md#oztekin-2000), title page, acknowledgments p. v, and p. 128; [Oztekin et al. (2004)](../references.md#oztekin-et-al-2004).

### Acknowledged financial support

The dissertation explicitly acknowledges the following support, at the scope of the research as a whole. It does not allocate particular algorithms, amounts, or award periods to each supporter. ([Oztekin, 2000](../references.md#oztekin-2000), p. v; [PDF page 9](../references/oztekin-2000-wepp-wtm-dissertation.pdf#page=9).)

| Supporter as identified in the dissertation | Identifier / qualification |
|---|---|
| Gaziosmanpasa University, Turkey | No award identifier stated |
| Ohio Agricultural Research and Development Center | **Hatch Project H-965** |
| Department of Food, Agricultural and Biological Engineering | Ohio State context; no separate award identifier stated |
| Ohio Sea Grant College Program | No award identifier stated |
| North Central Regional Water Resources Research Institute | No award identifier stated |
| International Program for Water Management in Agriculture | Name normalized from acknowledgment capitalization; no award identifier stated |
| Overholt Drainage Education and Research Program at Ohio State | No award identifier stated |

These are acknowledged financial supporters, not a reconstructed list of prime funding agencies. Source provision by Flanagan and field-data support are separate contributions and should not be relabeled funding.

## Motivation and scope of the redesign

The research sought to model constructed Wetland–Reservoir–Subirrigation Systems (WRSIS) in northwestern Ohio. The original WEPP drainage and water-table behavior performed poorly in the study's comparisons. The dissertation abstract reports approximately fourfold overprediction of cumulative seasonal drain flow in the original-model evaluation and questions whether its water-table output represented a continuous water table. These findings apply to the evaluated version and sites, not all subsequent WEPP versions. ([Oztekin, 2000](../references.md#oztekin-2000), pp. ii–iii and Chapter 4.)

The resulting model targets slightly sloping, field-sized areas in humid regions with shallow water tables and negligible lateral subsurface losses outside the represented drainage system. Its agricultural drainage/subirrigation water table should not be equated with the watershed groundwater/baseflow reservoir in the forest lineage without code evidence. ([Oztekin, 2000](../references.md#oztekin-2000), p. 141.)

## Source-code architecture

Section 5.2 identifies **two principal modified files**, not an exhaustive patch list:

| File | Reported responsibility after modification |
|---|---|
| `input.for` | Read original and added inputs; prepare relationships for upward flux, soil water content, unsaturated conductivity, and drained volume |
| `watbal.for` | Organize the water-balance simulation at an hourly timestep and call supporting routines |

The dissertation explicitly identifies the parent version and compiler. Figures 5.1 and 5.2 show initialization and water-balance flow. Rainfall is supplied hourly in WEPP breakpoint weather format; snowmelt from original WEPP is included in the water balance and conductivity adjustments account for frozen soils. This is not evidence that every WEPP process was converted to hourly operation. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 128–130; [PDF page 153](../references/oztekin-2000-wepp-wtm-dissertation.pdf#page=153).)

## Detailed feature changes

### WTM-01: infiltration and saturation-related runoff

The infiltration calculation uses a DRAINMOD-style Green–Ampt formulation. When hourly rainfall exceeds infiltration capacity, the model uses a **five-minute infiltration timestep**. The formulation incorporates soil moisture deficit, surface-layer vertical saturated conductivity, and wetting-front suction. When the water table reaches the surface, infiltration capacity is taken as drain flow plus evapotranspiration (ET).

Surface runoff accounts for incoming rainfall/snowmelt, infiltration, and changes in depression storage. A separate drained-volume soil-profile balance checks for saturation-related excess; the text selects the larger runoff estimate when this check exceeds the surface calculation. The user can supply constant measured depression storage or retain WEPP's calculated value. Hourly runoff is accumulated for daily output. This changes the coupling between water-table storage and runoff generation, not merely a conductivity parameter. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 131–132, equations 5.1–5.6.)

### WTM-02: drainage equations and conductivity

The original WEPP implementation used Hooghoudt drainage. WEPP-WTM retains it for drawdown and adds **Kirkham drainage under ponded/surface-water-table conditions**. The text specifies Hooghoudt when the water table is at least 0.5 cm below the surface. Exact switching behavior through the near-surface interval should be checked against recovered code.

The equivalent-depth expression replaces the original approximate constant 3.4 with a coefficient that varies with drain geometry through the depth/spacing ratio. Equivalent saturated conductivity is evaluated over the saturated portion of a layered profile. Users can provide layer conductivities and choose constant versus internally adjusted values through `ksflag`; WEPP's frozen-soil conductivity adjustment is retained. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 132–135.)

### WTM-03: controlled drainage, subirrigation, and ditches

The drainage system can operate as free drainage, controlled drainage, or subirrigation. Added management inputs schedule control/weir depths and dates. Ditch bottom width and side slope permit rectangular or trapezoidal geometry. The formulation handles ditch storage, controlled outlet elevations, pumping/subirrigation, return flow, and excess losses; runoff and subsurface drain flow may enter the same ditch or separate receiving ditches.

Subirrigation and ditch-to-drain return flow use a negative flow sign. Hourly flows are accumulated for daily drainage and loss output. These controls add a managed boundary condition to the soil-water system, beyond passive removal of excess water. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 135–137; Appendix L, pp. 268–269.)

### WTM-04: continuous water-table state

Water-table depth midway between drains is calculated at the end of each hour. Soil below the water table is saturated; the overlying profile is assumed in equilibrium with the water table, with a possible dry surface zone depending on ET, roots, and unsaturated conductivity.

A drained-volume versus water-table-depth relationship converts changes in stored water into water-table movement. It can be generated from soil water-retention data for up to ten layers or supplied by the user. This state feeds back into drainage and ET calculations. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 137–138.)

### WTM-05: upward flux and unsaturated conductivity

Capillary rise carries water from the water table toward the root zone, supplies ET, and contributes to water-table drawdown. A supplied upward-flux/depth relationship can be used, or the model generates one using the matric flux potential method attributed to Memon et al. (1986). Unsaturated conductivity is calculated using the Millington–Quirk relationship, with interpolation between calculated values. At a surface water table, the upward flux is adjusted to equal the first layer's vertical saturated conductivity. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 138–139.)

These methodological attributions are reported by the dissertation. They do not prove literal copying of DRAINMOD source or constitute independent verification of the underlying publications.

### WTM-06: effective roots and ET inputs

The dissertation sets effective root depth to **20% of the WEPP-predicted root depth**. It separately says that a 3 cm depth is used when predicted root depth is below 3 cm or plants are absent, representing an evaporation zone. Without code, do not silently reinterpret this as the expression `max(0.2 * predicted_depth, 3 cm)`; the prose does not unambiguously specify that ordering.

WEPP's Penman and Priestley–Taylor potential-ET methods are retained. An additional option accepts measured daily potential ET using a file arrangement similar to DRAINMOD. This is distinct from the dissertation's earlier changes to DRAINMOD itself. ([Oztekin, 2000](../references.md#oztekin-2000), p. 140.)

### WTM-07: input contract and outputs

Appendix L documents revised soil and management formats, explicitly marking additions. New controls cover supplied lateral conductivity, vertical seepage, supplied/generated drained-volume relationships, depression storage, PET, upward-flux relationships, and retention data. Layer records include vertical conductivity and retention points. Drainage inputs add `drainfl` (1 free drainage, 2 controlled drainage, 3 subirrigation), ditch geometry, common/separate receiving ditches, dated weir settings, a Kirkham depth, and initial water-table depth.

The appendix retains a soil-file version field of **95.7**, while the model parent is **97.3**. These identify different things; the file field is not evidence for a different parent executable. Flag values are not uniformly Boolean in the same direction. In particular, p. 265 says `upflag=0` uses supplied upward flux, while p. 266 says those data are read when `upflag=1`. This apparent documentation contradiction should remain unresolved until code or working inputs are recovered. Appendix L also restricts the described drainage management to cropland, explicitly excluding forest drainage and leaving range/road drainage unsupported. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 264–269.)

Reported outputs include hourly runoff, drainage/subirrigation, excess flows, and water-table depth, with daily water-balance summaries and sediment yield. A detailed new input contract makes the derivative more than a drop-in change to original WEPP parameter values. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 140–141.)

### WTM-08: erosion and watershed coupling

Runoff depth, peak, and duration are linked to existing WEPP erosion algorithms. The dissertation does not establish a new sediment-detachment theory. Chapter 7 connects WEPP-WTM to the WEPP watershed model using the existing hillslope PASS-file mechanism; shared water-balance routines also affect channel calculations. It demonstrates a WRSIS watershed application, which must be distinguished from comprehensive validation of every new process. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 140–141, 178.)

## Evaluation and limits

Chapter 6 evaluates runoff and drain flow against three years (1969–1971) of data from the North Central Ohio drainage plots near Sandusky. Continuous water-table measurements were unavailable there; water-table performance uses a separate five-year Aurora, North Carolina dataset. The dissertation reports improved drainage/runoff predictions relative to original WEPP, drainage comparable to or often better than the DRAINMOD comparisons, and runoff generally poorer than DRAINMOD. Comparison with published water-table results from DRAINMOD, ADAPT, and SWATREN is not a new common-code rerun of all those models. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 171–172.)

The author explicitly states that **sediment-yield prediction was not tested** in that evaluation. Preferential drain flow through cracks is not simulated. Applicability to semiarid conditions needs testing, and delayed response between a ditch-level change and the midway water table is identified as an issue requiring investigation. These limitations prevent treating the added feature set as uniformly validated. ([Oztekin, 2000](../references.md#oztekin-2000), pp. 172–173.)

## Source availability and lineage disposition

The acknowledgment establishes that Flanagan supplied WEPP Fortran source. Section 5.2 establishes reported implementation changes. The dissertation supplies flowcharts, equations, input specifications, and evaluation results, but this review found no source listing, source download, software license, or explicit code-on-request instruction. The archived PDF is the dissertation, **not a WEPP-WTM source release**. Earlier searches found the dissertation and follow-up papers but did not locate a recoverable software archive.

Record WEPP 97.3 -> WEPP-WTM as **publication-reported derivation**. Record DRAINMOD -> WEPP-WTM as methodological influence, with direct code reuse unverified. Leave WEPP-WTM -> later NSERL and WEPP-WTM -> WEPP-Forest incorporation unresolved. Similar drainage concepts or Flanagan's provision of source do not establish either transfer. ([Oztekin, 2000](../references.md#oztekin-2000), p. v and pp. 128–141.)

For source recovery, the most direct leads are Oztekin and the Brown/Fausey collaboration. Recovery should seek the complete source, example modified inputs, compiler/build information, and any correspondence identifying transfers to NSERL. No contacts have been made as part of this record.

## References

- [Oztekin (2000): dissertation and archived PDF](../references.md#oztekin-2000).
- [Oztekin, Brown, and Fausey (2004): follow-up publication](../references.md#oztekin-et-al-2004).
