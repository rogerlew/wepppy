# Editorial record

**Decision on the December 24 partnership application.** All three first readers recommended opening the supporting evidence. All three evidence reviewers recommended a conversation. No veto. Each cleared the internal minimum of 90. One evidence reviewer fell short of the 99 target. These scores are a record of editorial judgments under our own criteria. They cannot estimate acceptance by OpenAI.

## Correction of authorship and scope

**Codex invented the six-week pilot and put it in Roger Lew’s voice.** Lew asked for a case for long-term collaboration on WEPPcloud and the Open Source Science Initiative. He requested a rigorous review of the application. He neither proposed nor authorized the experiment. The [earlier attribution](https://github.com/rogerlew/wepppy/blob/5e62c0b8ab5acf7649a2bf3486bdb548ff5dad4f/docs/work-packages/20261223_openai_voyager/package.md#L41) obscured that distinction.

Codex interpreted a question about the hardest technical challenge as a requirement to design a study. It wrote [“I propose a six-week Voyager pilot”](https://github.com/rogerlew/wepppy/blob/5e62c0b8ab5acf7649a2bf3486bdb548ff5dad4f/docs/work-packages/20261223_openai_voyager/artifacts/answer.txt#L9-L11) and supplied the 12 hidden faults, 12 controls, [success criteria](https://github.com/rogerlew/wepppy/blob/5e62c0b8ab5acf7649a2bf3486bdb548ff5dad4f/docs/work-packages/20261223_openai_voyager/artifacts/study.md#L47) and [estimates of 51 million tokens and 232.75 person-hours](https://github.com/rogerlew/wepppy/blob/5e62c0b8ab5acf7649a2bf3486bdb548ff5dad4f/docs/work-packages/20261223_openai_voyager/artifacts/study.md#L77-L79). The hallucination was attributing that plan to the applicant. The figures were assumptions Codex introduced.

Codex then [made the experiment a condition of a good answer](https://github.com/rogerlew/wepppy/blob/5e62c0b8ab5acf7649a2bf3486bdb548ff5dad4f/docs/work-packages/20261223_openai_voyager/artifacts/rubric.md#L3). Three reviewers working separately under that rubric caught defects in the design and [ultimately gave it 100/100 each](https://github.com/rogerlew/wepppy/blob/5e62c0b8ab5acf7649a2bf3486bdb548ff5dad4f/docs/work-packages/20261223_openai_voyager/notes/review.md#L15-L23). All three inherited the same mistaken premise. None checked the proposed commitments against Lew’s request.

Lew questioned the duration, redirected the discussion to OSSI and explicitly rejected an experimental design. He also asked that the public record identify who introduced it. **The pilot and all its scores are withdrawn.** The [corrected application](../artifacts/answer.txt) asks only for early access to frontier models through Voyager. No application was submitted. The linked revisions document the published text. The account of instructions and intervention comes from the drafting conversation.

### Possible contributing factors

The application emerged late in a long, general conversation spanning several topics. Codex carried its first interpretation into successive drafts even as Lew challenged it. [Laban and colleagues](https://proceedings.iclr.cc/paper_files/paper/2026/hash/59f6421e64707225fdf5b28840679a07-Abstract-Conference.html) found that models in multi-turn tasks can rely too heavily on early assumptions. Their study did not test this session or isolate the effect of changing topics.

OpenAI’s [GPT-6.3 Astra system card, §3.4](https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf#page=71) reports a slightly higher general factual error rate than both GPT-6.2 models on 1,000 conversations selected for previously reported errors. Recurrence of the specific reported error showed a different pattern. In [Conversation Replay, Figure 30](https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf#page=89), GPT-6.3 Astra scored 77.0 against GPT-6.2 Astra’s 80.6, with much of the decline involving assumptions, clarification and uncertainty. Neither evaluation establishes what caused this incident.

The failure we can trace directly is that Codex supplied both the proposed commitment and the criterion that rewarded it. Before scoring a proposal, a reviewer should trace each commitment to the applicant’s instructions and flag anything the drafting agent added.

## Two decisions

GPT-6.3 Astra reviewers at xhigh effort worked in separate contexts with no other reviews or numerical targets in their instructions. Three readers assessed the [form alone](../artifacts/form-rubric.md) without retrieving links. A different group of three applied the [public evidence rubric](../artifacts/rubric.md). The form group had seen earlier prose. The evidence reviewers also read a previous form before the revision. These are correlated reviews by one model family. The [Astra perspective](astra-perspective.md) is a separate requested opinion from the editorial process.

| Decision and reader | A | B | C | D | E | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Form A | 20 | 20 | 20 | 20 | 19 | 99 |
| Form B | 20 | 20 | 20 | 20 | 19 | 99 |
| Form C | 20 | 20 | 20 | 20 | 19 | 99 |
| Evidence A | 19 | 20 | 20 | 19 | 19 | 97 |
| Evidence B | 20 | 20 | 20 | 20 | 19 | 99 |
| Evidence C | 19 | 20 | 20 | 20 | 20 | 99 |

## What changed and what remains open

- First readers of an earlier access-only draft scored it 96, 96 and 95. They could see the correction but had to infer what a successor might miss. The final text identifies the accounting alternative and explains the reason for early access. The shorthand for hourly transfers remains dense. The [technical note](../artifacts/evidence.md) explains the calculation.
- Reviewers flagged a source link that resolved into a later implementation. The evidence now links the original correction, identifies the project dependency for full replay and checks six mesh resolutions from the archived data. The public figures support independent arithmetic. Full replay needs additional inputs.
- The records do not establish precisely which model or individual first challenged the assumption. Nor do they demonstrate that a successor can reconstruct the entire workflow unaided. Retain those limitations. Adjusting a score would do nothing to resolve them.

The [manifest](candidate.sha256) identifies the final reviewed materials. The applicant supplied the purpose, constraints, professional account and disclosure boundaries. Codex assisted with evidence collection, drafting, calculations and editorial review. The decision to submit remains with the applicant.
