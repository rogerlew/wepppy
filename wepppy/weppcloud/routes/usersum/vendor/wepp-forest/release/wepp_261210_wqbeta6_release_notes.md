# WEPP 261210_wqbeta6 for Linux

## Executive summary

The water-quality beta follows nutrients through soil, growing crops, harvest, runoff and the atmosphere. It also includes the streamflow repairs in the general WEPP release. If you are moving a hillslope water-quality project from beta 5, convert both its water-quality settings file (.wq) and its soil chemistry file (.chm) to the named TOML format. The PDF includes a worked example.

## Highlights

- **Summer soil temperature.** In a simulation of a spring wheat trial at Indian Head, Saskatchewan, the top 10 cm of soil averaged only 2.07 °C from planting to late August. The model had treated partial straw cover as complete cover, keeping the soil cold and slowing the conversion of fertilizer ammonium to nitrate. With the cover rule corrected, the average was 16.95 °C. ERA5-Land, an independent gridded estimate, averaged 17.87 °C for the top 7 cm over the same dates.
- **What crops take up and remove.** If shallow roots have already supplied part of a plant’s daily nitrogen need, deeper layers now supply only the remainder, down to the depth the roots have reached. The model also counts the crop’s phosphorus allowance once across the soil and removes nutrients from the field when maize is cut for silage.
- **Nitrogen lost to the air.** Denitrification occurs when soil microbes convert nitrate to gas. Users can keep the existing equation (stock) or try a second one (linear SoilN) that increases gas loss as soil wets from field capacity toward saturation. Each run can have its own rate. The comparison across wheat, maize and cotton found no single rate that reproduced both harvest and soil nitrogen at every site.
- **What the field tests support.** Near Pullman, Washington, local settings produced about 100 bushels/acre of winter wheat and 78 of spring wheat. Winter grain removed 134–135 kg N/ha, but the model left too much nitrate after winter harvest. At Washington State University's Wilke farm near Davenport, a preplant soil test helped predict the following April’s four-foot nitrate total within 0.6 kg N/ha. The model still put too much in the upper two feet and too little below.

[Scientific release notes (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf) · [Three runnable Washington examples and output checker](https://raw.githubusercontent.com/wepp-in-the-woods/wepp-forest/8c781df0c9dfa394a3f7bf24f87a042aef1d7c90/docs/release-notes/wepp_261210_wqbeta6/washington-decks.zip)

## Validation

All 1,946 software regression tests passed. Both releases completed the 34 standard hillslope cases, and 238 hydrology files matched the reference outputs byte for byte. A separate three-year chemistry test checked 3,285 daily layer records for nitrogen, phosphorus and pesticide responses. The field comparisons in the PDF show where those calculations agree with observations.

To repeat the software checks from the Forest repository, run the following commands with the JSON files beside their executables.

```bash
beta="$PWD/release/wepp_261210_wqbeta6"
alias_bin="$PWD/release/wepp_261210"
for binary in "$beta" "$alias_bin"; do
    tools/smoke_wepp_binary_host.sh "$binary"
    tools/smoke_wepp_binary_host.sh "${binary}_hill"
    python3 tools/run_hillslope_watchlist.py --binary "${binary}_hill"
done
python3 tools/smoke_wepp_wq_release.py "${beta}_hill"
python3 tools/check_ablation_artifact_policy.py
PATH="/usr/bin:/bin:$PATH" WEPP_WQ_VALIDATION_BINARY="${beta}_hill" WEPP_HBP_VALIDATION_BINARY="$beta" pytest
```

## Legacy parity and rollback

Regenerate hillslope pass files before running an affected watershed. A new reader cannot recover the timing of return flow from a file that contains only the total. Binary passes that carry the runoff sources and timing use version 2.1. Files that do not need those fields can still use 2.0. To reproduce a beta 5 or dated 261207 run, keep its executable pair, JSON files and original model inputs together.

## Operational guidance

Distribute each executable with the JSON file of the same name. Run the hillslopes first, then route their outputs with the matching watershed executable. For reports that read the new binary pass format, use the compatible reader in wepppyo3 commit f0677d5a8e283337f14ddcee7d7e2129559afe1b. Nutrient results in this release describe hillslopes. The watershed step routes water and sediment.

## Provenance and references

Built from Forest `3ac8e81ff53378a364ec7f3ea62eea3f53829688` with `/usr/bin/gfortran` and the pinned WEPP-WQ revision `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.

| Executable | SHA-256 |
| --- | --- |
| `wepp_261210_wqbeta6` | `9ff0f7b24adc62894299a27f892680a4d26b8e45ef8010f01f91461393626dab` |
| `wepp_261210_wqbeta6_hill` | `cee7ec692fd4b56a84959326d4c190a6da609ff11050f908a60fbbbaf6268eda` |
