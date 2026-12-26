# Snow albedo security review

## Metadata and triage

High impact for public request parsing. Dedicated review required. Independent read-only reviewers snow_control_security and snow_control_contract reviewed the changes after checkpoints 8c461333c and dd67df912 on December 21 PST. [Decision and test matrix](20261221_contract_decision.md).

## Findings and surface checks

- Medium, resolved. A blank Snow checkbox could be treated as false during compatibility validation while the routine setter retained true. Check only explicit Boolean overrides. Real admission tests now reject active unsupported settings with missing-value sentinels on both ordinary and Bootstrap submissions. No proposed state or jobs persisted.
- Low, resolved. The numeric macro discards the class attribute. Use its supported read-only class argument. The rendered form test verifies the actual marker, correction path and zero.
- Keep the existing auth, CSRF, lease and NoDb boundaries. Reject arrays including singleton JSON arrays, duplicate form values, Boolean values, explicit blanks, nonfinite values and fractions outside [0, 1]. Old missing values retain 0.50. Disabled settings retain saved values. Tests exercise actual Wepp reload and TOML files.
- No new executable, dependency, authorization, path input or network endpoint. Release verification still owns capability data. The operator accepts independent watershed reruns and the existing passes remain untouched.

## Verdict

Pass after fixes and regression checks. No unresolved findings. Local source changes only.
