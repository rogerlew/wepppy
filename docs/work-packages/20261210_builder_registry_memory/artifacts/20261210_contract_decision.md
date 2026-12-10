# Builder registry lifetime

The operator requested a memory-resident registry because the deployed inventory is fixed. At starting revision `25e09bd5781cbdec590edbad78cc7c796c76325e`, a Palouse page constructed the registry ten times. The project-owned config contract, section 7.2, now defines publication, retry and restart semantics. Implementation is pending at this checkpoint.

Construction retains the executable-selection and file-dependency freshness contracts for every input. Project state and execution-time checks continue to use their existing authorities. Registry hashes and stale-revision handling remain compatible across deployments. In-place edits to shipped assets require a process restart. Validate default-root reuse, concurrent initialization, failure recovery, alternate-root refresh, and the existing provider revision and builder tests.

Both independent contract reviewers approved the scope and requested explicit stale-revision semantics at deployment replacement. Both contracts now specify this boundary. Their requested checks for alternate roots, first-load retry, explicit default-path reuse and independent executable checks are accepted.
