# Publication record

**Application preparation · December 24, 2026 UTC** · [Current proposal](package.md) · [Form answer](artifacts/answer.txt) · [Draft PR #883](https://github.com/rogerlew/wepppy/pull/883) · [Plan and outcome](prompts/completed/application.md)

## Scope

Roger Lew seeks ongoing scientific collaboration through access to emerging models. Voyager participation is sufficient. This package covers the expression of interest and evidence. No institutional commitment or submission is represented. The [editorial record](notes/review.md) identifies revisions, dissent and evaluation limits.

## What to use

The [interest form](https://openai.com/form/voyager/) asks for the hardest technical challenge. The plain-text answer stands alone. The evidence link points to the public discussion, where the reader can find the current materials. No attachment is needed. The [announcement](https://openai.com/index/voyager/) describes the program. The public sources do not identify the selection process. An AI first reader is an assumption.

On December 24 UTC, the client supplied a textarea named `businessNeedsAndChallenges` with `maxlength="2000"`. In an offline copy Chromium accepted 2,000 of 2,001 test characters. It preserved the final answer exactly at 1,983 UTF-16 units with LF endings, including its last newline. Nothing was submitted.

## Verification

Run from the [artifacts directory](artifacts/) with Python 3.11 or later. The first two commands run offline.

```sh
sha256sum -c ../notes/candidate.sha256
python3 -B check.py
python3 -B check.py --public
```

- The manifest identifies the public evidence and answer. Use LF line endings. The checker verifies form size, the evidence link, Grand Lake and Kamloops arithmetic, contribution totals and the line census.
- The network option retrieves 42 fixed excerpts and two Kamloops data tables from public GitHub revisions without credentials. It checks for the cited text. An investigator must still judge whether the text supports each interpretation.
- The [University of Idaho dissertation](https://objects.lib.uidaho.edu/etd/pdf/Lew_idaho_0089D_10056.pdf) was read separately. The 458-page archive had SHA-256 `f960d1f957022d0bf32db4ce107b74764edda2719cf5f52a151899d811f1fab1`. The [source note](artifacts/oversight.md) links the exact pages. The PDF stays at the library.
- GitHub activity changes as repositories and attribution change. The census includes inherited work. Some older sources require authorized copies. The package explicitly identifies these boundaries.
- The editorial review requires a separate score for each reader at each stage. The internal target is 99/100 per reader with a minimum of 90/100 and no blocking issue. Neither score predicts participation in Voyager.

## Release boundary

Check Markdown, file lists, unpublished data exclusions, staged changes and public readback independently of the technical checks. The public publication unit is this package and the project tracker. The [OSSI drafts](https://github.com/rogerlew/wepppy/pull/882) have their own revision history. No operating service or navigation changes are part of the submission materials.
