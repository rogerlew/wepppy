# ADR-0175: Established perennial grass on Palouse buffered toes

Status: Accepted for implementation  
Date: 2026-12-09

## Decision

For a Palouse project with multiple overland flow elements (OFEs), default the buffer management selection to key 200, Established perennial grass filter strip. Reuse the GeoWEPP permanent grass strip in `GeoWEPP/grass.man`. It specifies established bromegrass, perennial management, and no cutting or grazing. There are no tillage or fertilizer operations. Use SWAT database row 12 (PAST) for perennial grass nutrient parameters. This is a generic grass proxy and has no local calibration for strip effectiveness. The plant record’s historical high-fertility label describes its growth parameter source. Only the executed chemical schedule applies fertilizer.

## Rationale and alternatives

The generic default (42, evergreen forest) represents a different cover. A second grass type would need distinct, defensible parameterization. No fixed nutrient-removal percentage is assumed. Keep the established grass and parent geometry constant across Omni comparisons so differences can be attributed to rotation, tillage or fertilizer. Compare strip lengths in separate projects.

The target strip occupies the final modeled segment of eligible side hillslopes. Split the remaining length into cropped or other parent-management segments using the target OFE length and existing segment-count limits. A strip as long as the hillslope occupies the whole profile. Palouse uses explicit downslope breakpoints because the generic length-based segmenter places its buffer-sized interval first. The single-OFE project remains the creation default.

## Decision provenance

The project owner selected one established perennial grass option and parent-owned geometry in the December 9 Palouse Agriculture implementation discussion. Codex selected the existing GeoWEPP management and PAST chemistry proxy. Native verification covers the two-element crop and grass profile over one full annual rotation. It establishes execution and accounting on the tested profiles. Field performance requires observations.

## Validation

[Work package and native verification](../work-packages/20261209_palouse_mofe/package.md)
