# Voyager preparation tracker

## Quick status

**Preparation closed 2026-12-24 UTC.** [Draft PR #883](https://github.com/rogerlew/wepppy/pull/883) contains the public record. The deliverable is a research proposal and form text. The experiment requires a separate decision by the participants. [Overview](package.md) · [Plan](prompts/completed/application.md) · [Review record](notes/review.md)

## Task board

- [x] Isolate documentation and reproducible calculations from runtime code.
- [x] Trace the historical result and program claims to inspectable sources.
- [x] Compare six alternatives and record the strongest reason to decline.
- [x] Have three reviewers score the text and resolve objections to the experiment.
- [x] Check the public links, final answer, review and publication boundaries together.

## Decisions and evidence

All times are UTC on December 24, 2026.

- **02:52** · Define the deliverable as a case for a technical conversation. Automated screening remains an assumption. No submission or operational change belongs to this package.
- **Review design** · Ask three separate GPT-6.3 Astra reviewers at xhigh effort to apply the same [rubric](artifacts/rubric.md). Set a 99/100 target for each, a 90/100 minimum for each and no veto. These are internal editorial scores.
- **Disclosure** · Retain the public professional record and reproducible evidence. Use public contribution calendars and repository activity to describe scale. Keep personal information and session statistics out of publication.
- **03:27** · Include early work on statistical testing. The independent reference in [the 2012 tests](artifacts/record.md#before-coding-agents) illustrates a practice that predates coding agents. Check 38 fixed source excerpts against public files.

## Verification

- **03:30** · The [answer](artifacts/answer.txt) uses 1,962 UTF-16 units including the last newline, or 1,974 with CRLF line endings. All three links returned HTTP 200 without credentials.
- The [checker](artifacts/check.py) reconciled both tables, both examples and 38 source excerpts. The historical prediction was −279.350982 m³ against −279.350586 m³ reported. No blind outcomes were collected.
- Three reviewers each scored the public draft 100/100 and recommended a technical scoping call. All four reasoning checks passed for each. No veto. The [review record](notes/review.md) identifies assumptions and limitations.
- Reviewed the publication file list, scanned additions for disclosures and checked Markdown in this package and the project tracker. No runtime or deployment changes.

## Remaining research questions

Will a simple diagnostic resolve the entire blind set? Can we recruit independent case authors and a handoff reader? The [two-case rehearsal](artifacts/study.md) is the first request. Retain negative outcomes.
