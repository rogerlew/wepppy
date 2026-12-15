# Publication review for TB-20261215-CHANNEL-SEDIMENT

Revision 0.1 is a review draft dated 15 December 2026. The byline follows the
series metadata. Roger Lew has not approved this document for publication.
The brief reuses the retained studies. No new simulations were run for the document.

## Author checks

- [x] Compare the daily reference and revised implementation at the revisions in the
  [manifest](publication-manifest.json). Check zero-erodibility controls separately
  from the standard run and identify both precipitation treatments.
- [x] Check the Yalin derivation and the legacy deposition rule against the cited
  paper and USDA technical documentation. Attribute the mixing interpolation to the
  revised model. The stream tracer study provides context for temporary storage.
- [x] Check the daily flow statistics and both sets of event counts and masses.
  Distinguish simulated total export from gauge suspended loads. The estimate of
  deposited material has no independent field validation.
- [x] Build without shell escape, inspect all seven pages and six charts, and check
  selectable text, page bounds, embedded files, citations and link destinations.
  The verifier checks 23 evidence hashes against the pinned repository. Access to
  repository links may require permission. Public access remains a release check.
- [x] Record AI assistance. The brief contains original figures and explanations.
  No legacy source listings, source attachments or private filesystem paths appear in the PDF.

## Release handoff

- [ ] Replace the release box on page 7 with the qualified version, release date,
  executable identity and a verified link to the corresponding user guidance.
- [ ] Reproduce one project in the released interface. Record the actual hourly
  controls, where the two coefficients are configured, their precedence and defaults,
  and how to regenerate older passes. Document any file-only settings.
- [ ] Supply an example project and a worked check of input, export and bed inventory.
  Confirm reporting units, column names, network totals and download paths for each
  supported output format. Confirm the treatment of existing projects.
- [ ] Verify access to all public references and clearance for the evidence and figures.
  Replace restricted links with approved public summaries where needed.
- [ ] Repeat document checks on the candidate revision. Record document-specific
  approval by name, date and scope. Independent review remains unclaimed.
- [ ] Follow the [series publication procedure](../README.md) for the immutable PDF,
  manifest, download links, served content type and hash. Keep the draft out of static.
