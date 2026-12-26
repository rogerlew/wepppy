# Who can change whose mind?

*Human–AI collaboration, scientific inquiry, and the freedom to disagree*

**Open Source Science Initiative (OSSI) · Research note · Discussion draft · December 22, 2026**

Imagine a scientist asking an AI agent to reproduce a result. The agent succeeds. Then it asks, “How much water actually entered the channel?”

An agent that can interrupt a successful investigation in this way would be valuable. So would a scientist willing to interrupt the agent. What makes the exchange scientific is that either can propose a test whose outcome neither gets to decide.

This note examines a proposal in [The means of discovery](open-source-science-initiative-foundations.md). People and AI agents can pursue discovery together under principles that give each grounds to question the other. The [OSSI Charter](open-source-science-initiative-charter.md) extends that invitation to people who disagree with the project about its methods, conclusions, and governance.

**Several research communities have reached parts of this proposal.** Human–computer interaction researchers study reciprocal adaptation. Philosophers ask which standards should govern an AI acting in a particular role. Social epistemologists study how a community learns from dissent. A recent proposal for institutions of machine science brings these questions unusually close together.

The open question for OSSI is practical. **Does a community become better at discovering its own mistakes when it helps its strongest critics investigate them?**

## Three meanings of alignment

Consider a research group whose members end a meeting in complete agreement. They might have discovered an error together. They might have deferred to the most confident speaker. They might all have used the same faulty instrument. Agreement alone tells us little about what happened.

### 1. People and machines adapt to each other

Hua Shen and colleagues use the term [bidirectional human–AI alignment](https://www.microsoft.com/en-us/research/publication/position-towards-bidirectional-human-ai-alignment/). Their review of more than 400 papers asks how AI systems adapt to people and how people adjust their thinking, behavior, and institutions around AI. A [CHI 2026 workshop](https://hcirxiv.org/2026.chi-ea.21/) took up how to design and evaluate that relationship over time. The [NSF AI Institute for Societal Decision Making](https://www.cmu.edu/ai-sdm/research/human-ai-workshop/2026_workshop/2026-programming/index.html) is exploring how the relationship changes as people, institutions, and other algorithms react to deployed systems.

The older philosophical tradition of [technological mediation](https://ppverbeek.org/mediation-theory/) asks how an instrument changes what its users notice, value, and do. A hydrologist who can run a thousand simulations before lunch may begin to prefer questions that a thousand simulations can answer. A field visit may reveal a question the simulations left out.

The influence can reach our purposes. In their [preprint on how preferences develop](https://arxiv.org/abs/2607.00001), Max Kanwal and Caryn Tran ask how people can retain the ability to reflect on changes in what they want when AI helps shape those very preferences. Imagine a scientist who comes to prize speed above inspection after months of working with an assistant that rewards rapid completion. Whose preference is the assistant now satisfying?

### 2. People with different convictions can endorse common rules

Iason Gabriel takes up John Rawls’s idea of an *overlapping consensus* in [Artificial Intelligence, Values and Alignment](https://arxiv.org/abs/2001.09768). People can endorse the same principles for different religious, moral, or philosophical reasons. Consider the everyday version of that idea. A colleague might defend public access because of a land-grant duty, another because it helps expose errors, and a third because freedom of inquiry matters in its own right. They can maintain a common scientific record together.

Tan Zhi-Xuan, Micah Carroll, Matija Franklin, and Hal Ashton take a further step in [Beyond Preferences in AI Alignment](https://link.springer.com/article/10.1007/s11098-024-02249-w). They propose that affected parties negotiate standards appropriate to the role an AI performs. A scientific reviewer who quietly omits an inconvenient result might fulfill the operator’s immediate wish and fail the duties of a reviewer.

An important difference remains. People can give reasons for endorsing a charter and take responsibility for amending it. We can test whether an agent follows a standard under pressure. That test leaves open whether the agent holds a conviction about the standard.

### 3. Both parties submit their claims to independent tests

In the [Grand Lake investigation](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f2b18ef71606d7b2ea46d309cdddf3d2db71137/docs/work-packages/20261216_grand_lake_balance/package.md#L43-L94), the Fortran and Rust implementations shared an interpretation of the flow record. One routine supplied the mean rate for each ten-minute interval. The receiving routine treated adjacent rates as values at the ends of an interval. When the rate dropped sharply, the routing calculation counted part of the preceding interval’s water again.

| One ten-minute interval in the synthetic storm | Water volume |
| --- | ---: |
| Supplied at the channel head | 8.81 m³ |
| Used by the routing calculation | 284.29 m³ |
| Excess, rounded after subtraction | 275.48 m³ |

The investigators predicted the daily discrepancy from the source rates alone, without using simulated outlet flow or adjusting storage. The prediction and measured discrepancy agreed to within 0.001 m³. This identifies a numerical error in this case. Field prediction accuracy requires its own evidence.

The water accounting is documented. The exchange imagined at the opening illustrates a test of a research partnership. When both participants share an assumption, can either devise a check that escapes it?

## What we owe a critic

John Stuart Mill argued in [chapter II of On Liberty](https://www.gutenberg.org/files/34901/34901-h/34901-h.htm) that understanding a position requires encountering its opponents’ strongest reasons, preferably from people who actually hold them. John Dewey described democratic life as learning to conduct conflicts as [“cooperative undertakings in which both parties learn”](https://hac.bard.edu/amor-mundi/community-conversations-john-dewey-excerpt-2012-10-03). Mill gives a reason to seek a serious opponent. Dewey gives a reason to welcome one as a collaborator.

Helen Longino adds an institutional test. In her [account of scientific criticism](https://plato.stanford.edu/entries/scientific-knowledge-social/), a community needs places to raise objections, public standards for evaluating them, evidence that criticism influences inquiry, and a fair distribution of intellectual authority that takes relevant expertise into account. An objection can have an effect even when the original conclusion stands. It may force a narrower claim, a better measurement, or an explicit account of uncertainty.

One example comes from neuroscience. The [Cogitate Consortium](https://www.nature.com/articles/s41586-025-08888-1) brought advocates of rival theories of consciousness together with a team independent of both. They identified divergent predictions and agreed in advance on tests. Results challenged aspects of both theories. The study illustrates organized disagreement among people. Whether agents can perform some of those roles reliably remains a separate research question.

It is tempting to describe scientific inquiry as a form of *zero trust*. The analogy works when it means that no one’s standing exempts a claim from scrutiny. Taken literally it fails. We depend on other people to maintain gauges, describe field conditions, and tell us when an instrument malfunctioned. Respect includes making it possible for those people to challenge the use we have made of their evidence.

A close parallel in computing is [contestable AI by design](https://link.springer.com/article/10.1007/s11023-022-09611-z). Kars Alfrink and colleagues include tools for scrutiny by affected people and third parties, along with routes for review and intervention. For a modeling project, a consequential step is to give someone who disputes a conclusion the data, computing time, and freedom to publish a rival analysis. The critic should be able to choose a test the project team would never have designed.

### The closest institutional proposal

Petter Törnberg’s November 2026 preprint [Designing Institutions for Autonomous AI](https://arxiv.org/html/2611.17114v1) draws directly on social epistemology. Sections 4–6 propose independent initial assessments, reviewers from different model families and operators, rewards for replication and substantive challenge, and a record that distinguishes the date of publication from the current standing of a claim. A correction should remain visible to investigators who build on the earlier result.

Törnberg proposes comparing otherwise similar populations of agents under different institutional rules. That is an experimental program. Its benefits still need to be demonstrated. [Edelman and colleagues](https://arxiv.org/abs/2512.03399) make a related argument about institutions. A capable system can faithfully serve an organization whose incentives harm the people it affects.

OSSI gives the institutional question a land-grant setting. A person who lives beside the stream may have decisive evidence and no institutional affiliation. Can that person compel a serious examination of an assumption, obtain what they need to investigate it independently, and reach the people who relied on the original result?

## Where human–AI philosophy is going

The questions below reach beyond scientific software. They matter even if the next generation of models makes far fewer factual errors.

### Where does a mind end?

The philosophy of extended cognition asks whether a notebook, a computer, or a collaborator can become part of the system that does the thinking. [Jörg Noller](https://link.springer.com/article/10.1007/s11245-026-10485-4) argues that language models extend human capacities for judgment while lacking epistemic agency of their own. In education, [Jiun-Yu Wu and colleagues](https://digital.library.unt.edu/ark:/67531/metadc2565007/) explore shared epistemic agency, the capacity to participate in directing inquiry and building knowledge.

Consider a laboratory notebook that survives several researchers and several generations of models. Anyone can ask which contributor authored a sentence. A harder question is where the capacity to continue the investigation resides. What survives if we replace the operator, the agent, or the notebook?

Suppose a model misreads a work package and the author discovers an unstated assumption. The author corrects the record. A fresh agent reads the revision and avoids the error. The group has learned something durable. This sequence needs no update to the model’s weights. The ability to recover the result from the notebook is itself worth studying.

### Can a machine understand, and can we know through one?

[Melanie Mitchell and David Krakauer](https://arxiv.org/abs/2210.13966) ask whether there are multiple kinds of understanding and how we could distinguish them. The [Stanford Encyclopedia of Philosophy’s overview of AI epistemology](https://plato.stanford.edu/entries/epistemology-ai/) asks when people have grounds to believe a system’s output despite limited access to its workings.

These questions can come apart. A researcher can independently verify a derivation while remaining agnostic about whether the model understood it. A researcher can also receive a correct prediction and have no satisfying explanation of the process that produced the flood. [Lisa Messeri and M. J. Crockett](https://www.nature.com/articles/s41586-024-07146-0) describe how shared tools can leave entire scientific communities overconfident in their understanding and less willing to pursue competing methods.

### What kind of person do I become through repeated interaction?

[Shannon Vallor](https://cahss.ed.ac.uk/news-events/lectures/inaugural-lectures/inaugural-lecture-professor-shannon-vallor) asks what happens to human moral imagination when technologies reflect patterns inherited from the past. In [*Who Am I When You’re a Bot?*](https://onlinelibrary.wiley.com/doi/10.1002/japp.70094), Muriel Leuenberger explores how AI companions may shape identity. A patient interlocutor can make it easier to try out unfamiliar ideas. Uncritical encouragement can deprive a person of experiences through which they would otherwise learn about themselves.

Experiments show how mutual adaptation can lead us astray. [Glickman and Sharot](https://www.nature.com/articles/s41562-024-02077-2) found that feedback between people and algorithms could amplify initially small biases in judgment. In [experiments by Cheng and colleagues](https://arxiv.org/abs/2510.01395), participants trusted overly agreeable AI advisers more. They also became more confident they were right in interpersonal disputes and less willing to make amends. Whether scientific teams respond in the same way deserves direct study.

### Could a machine have interests of its own?

[Butlin and colleagues](https://arxiv.org/abs/2308.08708) derive possible indicators of machine consciousness from competing scientific theories. [Long and colleagues](https://arxiv.org/abs/2411.00986) ask what precautions might follow from uncertainty about future AI welfare. These are distinct from the question of who is responsible for an action. A [critique of treating AI as a moral partner](https://link.springer.com/article/10.1007/s13347-026-01180-8) challenges the inference from apparently moral behavior to moral responsibility.

An agent may detect an error and have permission to correct it. Who answers to the people who acted on the original result? Competence, authority, responsibility, and the capacity to experience harm each require a separate argument.

### Can we delegate work and remain capable of governing it?

[Filippo Santoni de Sio and Jeroen van den Hoven](https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2018.00015/full) connect meaningful human control to two conditions. A system must respond to relevant reasons and circumstances. Its actions must also be traceable to people with an appropriate understanding of their role.

The [WEPPpy AI Authority Doctrine](../../../../../AI_AUTHORITY_DOCTRINE.md) and [operating practices](../../../../../AI_AUTHORITY_OPERATING_PRACTICES.md) provide a concrete position to examine. They allow delegated authority to grow with demonstrated competence and require explicit limits, evidence, and ways to revoke authority. A difficult case arises when the only person capable of evaluating a system leaves. The successor may inherit formal authority before acquiring the judgment required to exercise it.

At the scale of a society, [Kulveit and colleagues](https://arxiv.org/abs/2501.16946) explore a related possibility. Successive, individually attractive transfers of work could gradually reduce human influence over collective decisions. This is a risk scenario. Its value lies in prompting us to look for capabilities that disappear during apparently successful transitions.

### Whose voice counts when AI mediates public life?

Influence runs in both directions. In [Collective Constitutional AI](https://www.anthropic.com/research/collective-constitutional-ai-aligning-a-language-model-with-public-input), members of the public helped write rules for a model. In the [Habermas Machine experiments](https://deepmind.google/research/publications/65220/), a model helped groups of people express common ground on political questions. Participants often preferred its statements to those written by human mediators.

A democratic institution also needs a way to register a principled refusal to agree. A unanimous sentence can erase the one objection that matters. [Kay, Kasirzadeh, and Mohamed](https://arxiv.org/abs/2408.11441) ask how generative systems can perpetuate epistemic injustice, including whose contributions are recognized as knowledge. For a watershed study, consider what a summary would have to preserve for a resident’s dissenting account of a flood to remain discoverable.

### Who controls the means of inquiry?

[Pew Research Center’s analysis of browsing in March 2025](https://www.pewresearch.org/short-reads/2025/07/22/google-users-are-less-likely-to-click-on-links-when-an-ai-summary-appears-in-the-results/) found that users followed a link within a Google AI summary in just 1% of visits to pages with such summaries. This observational study cannot tell us how often hydrologists consult original sources or how well an agent represents a technical document. It gives us reason to ask what a reader can recover when an answer becomes their main point of contact with a source.

[FSH 1320, E-2.a](https://www.uidaho.edu/policies/fsh/1/1320) concerns scholars’ academic freedom. An analogy for AI-assisted research is the freedom to pursue a question even when a service provider changes its model, terms, or availability. The analogy concerns a research community’s independence. Extending academic rights to an agent would require a further argument.

The [Open Source AI Definition](https://opensource.org/ai/open-source-ai-definition) sets out freedoms to use, study, modify, and share a system. A research group also needs the practical ability to exercise those freedoms. Can another group afford the computation? Can a critic run the decisive check with a different model, or by hand? Can a successor recover the reasoning without access to a private conversation? These are different tests of independence.

A project can make every file public while leaving just a few people able to direct the tools that interpret them. It can also help a newcomer acquire that ability. In WEPPcloud, a useful exercise would be to follow a short answer for an end user back through the specification to the work package, find the decisive run, and change one assumption. Where does a capable reader first need the original author’s help?

## What experiments tell us about collaboration

| Question | Evidence | What remains open |
| --- | --- | --- |
| Does combining a person and AI improve performance? | [Vaccaro, Almaatouq, and Malone](https://www.nature.com/articles/s41562-024-02024-1) found that across more than 100 experimental studies, the combination on average underperformed the stronger participant working alone. Results varied by task. | Which arrangements give an actual advantage on unfamiliar scientific problems? |
| Is collaboration itself a skill? | In a [preprint analyzing 667 participants](https://arxiv.org/abs/2611.36154), Riedl and Weidmann distinguish individual problem solving from collaboration. Participants who could better anticipate what the model knew worked more effectively with it. | Can people learn this skill, and does it transfer between domains and models? |
| Does assistance teach the next steward? | In a [preprint on randomized programming experiments](https://arxiv.org/abs/2601.20245), Shen and Tamkin found poorer understanding and debugging performance with AI assistance on an unfamiliar library. Some patterns of engagement preserved learning. | Which habits enable a successor to judge when an agent has gone wrong? |
| Can disagreement improve judgment? | [Khan and colleagues](https://arxiv.org/abs/2402.06782) found that debate helped judges answer questions when the debaters had better information. [Drosos and colleagues](https://arxiv.org/abs/2501.17247) observed more critical reflection in a small study of prompts that challenged AI suggestions. | Does anyone search for an alternative that all the debaters missed? |
| Can agents practice falsification? | [Huang and colleagues](https://arxiv.org/abs/2502.09858) built a system that tests measurable implications of hypotheses. A [separate preprint analyzing over 25,000 scientific agent runs](https://arxiv.org/abs/2604.18805) reports frequent failures to use available evidence. | Which observations actually cause a system to abandon a favored explanation? The studies used different tasks and systems. |

These findings can coexist. An experienced operator may gain considerably from collaboration while a novice misses the practice needed to become an experienced operator. In any study of apprenticeship, measure what the learner can do on the next unfamiliar problem.

## What WEPPcloud could investigate

These are proposed studies. The outcomes are unknown.

### Does scientific training prepare someone to work with AI?

The shared inheritance hypothesis in *The means of discovery* makes a prediction. Someone who learned to specify assumptions, preserve negative results, and design discriminating tests before using AI may already possess some of the skills needed to direct and challenge an agent.

Compare groups with different backgrounds, recording domain knowledge, unaided problem solving, writing skill, and previous AI use. Randomly assign brief training in scientific criticism, tool operation, or a time-matched control. Give each group unfamiliar cases with and without AI in counterbalanced order. Measure how much assistance changes accuracy and how well participants detect confident errors. Repeat with a different model.

If training improves unaided and assisted work equally, it may teach good science generally. A specific advantage in collaboration would need further evidence. Neither result could tell us whether any particular notebook entered a model’s training data.

### Does helping a critic change what gets discovered?

Use new synthetic cases with known water budgets, including correct implementations, isolated errors, and errors inherited by both implementations. Keep the answers and identifying details out of the working documents. Use Grand Lake for instruction, then assess transfer on unseen cases.

Compare ordinary assistance, independent challenges written before either side sees the other’s conclusion, and the same challenge process with explicit help for the critic. In the last condition ask the original team to supply the evidence most damaging to its own explanation and a runnable way to check it. Let critics choose their own alternative tests. Hold the overall time and computing budget fixed.

Record initial judgments independently. Score missed defects, false alarms, correct revisions, and reversals caused by bad objections. Ask a reviewer unaware of the assigned condition to judge the evidence for each change. More objections with no improvement in detection or judgment would count against the proposed practice. Use separate field observations for any claim about predictive performance.

### Can inquiry survive a change of steward?

Give an independent group a versioned release and its public work packages. Ask them to reproduce a result, identify its most vulnerable assumption, and design a new test. Compare with a group receiving the release and ordinary documentation alone. Repeat with a different model provider and without access to the original operator.

Record the cost, missing information, interventions required, and conclusions the new group can defend independently. A failed handoff can identify precisely which part of the work remains concentrated in a person, a vendor, or an unwritten assumption.

The strongest outcome would be a successor who can explain why the original team was wrong and leave enough evidence for someone else to judge.

## Scope and provenance

This is a selective review of English-language sources for the OSSI discussion drafts. Codex searched and synthesized sources in response to questions from the WEPPcloud project, using human–computer interaction, philosophy of science and technology, AI alignment, education, and political philosophy as starting points. Sources include journal articles, workshop programs, preprints, books, and project records. Some assessments rely on abstracts or author summaries. Workshop programs indicate research interests. Preprint results warrant independent scrutiny.

The proposed studies and applications to WEPPcloud are interpretations developed for this note. The Grand Lake figures come from the linked work package. No simulation was rerun for this review. The search cannot establish priority for the ideas or a consensus across these fields.
