# Compare burn-severity distributions in paired Western Cascades projects

## Purpose and milestones

Determine whether subdividing modeled hillslopes into multiple overland flow elements (MOFEs) produces class area shares closer to mapped soil burn severity (SBS) in the seven manuscript watersheds. Match one single-OFE and one multiple-OFE post-fire default run per basin. First verify names, outlets, fire sources and grids. Then reconstruct assignments from generated model inputs, measure mapped class areas over contributing hillslopes, compute paired errors and submit the evidence to an independent reviewer.

## Progress

- [x] Identified fourteen candidate post-fire projects and created a separate research worktree.
- [x] Validate pairs, reference classes and generated model assignments.
- [x] Compute watershed distributions, compare paired errors and check spatial support.
- [x] Resolve review findings and document reproducible results.

## Decision Log

Use each watershed once. Conductivity variants repeat the spatial treatment. Measure total variation distance as half the sum of absolute differences in the four class percentages. A positive single-minus-multiple difference favors MOFE. Include unburned and very low severity in the lowest class as defined by each source legend, and document how source gaps affect this treatment. Compare each run on its own mapped hillslopes and assess common support separately. Evaluate modeled area with generated OFE lengths and hillslope area. Distinguish watershed-wide composition from where the classes occur.

## Context and execution

Read project artifacts through the existing wepp1 SSH access under /geodata/wc1/runs. Save scripts, pairing metadata, intermediate class counts, generated-input evidence and results under this package. Avoid instantiating project controllers or submitting jobs. Local reproduction starts from retained evidence. Record the exact extraction and analysis commands in the package. Never write inside a project directory.

## Validation and acceptance

Reconcile one classification per modeled element, check area totals, verify how the reference maps encode missing values, retain class-specific shares and error directions for every pair, and identify exceptions. Verify the final results independently from saved evidence. A missing or ambiguous artifact must be reported with its impact.

## Surprises & Discoveries

The South Fork Bull Run projects have different delineated areas. Their separate and shared footprints require explicit treatment.

## Outcomes & Retrospective

All fourteen archived projects were evaluated read-only. MOFE improved the four-class distribution in six pairs and the conditional burned-class mix in five. Of 8,935 subdivided hillslopes, 2,167 represented multiple burned severities. An independent reviewer reproduced all seven paired conclusions and all mixed-class counts. See results.md and artifacts/correctness_review.md at the package root.

## Final decisions and verification

The original source comparison uses common hillslope cells with explicit severity codes 1–4, excluding source background. Preserve a second score over all modeled hillslopes using the operational reference and the WEPP area weights. Record all source and modeled class shares. Use the archived management assignments to independently check counts of hillslopes with two or more severity classes. The counts use all hillslopes and, separately, just those actually subdivided.

From the package directory, run the commands in package.md under Reproduction and Evidence guide. Independent score and count checks must pass. The generated table paired_errors.csv has seven watersheds and five methods. See coverage.csv for common area, source disagreements and missing assignments. Every common pixel could be joined to both models, and all paired source classes agreed.

Revised at closure on 2026-12-17 UTC to incorporate the requested hillslope counts and document how the observed source code conventions affected the choice of denominator.
