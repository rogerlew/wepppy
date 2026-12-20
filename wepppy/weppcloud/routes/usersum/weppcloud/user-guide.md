# WEPPcloud User Guide

## Introduction

### What is WEPPcloud?

WEPPcloud is an open-source, online platform that predicts how water and soil move through a watershed — how much soil erodes, where sediment goes, and how runoff responds to fires, land management, and climate. It runs entirely in a web browser with no software to install.

After you outline a watershed, WEPPcloud prepares the elevation, soils, land cover and climate inputs. Most watershed projects run **WEPP-Forest**, the University of Idaho version of the Water Erosion Prediction Project (WEPP) model. Its groundwater storage can sustain streamflow between storms, and its disturbed-soil options change how rain infiltrates after severe fire. If you are comparing results with the official USDA National Soil Erosion Research Laboratory (NSERL) model, record the executable selected in your project. [Which WEPP model am I running?](models/wepp/ENDUSER.md) · [WEPP-Forest user summary](wepp-forest-usersum-2024.md)

**Compare management options with evidence.** WEPPcloud's scenario engine lets you model alternative treatments — mulching, thinning, prescribed fire, revegetation — and compare their effects side by side against a control. The results estimate where and by how much each treatment reduces erosion, supporting defensible comparisons for management recommendations and BAER reporting.

**Uses available public datasets, selected automatically.** WEPPcloud integrates soils from SSURGO and STATSGO, land cover from NLCD and the Rangeland Analysis Platform, and climate from five independent sources including historical station records, gridded observations (Daymet, GridMET, PRISM), and stochastic weather generation for extreme-event analysis. You choose your watershed; WEPPcloud assembles relevant available data for your run.

**More than erosion.** Beyond standard WEPP hydrology, the platform includes modules for post-fire ash transport and water quality, debris flow hazard, road and stream-crossing erosion, rangeland condition assessment, phosphorus loading, and cost-effective treatment optimization — each available as a modeling option within the same project.

**Interactive maps and exportable results.** Outputs are displayed on interactive 3D maps where you can visualize erosion, runoff, soils, and land cover by subcatchment, filter by year, and compare scenarios spatially. Results are also exportable as GIS datasets (Shapefile, GeoJSON, GeoParquet), HEC-DSS files for integration with Army Corps and FEMA workflows, and tabular summaries.

### Use Cases

- **Academic research.** WEPPcloud is documented in peer-reviewed literature, including the two-part 2022 *Journal of Hydrology* WEPPcloud papers.
- **Post-fire response modeling (BAER teams).** WEPPcloud supports post-fire workflows (including burn-severity-driven scenarios), and the broader WEPP model suite is used by BAER teams for rapid post-fire erosion and runoff risk assessment.
- **Pre-fire land-use management.** WEPPcloud is used to compare management scenarios such as thinning and prescribed fire before wildfire, then evaluate post-fire outcomes.
- **Utility watershed management.** WEPPcloud includes municipal watershed interfaces (for example, Seattle and Portland municipal watershed resources) used to evaluate watershed conditions, fire scenarios, and treatment alternatives.
- **Agriculture.** The WEPPcloud framework is applicable to cropland conditions (alongside forest and rangeland), supporting runoff and erosion analysis for agricultural land-management planning.

### Models Available on WEPPcloud

WEPPcloud supports a mix of core models, optional modules, interface-specific workflows, and API-backed integrations:

- **[WEPP-Forest](models/wepp/ENDUSER.md)** — the WEPP model used in most projects to estimate hillslope runoff and erosion, then route water and sediment to the watershed outlet.
- **[Ash Transport (WATAR)](models/ash-transport/ENDUSER.md)** — post-fire ash and contaminant transport modeling for watershed-scale ash and water-quality assessment after wildfire.
- **[Debris Flow (Cannon)](models/debris-flow/ENDUSER.md)** — post-fire debris-flow probability and volume estimation using watershed properties, burn severity, soils, slope, and precipitation inputs.
- **[Post-fire Debris Flow (Staley)](../../../../nodb/mods/postfire_debris_flow/ENDUSER.md)** — estimates debris-flow likelihood and the rainfall intensity corresponding to 50% likelihood using Staley et al. (2017) M1 and M3 models; does not estimate volume or runout. Available as a preview workflow.
- **[Geneva](../../../../nodb/mods/geneva/specification.md)** — event rainfall-runoff modeling using Curve Number and unit hydrograph methods to compare storm runoff and hydrographs, including post-fire conditions.
- **[Gridded RUSLE](models/gridded-rusle/ENDUSER.md)** — gridded RUSLE factor and annual detachment mapping for spatial erosion-potential analysis.
- **[Culvert Modeling (API)](models/culvert-modeling/ENDUSER.md)** — an API-backed culvert and hydroenforcement workflow used to condition terrain and drainage paths around engineered crossings.
- **[WEPPcloud Roads](models/roads/ENDUSER.md)** — road-network runoff and sediment-delivery analysis integrated with an existing watershed run, with road scenario results kept separate from baseline outputs.
- **[Revegetation](models/revegetation/ENDUSER.md)** — a WEPPcloud interface and scenario workflow for modeling post-fire vegetation recovery and cover-transform effects before running WEPP.
- **[RHEM](models/rhem/ENDUSER.md)** — the Rangeland Hydrology and Erosion Model interface for rangeland runoff and erosion analysis.
- **[Agricultural Fields (AgFields)](models/agricultural-fields/ENDUSER.md)** — a workflow with a web UI controller and API support for uploading mapped crop fields, configuring crop rotations, building sub-fields, and generating field- or sub-field-scale WEPP results.
- **[WEPP-SWAT+](models/wepp-swat/ENDUSER.md)** — a combined workflow that extends WEPP results with optional SWAT+ channel-routing steps.
- **[WEPP DSS Export for HEC-RAS](models/hec-dss-export/ENDUSER.md)** — export of WEPP channel and outlet time series to HEC-DSS for downstream HEC workflows such as HEC-RAS.
- **[PATH-CE](../path/quick-start.md)** — cost-effective post-fire mulch treatment selection using completed OMNI scenarios and contrasts to meet hillslope sediment-yield and watershed outlet sediment-discharge targets.
### Who develops WEPPcloud?

WEPPcloud was developed primarily for forestry applications as a joint effort between the University of Idaho and the USDA Forest Service Rocky Mountain Research Station. Additional contributions come from USDA Agricultural Research Service (ARS), Swansea University, and Michigan Technological University. The European interface was funded in part by the European Union's Horizon 2020 research and innovation program (grant agreement No. 10100389).

### Open Source and User Access

The WEPPcloud platform and the [Rust implementation of WEPP-Forest](https://github.com/wepp-in-the-woods/wepp-forest-rs/) are open source. The original Fortran repositories for WEPP-Forest and WEPP-Forest-Revegetation remain private under the research collaboration described in the [FAQ](faq.md#is-the-wepp-forest-model-open-source).

Users have full access to their runs, can browse project files, and can download their work at any time. The platform is free to use, with no subscription fees, usage limits, or premium tiers, and it is publicly funded through federal research grants and university support.

---

## Help and Feedback

If you need help using WEPPcloud, have questions about model setup, or want to report a problem, contact the development and research team:

| Name | Role | Affiliation | Email | Expertise |
|------|------|-------------|-------|-----------|
| Roger Lew | WEPPcloud DevOps Architect, Associate Research Professor | University of Idaho | rogerlew@uidaho.edu | WEPPcloud, WEPP inputs and outputs, data pipelines, analytics |
| Mariana Dobre | Assistant Professor | University of Idaho | mdobre@uidaho.edu | Hydrology, soil science, calibration, forests |
| Anurag Srivastava | Research Scientist | University of Idaho | srivanu@uidaho.edu | WEPP model, hydrology, soil erosion, climate datasets |
| Pete Robichaud | Senior Advisor | Former USDA Forest Service, Rocky Mountain Research Station | probi@wsu.edu | Forest response, WEPP, post-fire erosion, ash transport |

For software bugs and feature requests, submit an issue on the WEPPcloud GitHub repository.

---

## Feature Maturity Labels

For the complete list of registered features and interface configurations, open
**Feature catalog** from the Usersum home page. The catalog is public and shows
each entry's maturity, access requirements, and backend, including internal
features. Listing a feature does not grant permission to use it.

WEPPcloud uses the following maturity labels for user-facing features and interface configs. These labels communicate release readiness, support expectations, and change risk.

| Label | Classification guidance | User expectation |
|---|---|---|
| `stable` | Use for default production capability with broad operational confidence and normal support. | Safe for routine operational use. |
| `preview` | Use for near-production capability still collecting validation/feedback or pending final interface/contract stabilization. | Usable, but behavior/details may still change. |
| `experimental` | Use for research-stage capability with limited validation, narrower transferability, or active method development. | Try with caution; validate independently before operational decisions. |
| `deprecated` | Use for capability planned for removal or replacement; no new investment except maintenance and migration support. | Avoid new use; migrate to replacement path. |
| `internal` | Use for constrained capability not intended for general public workflows. Mark an `internal_reason` (`compute`, `api_constrained`, `beta`, or `publication_embargo`). | Every Internal feature and interface has a feature group. Ask someone with the Admin role for the group, then acknowledge Internal access on your Profile. The Feature catalog lists any legacy role access for each entry. |

### Accessibility Warning

Accessibility expectations vary by maturity state:

- `stable`, `preview`, and non-`beta` `internal` features are expected to be WCAG 2.1 AA compliant.
- `internal` features with `internal_reason: beta` may not be WCAG 2.1 AA compliant.
- `deprecated` features are patched at maintainer discretion and do not carry a WCAG conformance guarantee.

If you encounter an accessibility barrier, treat the feature maturity label as part of your risk assessment and contact the WEPPcloud team before relying on that workflow for accessibility-sensitive use.

---

## Config Builder Run Summary

Config Builder run pages show the effective canonical locale ID in the header,
for example `locale: continental-us`. Open **More -> Config Summary** to review
the run's locale, delineation backend, watershed representation, DEM data
source, effective cell size in meters, and CLIGEN database. The summary is
read-only and reports `Not available` when a stored selection cannot be
identified; it does not replace missing information with today's Builder
defaults.

To rerun with another executable, open **WEPP Advanced Options -> WEPP Exec**
and select an installed compatible release. This does not recreate the project
or change its original config/manifest. MOFE projects offer the same compatible executables with TOPAZ or WBT and require
declared MOFE support; projects with single landuse/soil uploads also require declared
native input-reader support. The compatible MOFE choices include 260430, 260803,
261010, 261021, 261026 and 261029. Release 260430 retains its legacy
input formats and is not offered for single landuse/soil uploads. The default remains 260803. After changing releases, rerun hillslopes
and the watershed together so their intermediate outputs match. A saved legacy
release can remain visible but unavailable as a new selection.

261026 repairs late soil-return metadata while retaining a routing approximation
that places return support at midnight. Review the timing and physical-peak
limits in the [261026 release notes](/weppcloud/static/reports/wepp/release-notes/wepp_261026/wepp_261026_release-notes-r1.pdf)
when choosing it for a project.

---

## PowerUser tools

From **Runs**, select **Explore PowerUser access**, or open **Profile → PowerUser access**. Read the responsibilities and confirm both statements to enable access immediately. Profile then links to Config Builder, Runs, and the [PowerUser getting-started guide](poweruser-getting-started.md). Existing PowerUsers and users whose Admin/Root role already provides the tools do not need to activate again. Internal research features still require separate permission.

## GL Dashboard

Open **More → GL Dashboard** from a project or its report pages to explore the
project in the dashboard. PowerUser access is not required. You must still have
permission to view the project; available views depend on its prepared data and
outputs. The link follows your **Open links in new tabs** preference.

## Notifications

Select the bell in the header to view your notifications. Its number counts active
unread notices. Opening the list does not mark them read. Select individual rows
or **Select all on this page**, then choose **Mark read** or **Mark unread**.
Each page holds up to 100 notices. Use **Unread first**, **Read first**, or
**Newest first**, then **Apply sort**. Your read choices are saved across sessions.

When an administrator adds you to an Internal feature group or removes you, your inbox and email show the group and the reason. Open **Profile → Internal feature access** to review your memberships and accept the Internal access statement. You receive a receipt when you accept a new version.

To turn group messages off or on, open **Profile → Notifications**, change the membership checkbox, and select **Save notification preference**. This setting covers both inbox and email. You still receive statement acceptance receipts.

Deletion notices are checked daily for recorded dates within the next two weeks,
including overdue projects after a missed check. They can lag recent project
access. Resolved and unavailable notices stay in history but do not count toward
the bell. Notifications do not delay deletion; follow
[How to keep your project](run-ttl-deletion.md) when you need to retain it.

## Privacy Statement

WEPPcloud collects only the information necessary to operate the platform and support your work.

**Account data.** When you register or sign in via OAuth, WEPPcloud stores your name and email address. If you use OAuth (Google or GitHub), WEPPcloud receives only the profile information needed to identify your account. Your OAuth provider password is never transmitted to or stored by WEPPcloud.

**Run data.** Watershed delineations, model inputs, simulation outputs, and uploaded files (such as burn severity maps) are stored on WEPPcloud servers for as long as the project exists. Run data includes geographic coordinates of your watershed area.

**How long projects are saved.** By default, WEPPcloud automatically deletes projects after 90 days without access. Opening a project restarts that period.

**Keep a project without opening it regularly.** Sign in, open the project, and select **More → Disable automatic deletion**. Wait for **Automatic deletion is disabled**, then reload to confirm it saved. Every signed-in user with project access can do this. Turning automatic deletion back on starts a new 90-day period for ordinary projects. [How to keep your project](run-ttl-deletion.md) explains the setting and its exceptions.

**Usage data.** WEPPcloud records basic access information such as login timestamps and run access counts for operational monitoring. This data is used to maintain service reliability and track platform usage metrics displayed on the landing page.

**What WEPPcloud does not do:**
- Sell or share your personal information with third parties
- Use your data for advertising
- Require more personal information than what is needed to operate your account

**Data retention.** Account data are retained until you delete your account. Run data are retained while projects remain active, unless you delete them manually; inactive projects may be deleted under the project TTL policy above. If you have questions about your data, contact rogerlew@uidaho.edu.

---

## Legal Disclaimer

WEPPcloud provides simulation outputs based on the WEPP model and associated datasets. These outputs are estimates derived from mathematical models, publicly available geospatial data, and climate records. Like all models, they are simplifications of complex natural systems and are subject to uncertainty. WEPPcloud simulation outputs are not a substitute for professional judgment or site-specific field assessment.

**All models are approximations.** Simulation results should be interpreted by qualified professionals in the context of local site conditions, field observations, and professional judgment. WEPPcloud outputs are intended to support — not replace — expert analysis and decision-making.

**User responsibility for setup, validation, and use.** You are responsible for selecting and reviewing the input data, uploaded data, model configuration, parameter values, and parameterizations used in your runs, including sources and values that WEPPcloud selects or generates automatically. You are responsible for determining whether the model, its assumptions, and its parameterization are appropriate for the site, conditions, scale, and intended use. Before relying on outputs, you must independently evaluate and validate them using site-specific observations, qualified professional judgment, comparison with other evidence, or other methods appropriate to the consequences of error. You are also responsible for how outputs are interpreted, communicated, published, or applied. Automated setup, default values, a successful run, or a `stable` feature label does not certify that a run is calibrated, validated, accurate, or suitable for a particular purpose.

**No warranty.** This software and its outputs are provided "as is" without warranty of any kind, express or implied, including but not limited to the warranties of merchantability, fitness for a particular purpose, and noninfringement. The developers and contributing institutions make no warranty regarding the accuracy, completeness, or suitability of simulation results for any particular use.

**Limitation of liability.** In no event shall the University of Idaho, USDA Forest Service, or any contributing institution, developer, or contributor be liable for any direct, indirect, incidental, special, exemplary, or consequential damages (including, but not limited to, loss of data, property damage, environmental harm, procurement of substitute goods or services, or financial loss) arising from the use of or reliance on WEPPcloud or its outputs, however caused and on any theory of liability, whether in contract, strict liability, or tort (including negligence or otherwise), even if advised of the possibility of such damage.

**Assumption of risk.** By using WEPPcloud, you acknowledge that simulation outputs are approximations subject to uncertainty and agree that you bear sole responsibility for your run setup and parameterization and for any decisions, actions, or consequences arising from the interpretation, communication, or use of outputs. You agree to perform the review and independent validation described above before relying on outputs for management decisions, regulatory compliance, publication, or any purpose where errors could result in harm.

**Data sources.** WEPPcloud relies on publicly available datasets (SSURGO, NLCD, ESDAC, ASRIS, CLIGEN, RAP, E-OBS, and others) that are maintained by their respective agencies. Data quality, resolution, and currency vary by source and region. WEPPcloud does not independently verify the accuracy of these upstream datasets.

**Funding acknowledgments.** WEPPcloud development has been supported by the University of Idaho, USDA Forest Service Rocky Mountain Research Station, USDA Agricultural Research Service, Swansea University, Michigan Technological University, and the European Union's Horizon 2020 research and innovation program (grant agreement No. 10100389).
