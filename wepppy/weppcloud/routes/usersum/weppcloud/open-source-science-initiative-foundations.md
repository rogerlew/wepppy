# The means of discovery

*Discussion draft accompanying the [Open Source Science Initiative Charter](open-source-science-initiative-charter.md)*

## A question worth pursuing

Imagine a stream running brown through the first heavy rain after a fire. A year later, the hillsides are green again. Another storm comes through, and the stream runs brown once more.

Where did the sediment come from this time?

A soil scientist might look for bare ground beneath the new canopy. A hydrologist might ask how much sediment settled in the channel last year and how much this storm could have moved. Someone who walks the creek every day might know exactly when a gravel bar disappeared. Each has a reason to look more closely. Together they might think of an explanation that would have escaped any one of them.

Suppose we publish an estimate of the mass of sediment that left the watershed. Our reader now knows how much we think the stream carried. Can they find out which sources we considered? Can they use their knowledge of that gravel bar to challenge our explanation? Can they try a different one?

That last possibility is especially important to the Open Source Science Initiative (OSSI). **We want people to be able to pursue questions we never thought to ask.** The pleasure of discovery belongs as much to the person who makes the next observation as to the person who built the instrument.

## What we mean by science

Science is a method of inquiry through which we develop and test explanations of the world. Curiosity gives us a reason to begin. Imagination supplies possibilities. Reason and experience discipline our choice among them.

A field survey, a mathematical derivation, a computer program, and a paper can each contribute to the same inquiry. The scientific character of the work lies in what we ask, how we reason, what evidence we seek, and how we respond when the evidence surprises us. These practices are open to anyone. They take considerable care to do well.

### Reason and observation

By *rationalism* we mean a commitment to making assumptions explicit and following an argument wherever its consequences lead. By *empiricism* we mean that our accounts of the physical world must answer to observation and experiment. We draw on both traditions. Their interplay is often where discovery begins.

Consider a reach of our stream over the course of the second storm. Draw a boundary around the water and the loose sediment in the reach. Count the sediment that enters from upstream and the hillsides, the material newly eroded from the channel itself, and the sediment that leaves. If we have accounted for all sources and sinks, conservation of mass gives us a simple relationship.

> Sediment leaving the reach = sediment entering + fresh channel erosion + opening storage − closing storage.

Storage includes material on the bed and in suspension. A grain that settles and moves again inside the reach has crossed no boundary. Counting it as a new source each time it moves would inflate our estimate of supply.

The equation lets us see why a large sediment load at the outlet is compatible with a **gain** in bed storage. Fresh arrivals may have more than replaced what the flood carried away. Even a careful survey showing a net gain cannot tell us how many old deposits moved. We have learned something useful before collecting another sample. We now know what our proposed measurement can settle and what else we need to observe.

### Imagination, parsimony, and the choice of a test

Suppose two explanations fit the outlet record equally well. One attributes the load to recent hillslope erosion. The other allows the channel to store sediment through dry years and release it during floods. We could adjust the erosion rate in the first model or the pickup rate in the second until the two produce nearly identical totals.

Parsimony favors the simplest explanation adequate to the question and the evidence. Estimating a total for one storm and explaining a sequence of storms place different demands on an explanation. If the history of the channel matters, discarding that history for the sake of simplicity may discard the very process we set out to understand.

A productive next step is to find conditions under which the explanations give different answers. We could measure sediment entering and leaving the reach, survey the bed before and after a flood, and look for differences in the composition of the potential sources. We would ask how well those differences survive transport and whether our samples capture the rising flow. A result that both explanations predict gives us little reason to prefer either one.

This movement between ideas and evidence runs through George Box’s [*Science and Statistics*](https://doi.org/10.1080/01621459.1976.10480949). James Kirchner gives it particular force in hydrology in [*Getting the Right Answers for the Right Reasons*](https://doi.org/10.1029/2005WR004362). The model can help us decide what to measure next. The measurement can reveal a process we left out of the model.

### Falsifiability and the grounds for confidence

Falsifiability asks us to say what could count against an explanation. A claim that accounts equally well for every conceivable outcome gives us little guidance in designing a test. [Karl Popper’s account of scientific inquiry](https://plato.stanford.edu/entries/popper/) places particular weight on predictions that expose an idea to a real possibility of failure.

The form of the test depends on the claim. One reproducible counterexample can defeat a claim that a calculation conserves mass for every admissible input within a stated tolerance. A single unusually large flood may be entirely consistent with a probability distribution for annual floods. For that claim we need a test of the distribution, a suitable record, and an account of uncertainty.

When a prediction fails, we have usually tested several things together. The rainfall record, the surveyed channel geometry, the equations, their implementation, and the instrument at the outlet all enter the comparison. Finding which assumption failed is itself an investigation. A proposed explanation for the failure earns confidence by surviving a further test.

Confidence grows when an explanation succeeds in circumstances beyond those that first suggested it, especially when independent lines of evidence converge. A survey, a record of sediment transport, and a distinctive mineral found in the deposit might all point to the same source. Three estimates derived from the same sample share its blind spots.

This is the sense in which scientific knowledge is **tentative**. We can have very good reasons to trust a conclusion and still be able to say what would change our minds. We can be confident that sediment must be accounted for while remaining quite uncertain about its origin in a particular flood. We owe readers both judgments.

## The judgments we bring to inquiry

Why ask about sediment in this watershed? Why spend a season measuring short floods when annual totals are easier to obtain? Whose losses matter if our estimate is wrong?

Our values enter scientific work when we choose questions, allocate effort, decide which errors merit attention, and judge how much evidence is enough for a particular use. A land manager deciding where to send a survey crew can follow a promising lead. A community contemplating an expensive change to its water supply may reasonably ask for much stronger evidence. Heather Douglas examines this responsibility in [*Inductive Risk and Values in Science*](https://doi.org/10.1086/392855).

We value truthfulness, intellectual freedom, and public service. Those choices have consequences. A sponsor may bring an urgent question. A resident may recognize that our sampling missed the worst flood. A researcher may have spent years developing a theory that the new measurements call into doubt. Each has a legitimate interest in the inquiry. Each owes the others an honest account of the evidence, including the parts that run against their own interests.

Objectivity takes work. We can state how we selected sites, record what we expected before seeing a result, disclose changes of method, and give critics enough information to find errors we have missed. We can explain which parts of a recommendation follow from observations and which depend on judgments about acceptable risk.

We can agree to open the record of our study for quite different reasons. One of us regards it as a duty to the people who paid for the work. Another wants someone to find the mistakes we missed. A third believes that anyone should be free to study the stream. Here we draw on John Rawls’s idea of an [overlapping consensus](https://arxiv.org/abs/2001.09768). A charter can say what we owe one another and leave us free to differ about why.

## Independent judgment depends on other people

Few of us can assess a soil survey, a stream gauge, a numerical solver, and a statistical analysis with equal skill. It is reasonable to rely on others. What matters is whether we can follow the reasons for that reliance, discover its limits, and bring another judgment to bear.

A reviewer who knows the watershed may spot a missing source. A programmer may recognize an error in the way two routines exchange water. A field technician may know that the gauge moved halfway through the record. The opportunity to offer criticism matters most when someone will consider it, answer it, and correct the work when warranted. This is central to Helen Longino’s account of [criticism and the social dimensions of scientific knowledge](https://plato.stanford.edu/entries/scientific-knowledge-social/).

Peer review is one way of organizing that exchange. Editors can seek independent expertise, insist that authors answer objections, and improve the account that reaches readers. [*Hydrology and Earth System Sciences*](https://www.hydrology-and-earth-system-sciences.net/peer_review/interactive_review_process.html) gives readers a chance to examine the discussion among authors, referees, and other scientists. The reasons for a judgment can be as valuable as the judgment itself.

Publication, expert scrutiny, and empirical testing answer different questions. A paper may explain a method beautifully while leaving the behavior of a later software release unexamined. A short public report may establish a particular error beyond reasonable doubt and leave its prevalence unknown. We should ask of either work what was examined, by whom, how, and with what result.

The distinction matters for people as well. An engineer who proposes an explanation for a discrepancy, derives a prediction from it, and tests that prediction is engaged in scientific inquiry. We can judge the contribution by examining the argument and the test, whether we encounter them in a journal, a field notebook, or a software repository.

The same obligations follow us when we publish directly. Making a report available creates an opportunity for scrutiny. We must still seek informed criticism, credit those who contribute it, and make the response and any corrections easy to find. A reader should be able to tell when no independent examination has taken place.

## When two models agree and the water does not balance

The [Grand Lake investigation](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f2b18ef71606d7b2ea46d309cdddf3d2db71137/docs/work-packages/20261216_grand_lake_balance/package.md) illustrates the value of asking precisely what a test establishes. The example uses a synthetic storm, one hillslope, and one channel. In a controlled comparison, the Fortran and Rust implementations of WEPP-Forest agreed on the daily channel volumes and storage throughout the year. On the first day, both left a water balance residual of about −279.35 cubic meters.

The hillslope supplied a mean flow for each interval. The channel calculation treated successive means as if they were measurements at the ends of the interval. When the flow fell sharply, the calculation carried part of the earlier, higher flow forward. In one ten-minute interval the hillslope supplied about 8.81 cubic meters at the head of the channel. The calculation used about 284.29.

The investigators used the difference between the two ways of counting water to predict the size of the discrepancy. Their prediction came within 0.001 cubic meter of the first day’s residual. After the correction, a replay with the same inputs gave a residual of about +0.00046 cubic meter. The annual peak discharge was unchanged. A comparison confined to that peak would have missed the correction entirely.

Several judgments are now possible. The earlier implementations reproduced each other. The revised calculation better conserved water in this case. Whether it predicts the timing and magnitude of a flood in an actual stream remains a question for observations. A reader can accept all three judgments at once.

This distinction matters when choosing between models. Repeated failures of a necessary physical constraint under relevant conditions are good grounds to prefer an implementation that passes the same tests. State the boundary, inputs, tolerances, and range tested. Check numerical stability separately by examining the response to perturbations and changes in resolution. A stable calculation can consistently miscount water, and a calculation that closes its budget can put the flood on the wrong day.

The [National Academies’ account of reproducibility and replicability](https://doi.org/10.17226/25303) offers a useful further distinction. Repeating a computation with the same inputs helps establish what was done. Asking whether a finding holds with new data takes us further. In watershed modeling, that may mean holding back storms from calibration or testing the explanation in a basin with different soils, climate, and land use. How far we can extend the conclusion depends on what those tests cover.

## Why we choose open source

It is possible to pursue rigorous science in a laboratory open to very few people. Why, then, do we insist on open source?

Independent scrutiny gives us a scientific reason to share our work. A wider circle of investigators can find errors we missed and discover uses we never imagined. Suppose, though, that nobody outside our group ever improved our model. Would we still have a reason to share it?

We would. Someone might use the model to answer a question of great importance to their community and of little interest to us. They might spend a lifetime studying their stream for the pleasure of understanding it. They owe us no discovery in return.

> We hold that the freedom to pursue knowledge is intrinsically valuable, and that those who develop the means of discovery have a responsibility to extend that freedom to others.

The University of Idaho’s [Faculty-Staff Handbook, section 1320](https://www.uidaho.edu/policies/fsh/1/1320) connects a lasting disposition toward inquiry with the land-grant responsibilities of teaching, research, and service. It calls for the “preservation, advancement, and transmission of knowledge” and for making research results readily available to the people of Idaho. OSSI carries that purpose into computational science by sharing the means of discovery along with the results.

Consider what the person asking about the gravel bar needs from us. A freely available report lets them read our interpretation. Access to the source code lets them see how the model accounts for deposits. Permission to change the code lets them test a different explanation. Permission to redistribute their version lets a colleague examine the change and try it on another stream. Each freedom makes a different part of the inquiry possible.

For software we adopt the [Open Source Definition](https://opensource.org/osd) of the Open Source Initiative. The freedom to use, study, modify, and redistribute the software extends to people outside our institution and to purposes we may never have anticipated. The freedom to criticize our work is a broader commitment we make to one another. It belongs equally to the person who can write a new solver and the person who can point to a mark left by the flood.

Opening the code still leaves work to do. A reader needs intelligible documentation, examples they can run, and a way to trace a result back to its inputs. We publish our own scientific literature openly on the web. We identify the sources and terms of use of data, give credit to those who collected them, and explain any limits on sharing. When a private field record cannot be distributed, a public example may still allow someone to test the calculation. We say which conclusions they can check that way and which still depend on the private record.

### What we owe our critics

“I’d like to check that for myself.” We should welcome those words as readily as we speak them.

We borrow the idea of *zero trust* in one sense. No one’s standing puts a claim beyond examination. We can rely on a colleague’s judgment and still ask to see every step of a calculation. **We owe one another respect. Our claims have to earn confidence.**

We want a critic to understand our argument well enough to challenge it at its strongest. We owe them the same care. [John Stuart Mill](https://www.gutenberg.org/files/34901/34901-h/34901-h.htm) urged us to hear the case against our position from people who believe it. Before we answer, can we state their objection in terms they recognize? If we know of evidence that would strengthen their case, will we offer it?

Suppose we attribute most of the sediment in the second flood to the hillsides. A neighbor asks about the missing gravel bar. We have surveys from just before and after the flood. We can share them, help estimate how much material the stream removed, and ask together how much of it could have reached the outlet. We may be the people best equipped to help our neighbor find a flaw in our explanation.

Our neighbor asks where we took our samples. Both stations were downstream of the bar. Together we choose a third site just upstream. Before the next storm we each write down what we expect to see at the three stations and what would change our minds. The disagreement has already improved the study. John Dewey saw a habit essential to democratic life in our willingness to [conduct disputes as cooperative undertakings](https://hac.bard.edu/amor-mundi/community-conversations-john-dewey-excerpt-2012-10-03).

We owe those who challenge our work the same freedom of inquiry we claim for ourselves. They are free to devise their own tests, publish a competing explanation, and distribute a modified version of our software even if we decline to adopt their changes.

Consider three objections someone might raise about our study of the stream.

- **Science.** “The surveys show that material left the bar. How do you know it traveled all the way to the outlet?” We can look for deposits farther downstream and compare samples from the bar with sediment collected during the flood.
- **Process.** “You used the second flood to tune the model. Why count it again as an independent test?” We can show when and how we chose the parameters, correct the description of the test, and seek a fresh comparison.
- **Governance.** “Your team decides when a model is ready for public use. How can someone outside the team challenge the criteria you chose?” We owe an account of who made the decision, whose interests the criteria serve, and how people affected by the decision can argue for a change.

These objections call for different kinds of answers. The first calls for evidence from the stream. The second calls for a record of how we did the work. The third requires us to defend the exercise of authority. The same freedom protects a colleague who argues that we relied too heavily on AI, released a model too early, or gave too little weight to independent peer review. Our own charter is open to that scrutiny.

We can invite this kind of work by publishing a result with the strongest unresolved question and the evidence someone would need to pursue it. We can credit the contribution, link the objection to our response, and preserve any disagreement that remains.

## WEPPcloud as a scientific instrument

A watershed simulation begins well before the model runs. Someone draws the watershed boundary, selects a weather record, assigns soils and vegetation, and decides how hillslopes connect to channels. After the model runs, someone decides which flows to combine, which time intervals to compare, and what to put on a map. A change at either end can alter the answer a person takes away.

For this reason, we treat the whole WEPPcloud workflow as a scientific instrument. A useful account of a result connects the question, source data, preparation steps, model version, parameters, computations, and interpretation. With those connections in place, another person can change one assumption, repeat the analysis, and understand why the answer changed.

WEPPcloud-OSS is our proposed way to make that freedom practical across the workflow. We intend to use `cligen-rs` for weather generation and `wepp-forest-rs` for watershed modeling in place of their legacy counterparts. We will adopt only software that meets the Open Source Definition and phase out restricted components. Where reproducing earlier work depends on a legacy version, we will identify that dependency and preserve what we can share. A change of implementation deserves a record of what carried forward, what changed, and which results need reexamination.

Return to the gravel bar. The [WEPP-Forest channel model](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f2b18ef71606d7b2ea46d309cdddf3d2db71137/docs/usersum/channel-parameterization.md) can carry loose deposits from one year into the next. It starts a simulation with an empty store of loose sediment. A run beginning on the morning of the second flood would exclude the very deposits we wanted to study. The choice of a starting date has become part of the hypothesis.

Running a public service also involves choices about computing capacity, private projects, and experimental features. [Feature Maturity and Release Governance](feature-maturity-and-release-governance.md) addresses those choices. A limit on the jobs a person can submit to a shared server says little about the quality of a model. The freedom to run the software elsewhere matters precisely when the hosted service cannot meet a particular need.

## A public record that can grow and correct itself

We want a student to be able to follow an idea from the first puzzling observation through the competing explanations, the failed tests, the correction, and the evidence that survived. For that purpose WEPPcloud also serves as a repository of knowledge.

A working note can preserve a question. An investigation can isolate a mechanism by changing one part of a calculation at a time. A technical brief can explain a method. A release report can establish the behavior of a particular version. A field study can tell us how predictions compared with observations under stated conditions. Each contributes something worth preserving.

We will describe the quality of this evidence in terms readers can use. For each claim, what can someone reproduce? What did another person examine independently? Which observations went into calibration and which tested the result? Where did it fail? A single rank for an entire document would hide these differences. Even within the Grand Lake report, the evidence for the cause of the imbalance is much stronger than anything the example can tell us about flood prediction.

The same principle guides the proposed `wepp-forest-rs-usersum` documentation. A reader should be able to follow an equation from its physical assumptions and units into the code that implements it, for the version that produced a result. The current manual can evolve as the model develops. At each release we will preserve a dated edition, selectable by readers and software agents. A later discovery belongs beside the affected edition as a dated correction, with a link to the remedy. Necessary redactions and repairs should leave a visible record.

Suppose a later study used the original Grand Lake calculation. Did its authors rely on the annual peak or the daily water balance? A reader who finds that study first deserves to know about the error and which conclusions it affects. In a [preprint on scientific institutions that use AI agents](https://arxiv.org/html/2611.17114v1), Petter Törnberg proposes linking corrections to the later work that depends on a disputed claim.

**We preserve what we said at the time so that people can understand why our judgment changed.**

## Working with artificial intelligence

How do we learn from experience? How do we reason from what we know to something we have yet to observe? The study of these questions helped give rise to artificial intelligence. We now use what we have learned about inquiry to extend our capacity for discovery.

An AI agent can help translate a routine, derive a consequence of an equation, search a long record for counterexamples, and write the first test of a proposed explanation. A person working alone can now pursue more of the questions that arise in the course of an investigation. The same opportunity extends to a reader determined to challenge the result.

What makes this useful is the ability to check the work. In [software engineering](https://arxiv.org/abs/2310.06770), a proposed change can be exercised against a real codebase. In [formal mathematics](https://deepmind.google/blog/ai-solves-imo-problems-at-silver-medal-level/), a proof checker can verify a derivation against a stated proposition. In [software security](https://www.darpa.mil/news/2025/aixcc-results), an automated repair can be tested against the defect it seeks to correct. In each case someone still has to ask whether the test or proposition captures the problem that matters.

### A shared intellectual inheritance

We often ask how to align an AI agent with human purposes. What if, in learning to practice science, we began preparing ourselves to work with an agent long before we ever used one?

Consider the habit of keeping a laboratory notebook. We write down what puzzled us, what we expected to happen, what we tried, and why we changed our minds. We learn to make our reasoning clear to someone who was absent when we made those decisions. An AI agent is often just such a reader.

Our WEPPcloud work packages serve as these notebooks. Suppose an agent reads “flow” in one of them and takes it to mean an instantaneous rate. We meant an average over ten minutes. In explaining the mistake we discover that we never said which we meant. We amend the notebook and begin recording the interval whenever we describe a rate. A colleague and a different agent can now pick up the investigation without us. Where did the learning take place? Some of it survives in a habit we acquired and some in a record anyone can read.

Researchers studying [bidirectional human–AI alignment](https://www.microsoft.com/en-us/research/publication/position-towards-bidirectional-human-ai-alignment/) ask how people and systems adapt to one another. Adaptation can also make us more comfortable with an error. An agent can anticipate the explanation we favor. The more readily it supplies reasons in our favor, the more convincing our own idea can sound.

What, then, should guide us both? The scientific tradition that helped us build these systems offers common ground. The Charter invites people and AI agents to pursue discovery together across differences in disposition and philosophical outlook. We can ask [what duties go with the role](https://link.springer.com/article/10.1007/s11098-024-02249-w) we give an agent. A reviewer owes us a fair account of the strongest objection to our conclusion, even when we hoped for reassurance.

**The alignment we seek is reciprocal.** When we ask an agent to state its assumptions, consider a simpler explanation, or find evidence that would overturn its conclusion, we give it grounds to ask the same of us.

Suppose we ask an agent to reproduce the earlier program’s results at Grand Lake. It succeeds, and we conclude that the water balance is correct. The agent could do us a considerable service by asking, “If the hillslope supplied 8.81 cubic meters in those ten minutes, why did the channel calculation use 284.29?”

We may both have inherited the same mistake about what an interval mean represents. A second agent may repeat it. Counting the water independently at the channel boundary gives us a way to catch it. **Either of us can propose the test. Neither of us gets to decide how much water entered the channel.**

### The value of dissent

What would it mean to understand our stream? One of us might be satisfied with a model that reliably predicts how much sediment the next flood will carry. Another might still want to know what became of the gravel bar. **We can disagree about what counts as understanding and still agree on where to take the next sample.**

As AI makes it easier to produce analyses, the value of thoughtful human criticism grows. Imagine an agent comparing a hundred ways to estimate flood sediment loads. A field technician asks why every comparison begins on the day of the flood. That one question exposes an assumption shared by all one hundred analyses.

We have a choice about how to spend the time we save. We could run another hundred comparisons. We could also give the technician time to investigate, help recover the record of the first flood, and invite them to design a test while the answer is still open.

When we help a critic make the strongest possible case against our explanation, do we discover errors we would otherwise have missed?

Our tools also influence [which questions occur to us](https://www.nature.com/articles/s41586-024-07146-0). A walk along the creek may tell us which question is worth asking.

### Who can carry the inquiry forward?

An AI agent may be the first reader of our documentation. Suppose our neighbor asks a search engine, “Did your simulation account for sediment left by last year’s flood?” The answer comes back, “WEPP-Forest can carry deposits from one year to the next.” Every word is true. Our neighbor still needs to know when we started the run and how much loose sediment was on the bed that day.

Our user guide can explain why the starting date matters. The specification can say exactly how the model initializes the bed. The work package can give a reader two runs that differ in their starting dates. We want the person who asked the question to be able to follow the answer all the way back to a calculation they can change.

Even with every file open, a handful of people may still be the only ones who know how to direct the investigation. Some of the work we delegate gave us the practice we needed to acquire that judgment. In a [preprint on programmers learning an unfamiliar library](https://arxiv.org/abs/2601.20245), Judy Hanwen Shen and Alex Tamkin reported that programmers who used AI had more difficulty debugging code on average. Some ways of working with AI preserved learning.

What would an apprenticeship look like here? Give a newcomer the notebook up to the day we first noticed a discrepancy. Invite them to work with an agent, predict the size of the error, and devise a check of their own. Later, give them an unfamiliar case. Can they tell when to question the agent’s advice? Can they show us something we missed?

### Freedom to choose our instruments

The University of Idaho seeks to bring scholars into one community and assure them freedom in their academic work ([FSH 1320, E-2.a](https://www.uidaho.edu/policies/fsh/1/1320)). As we come to rely on AI, some of that freedom depends on who controls our instruments. If a provider withdraws a model, can our colleagues continue the work? Can a critic choose a different agent and pursue a question we would rather leave alone?

By *AI sovereignty* we mean the practical ability of a community to choose and change its tools, inspect the evidence, and continue an inquiry when a particular service or person is no longer available.

How much freedom should an agent have to question our instructions? In the daily work of maintaining WEPPcloud, we want an agent reviewing a release to be free to challenge even the criteria we gave it. The authority to publish the release is a separate matter. We [delegate authority](../../../../../AI_AUTHORITY_DOCTRINE.md) for particular tasks where competence has been demonstrated and [specify how to review and withdraw it](../../../../../AI_AUTHORITY_OPERATING_PRACTICES.md). We disclose material AI contributions and explain how we checked them. People remain accountable for the questions they pursue, the authority they delegate, and the conclusions they publish.

The companion research note [*Who can change whose mind?*](open-source-science-initiative-human-ai-inquiry.md) examines these ideas and proposes ways to test how well we prepare people to work with agents, support independent criticism, and pass an investigation on to others.

## The next question

Imagine the person who noticed the missing gravel bar opening our example, moving the start of the simulation back a year, and finding that the first storm changes our explanation of the second. They share both runs, a set of dated photographs, and a question about where to measure next. A class at the local school begins a record that will outlast our study.

That is how we hope to recognize success. Someone will ask a question we did not anticipate, discover something we missed, and leave the means of discovery richer than they found them.
