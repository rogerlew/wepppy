# Experimental Palouse Agriculture interface

**Status** — Draft specification, December 2, 2026.

A user can delineate a Palouse watershed, assign a crop rotation and tillage treatment to one or more hillslopes, and run WEPP with those assignments. The MVP consists of a Palouse project configuration and a curated management catalog. The existing **Modify Landuse** map tool is the assignment interface.

## Project configuration

| Setting | MVP behavior |
| --- | --- |
| Interface | Offer **Palouse Agriculture** under **Experimental**. Start with the plain `palouse` configuration. |
| Delineation | Set `watershed.delineation_backend = "wbt"`. Use the normal WEPPcloud WhiteboxTools (WBT) workflow to build the watershed and its selectable hillslopes. |
| Modules | Exclude `disturbed` from the effective modules. Creating a run, building landuse and soils, assigning treatments, and running WEPP must work without Disturbed or soil burn severity inputs. |
| Landuse | Enable `landuse.enable_landuse_change` and select a Palouse-specific JSON management map. The landuse build and Modify Landuse must resolve entries from the same map. |

The plain Palouse preset already declares an empty module list. It currently disables landuse editing and inherits the TOPAZ delineation default. The existing `0-wbt` preset provides a WBT configuration example with an empty module list. [Palouse preset](../../wepppy/nodb/configs/palouse.cfg) · [WBT preset](../../wepppy/nodb/configs/0-wbt.cfg)

## Hillslope assignment

1. Delineate the watershed with WBT and build landuse. The map shows the initial hillslope assignments.
2. Open **Modify Landuse**. Select one or more hillslopes on the map or enter their existing hillslope IDs. Choose a catalog entry that names the rotation in crop order and identifies the tillage treatment.
3. Apply the entry to the selection. The assignment persists on reload and the landuse summary reflects the affected area. Other hillslopes retain their assignments. The tool’s existing `topaz_id` identifier also identifies hillslopes built with WBT.
4. Rebuild soils after landuse edits, then prepare and run WEPP through the normal project workflow. A treatment edit alone does not refresh simulation results. [Selected-hillslope landuse modification contract](landuse-modification-contract.md)

## Management catalog

Use the existing JSON map format. Each selectable agricultural treatment has a stable numeric `Key`, a `Description` visible in the selector, a `Color`, and a `ManagementFile` resolving to a complete WEPP rotation. For example, **Winter wheat → spring barley → summer fallow (no-till)** is one choice. Where tillage varies by crop, name the practices by phase. Preserve the mappings needed to build ordinary noncropland hillslopes as well.

The following groups are the proposed starting inventory. The precise combinations are open for review. Each offered tillage variant should correspond to a documented difference in operations or residue handling.

| Rotation family | Candidate treatments and source |
| --- | --- |
| Winter wheat → spring barley → summer fallow | Start with the checked-in conventional, mulch-till, and no-till files. Existing Palouse map keys 201–203 reference these three full rotations. |
| Winter wheat → lentils | Use the repeating wheat–lentil sequence as a Hangman Creek example. Document the wheat and pulse treatments separately. |
| Winter wheat → spring cereal → spring pulse | Include regional barley or spring wheat sequences with field pea, lentil, or chickpea where the source supports the label. Winter wheat → barley → pea also has a published WEPP benchmark. |
| Winter wheat → summer fallow | Cover the drier part of the region. Identify how fallow is managed, including tillage and residue retention, in each offered variant. |

Mariana Dobre and Erin Brooks’s **Hangman Creek** managements are a source for the catalog. On wepp1, run `mdobre-undimmed-cellulite` retains the crop lookup, annual field histories, and both 2017.1 and 98.4 management files under `ag_fields/`. The chickpea, lentil, and pea filenames share identical contents within each format, as do barley and spring wheat. Identify shared parameterizations as proxies wherever offered. The project supplies source material without requiring an AgFields upload or a rotation editor in the MVP. [Hangman Creek project](https://wepp.cloud/weppcloud/runs/mdobre-undimmed-cellulite/ag-fields/) · [Regional WEPP rotation study](https://doi.org/10.13031/ja.15623)

**Open catalog decision.** Choose the documented initial assignment for generic cultivated cropland (class 82) before publishing the preset. The existing Palouse map assigns corn/soybean to that class. A landcover class alone cannot establish a field’s crop history or tillage. Retain the source and actual operation sequence for each catalog entry so the initial treatment and any later assignment can be explained. [Existing Palouse management map](../../wepppy/wepp/management/data/palouse_map.json)

## MVP acceptance

- Create an Experimental Palouse Agriculture run. Verify its effective backend is WBT, its effective modules exclude Disturbed, and delineation yields hillslopes selectable in Modify Landuse.
- Build landuse in a watershed with cropland and noncropland. Verify class 82 receives the documented initial assignment and each offered treatment resolves to a readable management file.
- Apply one treatment to two hillslopes, then change one to a different tillage treatment. After reload, verify both assignments, their areas, and an untouched hillslope. Repeat the last edit to confirm it is stable.
- Prepare and run WEPP. Trace the selected hillslope IDs to their generated `wepp/runs/p*.man` inputs. Check the crop sequence across a rotation boundary and the operations that distinguish the two tillage treatments. Confirm normal WEPP outputs exist for the run. This verifies delivery of the chosen treatments. Evaluating their erosion accuracy requires field observations.
