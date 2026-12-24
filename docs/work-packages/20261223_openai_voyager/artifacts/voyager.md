# A long-term scientific collaboration

[OpenAI Voyager](https://openai.com/index/voyager/) gives research organizations a way to work with emerging models on problems they have pursued over time. [My request](answer.txt) is early access through Voyager. Access itself would make this relationship worthwhile. The rest of this record explains the work I would bring to it.

## Why early access matters

I work on a live scientific system while the tools I use to maintain it are changing. I can recognize when an agent reproduces the expected answer by preserving a mistaken assumption. I can also be the person who supplied the assumption. I want a colleague capable of questioning it, tracing its consequences through the stack and leaving evidence I can check.

A model developer looking at a successful patch sees only the last step. I can share permitted examples of the original scientific question, the inputs that made a defect visible, the alternatives we rejected, the relevant human intervention and the eventual release decision. When a result fails under new conditions, I can relate the failure back to the original reasoning. Early access makes that feedback available while OpenAI is still shaping the model.

This connects to OpenAI’s work on [human oversight](https://openai.com/index/human-oversight-of-ai-research/), [scientific simulation](https://openai.com/index/using-codex-to-simulate-black-holes/) and [what coding evaluations miss](https://openai.com/index/separating-signal-from-noise-coding-evaluations/). WEPPcloud adds a sustained relationship with a practitioner who works on numerical methods, data preparation, interpretation, user experience and service reliability.

At Kamloops the alternative accounting reconciled much of the discrepancy. Accepting it as a complete explanation would have left an input error intact. This is the type of distinction I can bring back to OpenAI. A release record can identify the recommendation, the contradictory evidence and the resulting change. Where recorded, I can identify the model version and the human decision that redirected the work. The Kamloops notebooks do not establish which collaborator first identified that error, and they cannot isolate a model-version effect.

## What already exists

The [technical record](record.md) identifies which components have shipped, which have run together and where deployment is limited. The public platform supports watershed construction and analysis. The Rust model has releases. The climate generator has reference comparisons. A declarative build has produced an elevation data set on separate research infrastructure and survived archive restoration. Each claim has a different boundary.

I am responsible for the technical direction of the work described here. My [background in neuroscience and human factors](oversight.md) informs how I divide responsibility between agents and people. An agent can investigate, propose a correction and object to my reasoning. I remain answerable for what I approve. Independent criticism extends to the way that authority is assigned.

## What I intend to build

**An open modeling path.** WEPPcloud-OSS would use wepp-forest-rs and cligen-rs with openly licensed components. Declarative inputs would preserve enough information to rebuild a watershed and follow a result through every transformation. The historical record would identify dependencies that cannot be redistributed.

**A public repository of scientific knowledge.** Work packages serve as notebooks for agents. Specifications give humans and agents a shared account of intended behavior. User documentation explains assumptions, equations, inputs, units and interpretation. I want each release to preserve that documentation alongside implementation and corrections. Search and AI-mediated answers should lead back to the relevant version and its limitations. A working note, a verified software correction and a field comparison warrant different levels of confidence.

**Continuity across investigators and AI providers.** A critic should be able to run an alternative calculation, change a model and redistribute an improvement without needing my permission or continued access to my tools. The [OSSI foundations](https://github.com/rogerlew/wepppy/blob/f5bcd0323ab834c809a4fc97e3ab02b96e821439/wepppy/weppcloud/routes/usersum/weppcloud/open-source-science-initiative-foundations.md) explain why this freedom matters. The software grants apply to software we have the right to release. Data rights, private records and model access terms retain their own boundaries. No access to private deployments or user data is offered.

## Limits of the case

A capable individual can move quickly and still miss an assumption shared by every agent involved. More activity does not by itself establish a gain in judgment. I value the ability to revisit a decision, publish a correction, give critics credit and leave a record useful enough for someone else to carry the inquiry forward. That is the standard I would bring to a collaboration with OpenAI.
