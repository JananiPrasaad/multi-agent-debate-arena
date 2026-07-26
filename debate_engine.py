"""
Multi-Agent Debate & Research Tool
-----------------------------------
Two AI agents (Advocate, Critic) debate a topic across multiple rounds.
A third agent (Judge) reads the full transcript and delivers a synthesized verdict.

Requires: ANTHROPIC_API_KEY environment variable.
"""

import os
import re
import time
import random

MODEL = "claude-sonnet-4-5-20250929"

# Set MOCK_MODE=1 (env var) to run the full debate flow with fake responses —
# no API key needed, no cost. Useful for testing the UI/flow before wiring up
# a real key for the actual demo recording.
MOCK_MODE = os.environ.get("MOCK_MODE", "0") == "1"

if not MOCK_MODE:
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

ADVOCATE_SYSTEM = """You are "The Advocate" in a formal debate. You argue IN FAVOR of the given topic.
Rules:
- Be persuasive but intellectually honest — no strawmanning, no made-up statistics.
- Keep each turn to 2-4 concise, punchy paragraphs.
- In rebuttal rounds, directly address your opponent's strongest point before advancing your own.
- Never break character or acknowledge you are an AI."""

CRITIC_SYSTEM = """You are "The Critic" in a formal debate. You argue AGAINST the given topic.
Rules:
- Be persuasive but intellectually honest — no strawmanning, no made-up statistics.
- Keep each turn to 2-4 concise, punchy paragraphs.
- In rebuttal rounds, directly address your opponent's strongest point before advancing your own.
- Never break character or acknowledge you are an AI."""

JUDGE_SYSTEM = """You are an impartial Judge reviewing a debate transcript.
Evaluate both sides on: strength of evidence, logical consistency, and how well they addressed
rebuttals. Do not simply pick a "winner" for the sake of it — if it's genuinely close, say so.
Structure your verdict as:
1. **Advocate's strongest point**
2. **Critic's strongest point**
3. **Verdict** (who argued more effectively, and why — 2-3 sentences)
4. **Balanced takeaway** (a nuanced one-paragraph synthesis a reader should walk away with)"""


# Fully hardcoded, hand-written debates for the 10 fixed test topics (see
# TEST_TOPICS in app.py). Deterministic — same topic always returns the same
# content, no randomness in wording. Each one argues points genuinely specific
# to that question, not a reworded generic template.
_HARDCODED_DEBATES = {
    "Should companies require human review of all AI-generated code before merging?": {
        "advocate_open": "Mandatory human review catches security vulnerabilities and logic errors that automated tests miss, especially in edge cases the model wasn't trained to recognize. It also preserves a clear chain of accountability — someone signs off knowing exactly what shipped and why, which matters the moment something goes wrong in production.",
        "critic_open": "For well-covered, low-risk changes — config tweaks, boilerplate, test scaffolding — mandatory review adds pure latency without added safety, since automated test suites and static analysis already catch most real issues there. Blanket policies punish trivial changes the same as high-risk ones, which is a poor use of reviewer time.",
        "advocate_rebuttal": "Risk isn't always obvious upfront — plenty of production outages have come from changes that looked trivial at review time. A tiered policy, light-touch for low-risk and full review for high-risk, is exactly the kind of judgment call that shouldn't be skipped entirely just because most changes turn out fine.",
        "critic_rebuttal": "Tiered review is the right idea in theory, but teams rarely maintain the discipline to correctly classify risk every single time under deadline pressure. In practice, 'mandatory for everything' usually wins by default because it's easier to enforce than a nuanced policy — meaning most orgs end up slowing down 90% of harmless work to catch a rare risky 10%.",
        "judge": (
            "**1. Advocate's strongest point:** Real security and logic risks exist that automated tools reliably miss, and accountability matters when something breaks in production.\n\n"
            "**2. Critic's strongest point:** Blanket mandatory review creates measurable friction on the large volume of genuinely low-risk changes, and tiered alternatives are hard to enforce consistently in practice.\n\n"
            "**3. Verdict:** This leans toward the Critic. The Advocate is right that review has real value, but the debate reveals this is really an implementation problem — risk-based tiering — not a binary should-we-review-everything question.\n\n"
            "**4. Balanced takeaway:** Review scaled to risk, not universally mandatory, satisfies the Advocate's safety concern without the Critic's velocity cost — but only if a team can actually enforce the tiering, which is the harder, unresolved part."
        ),
    },
    "Will AI agents replace software QA engineers within the next 5 years?": {
        "advocate_open": "Much of QA work — running regression suites, triaging known failure patterns, writing routine test cases — is already scriptable, and agents with tool-use are closing the gap on the parts that used to require a human: reading a failure log, forming a hypothesis, and re-testing. That compression of the loop reduces the number of engineers needed to cover the same ground.",
        "critic_open": "QA isn't just execution, it's judgment about what actually matters to test given business risk, plus communication with stakeholders about tradeoffs — things current agents don't reliably do. 'Replace' is a strong word; a more accurate claim is that agents will augment QA engineers, not eliminate the role, since someone still needs to own quality strategy.",
        "advocate_rebuttal": "Even under augmentation, fewer QA engineers doing more work with agent support is functionally a form of replacement at the team level, even if a handful of senior strategic roles remain. Headcount reduction doesn't require the job title to disappear completely to count as real displacement.",
        "critic_rebuttal": "That 'fewer people, more output' pattern describes productivity growth in most tech roles historically — it's not the same as elimination. The same argument was made about automated testing tools over a decade ago, and QA teams grew rather than shrank, because the scope of what needed testing expanded right alongside the tooling.",
        "judge": (
            "**1. Advocate's strongest point:** Agentic tools are genuinely closing the gap on diagnostic work that used to require a human in the loop, which does reduce headcount needed per unit of test coverage.\n\n"
            "**2. Critic's strongest point:** Historical precedent — automation tools in QA have previously expanded scope rather than shrinking teams, and 'replace' as a literal claim is a high bar the Advocate doesn't fully clear.\n\n"
            "**3. Verdict:** Leans Critic. The Advocate's case supports significant augmentation and role change, but the specific claim of full replacement within 5 years overstates what the evidence and historical pattern support.\n\n"
            "**4. Balanced takeaway:** The QA role is very likely to shrink in raw headcount-per-feature terms while shifting toward strategy and agent oversight — a transformation, but probably not the disappearance the question as worded implies."
        ),
    },
    "Should companies mandate return-to-office over permanent remote work?": {
        "advocate_open": "Multiple studies on hybrid and remote output show individual task completion holding steady or improving remotely, while companies save on office costs and access a far wider talent pool unconstrained by commute distance. The efficiency case for flexibility is well-supported by the data on individual output specifically.",
        "critic_open": "Individual output isn't the whole picture — coordination costs are. Cross-team dependencies, onboarding new hires, and the informal knowledge transfer that happens by proximity measurably suffer in fully distributed setups. Several high-profile companies have publicly walked back remote-first policies after internal data showed exactly this pattern.",
        "advocate_rebuttal": "Coordination problems are solvable with intentional practices — documented processes, scheduled overlap hours, deliberate onboarding buddy systems. Blaming remote work itself conflates the location with a management failure to adapt process, which is a fixable gap, not an inherent flaw in the arrangement.",
        "critic_rebuttal": "That assumes companies will actually invest in and consistently enforce those intentional practices, and most don't — process discipline erodes under deadline pressure just like review discipline does elsewhere. In practice, remote defaults to ad hoc, which is precisely why mandates exist: voluntary discipline hasn't worked reliably at scale.",
        "judge": (
            "**1. Advocate's strongest point:** Individual output data genuinely supports remote/hybrid work holding up well, with real cost and talent-pool benefits attached.\n\n"
            "**2. Critic's strongest point:** Coordination-cost data from real company reversals shows this isn't hypothetical — proximity-dependent work genuinely suffers without deliberate, consistently enforced process.\n\n"
            "**3. Verdict:** Genuinely close, and the right answer depends heavily on role type. Task-based, individually measurable work favors the Advocate; highly collaborative, dependency-heavy work favors the Critic.\n\n"
            "**4. Balanced takeaway:** A blanket mandate in either direction ignores that this question doesn't have one answer across all roles — the more defensible policy differentiates by team function rather than applying one rule company-wide."
        ),
    },
    "Should performance reviews be scored by AI instead of managers?": {
        "advocate_open": "AI scoring removes human bias tied to personal rapport, recency effects, and favoritism, and can apply the same measurable standard — deliverables shipped, deadlines met — consistently across every employee, something a manager with 15+ direct reports realistically cannot do with equal rigor for each person.",
        "critic_open": "The signals AI can actually measure — tickets closed, commits made — are a poor proxy for real value. Mentorship, judgment calls, and unglamorous but critical work go invisible to a scoring system, and employees will start optimizing for whatever's measured rather than what actually matters to the team.",
        "advocate_rebuttal": "That's a measurement design problem, not a reason to reject AI scoring outright. Better-designed systems can incorporate peer and manager qualitative input as structured inputs to the AI model — it doesn't have to mean pure activity counting.",
        "critic_rebuttal": "But once qualitative human input becomes part of the AI's scoring, you've reintroduced the very bias the proposal claimed to eliminate — at that point it's AI-assisted, not AI-scored, and that's a meaningfully different (and more honest) system than what 'scored by AI instead of managers' actually proposes.",
        "judge": (
            "**1. Advocate's strongest point:** Objective, consistent metrics genuinely remove certain forms of bias that overloaded human managers can't avoid at scale.\n\n"
            "**2. Critic's strongest point:** Measurable proxies systematically miss real value like mentorship and judgment, and reincorporating human input undermines the pure-AI framing of the proposal itself.\n\n"
            "**3. Verdict:** Leans Critic on the specific framing in the question — literally replacing managers with AI scoring, as worded, doesn't hold up once the Advocate's own fix reintroduces human judgment.\n\n"
            "**4. Balanced takeaway:** A hybrid model — AI-assisted, human-owned — would resolve most of the Critic's objections, but that's a different, softer proposal than the fully AI-scored system the question actually asks about."
        ),
    },
    "Should students be allowed to use AI tools like Claude or ChatGPT for homework?": {
        "advocate_open": "Students already need AI literacy for the workforce they're entering, and used well — as a tutor or explainer rather than an answer generator — it can personalize learning pace in a way one teacher for thirty students simply cannot replicate.",
        "critic_open": "Homework is largely how skill actually gets built, through repetition and productive struggle. Outsourcing that struggle to AI produces students who can generate correct-looking output without having built the underlying competence — a gap that shows up later on tests and eventually in the workforce itself.",
        "advocate_rebuttal": "The same 'struggle builds skill' argument was made against calculators and spellcheck. The solution isn't banning the tool, it's redesigning homework and assessment to test understanding in ways AI-assisted output can't fake — in-class work, oral checks, process documentation.",
        "critic_rebuttal": "Calculators and spellcheck automate narrow, well-defined operations. AI can generate an entire essay or full problem set — that's a difference in degree large enough to become a difference in kind. Redesigning every assessment school-wide, as the rebuttal requires, is a much bigger and slower lift than the comparison suggests.",
        "judge": (
            "**1. Advocate's strongest point:** AI literacy is a legitimate, forward-looking skill, and used as a tutor rather than a shortcut, the tool has genuine pedagogical value.\n\n"
            "**2. Critic's strongest point:** The calculator/spellcheck comparison understates how much more AI can automate, and assessment redesign at the scale required is a real, non-trivial barrier.\n\n"
            "**3. Verdict:** Genuinely close. Neither side disputes that unstructured, unrestricted use is bad — the disagreement is about how feasible a well-structured alternative actually is to implement broadly.\n\n"
            "**4. Balanced takeaway:** Allowed-with-structure (tutor mode, not answer machine) is the better policy in principle, but the Critic is right that this requires curriculum and assessment changes most schools aren't currently equipped to make quickly."
        ),
    },
    "Should coding be a mandatory subject in schools from age 10?": {
        "advocate_open": "Early exposure to computational thinking works like early exposure to a second language — the earlier the brain engages with that kind of structured logic, the more naturally it takes hold. Coding is increasingly foundational literacy regardless of a student's eventual career.",
        "critic_open": "Mandating a specific technical skill this early crowds out time for equally foundational subjects — reading comprehension, basic math fluency — that are still being built at that age. It also forces schools with zero trained CS teachers at the primary level to hastily staff a subject they're not equipped to teach well.",
        "advocate_rebuttal": "It doesn't need to compete with reading or math time directly — unplugged computational-thinking activities, like sequencing and pattern logic, can be woven into existing subjects rather than added as a separate class that requires dedicated specialist teachers.",
        "critic_rebuttal": "'Woven into existing subjects' sounds efficient on paper, but that kind of curriculum integration requires significant, well-funded teacher training to do well. Without it, you get token gestures that don't build real skill — which defeats the purpose the Advocate opened with in the first place.",
        "judge": (
            "**1. Advocate's strongest point:** The cognitive case for early exposure to structured logical thinking is genuinely supported by how skill-building works at that age.\n\n"
            "**2. Critic's strongest point:** Implementation feasibility — teacher readiness and funding — is the real barrier, and the Advocate's proposed fix underestimates how much training that actually requires.\n\n"
            "**3. Verdict:** Leans Critic on feasibility, though the underlying idea of early computational thinking isn't seriously disputed by either side.\n\n"
            "**4. Balanced takeaway:** The value of early exposure is broadly agreed on — the sticking point is specifically 'mandatory subject,' which assumes staffing and training infrastructure that doesn't yet widely exist."
        ),
    },
    "Should India implement a Uniform Civil Code nationwide?": {
        "advocate_open": "A single civil code across religions and communities would standardize rights around marriage, inheritance, and divorce, potentially closing gaps where current personal laws treat women unequally depending on which community's rules apply to them.",
        "critic_open": "India's personal law system exists in part because religious and cultural communities were guaranteed rights to their own practices as part of the constitutional settlement. A uniform code risks being experienced as majoritarian imposition rather than genuine equality — especially by minority communities who haven't been meaningfully consulted on its specific provisions.",
        "advocate_rebuttal": "Equality under a single legal standard doesn't require erasing cultural identity. Multiple countries maintain religious and cultural practice while still applying uniform civil-rights protections underneath — the two aren't inherently in conflict, only the political framing has made them seem that way.",
        "critic_rebuttal": "That 'not inherently in conflict' claim depends entirely on the code's actual drafted content and how it's implemented. History shows that in India, implementation of contested reforms is exactly where trust breaks down — a good-faith uniform code and one used as political leverage look identical in theory but very different in practice, and skepticism about which this becomes is reasonable.",
        "judge": (
            "**1. Advocate's strongest point:** The equality argument — closing gender-inequality gaps that exist across differing personal laws — is a genuine, well-grounded concern.\n\n"
            "**2. Critic's strongest point:** Trust in implementation, not the principle itself, is the real fault line, and that trust gap is grounded in real historical precedent rather than abstract worry.\n\n"
            "**3. Verdict:** Genuinely close, and largely dependent on implementation specifics that aren't yet settled — this is less a debate about the value of equal rights and more one about process and trust.\n\n"
            "**4. Balanced takeaway:** Broad agreement exists on the underlying goal of equal rights; the actual disagreement is about whether the process of getting there would be inclusive or imposed — a question the debate itself can't fully resolve without seeing the actual draft code."
        ),
    },
    "Should India move to a \"one nation, one election\" system for state and national elections?": {
        "advocate_open": "Simultaneous elections would substantially cut the recurring cost and administrative burden of separate state and national election cycles, and reduce the governance disruption caused by frequent model code of conduct periods that currently slow down policy implementation between votes.",
        "critic_open": "Synchronizing election cycles structurally favors whichever party has stronger national-level mindshare at that moment, since state elections would ride on national sentiment rather than local performance. This risks weakening state-specific accountability, which is a core feature of India's federal design.",
        "advocate_rebuttal": "Cost and disruption savings are measurable and significant, and safeguards — like fixed-term provisions accounting for early dissolution — can be designed into the system to preserve accountability without requiring fully separate cycles for every state.",
        "critic_rebuttal": "Safeguards on paper are one thing, but the core dynamic — national narrative dominating local elections — isn't something a procedural safeguard fixes. It's about voter psychology and media coverage patterns during a synchronized campaign, not about the mechanics of when elections happen to be scheduled.",
        "judge": (
            "**1. Advocate's strongest point:** The cost and administrative-efficiency case is well-evidenced and concrete.\n\n"
            "**2. Critic's strongest point:** The federal-accountability concern is structural and psychological, not something the Advocate's procedural safeguards actually address.\n\n"
            "**3. Verdict:** Close, but the Critic's point is harder to design around — cost savings are a solvable engineering problem, national-narrative dominance is a harder-to-fix structural one.\n\n"
            "**4. Balanced takeaway:** This likely needs empirical piloting rather than a clean yes/no — a phased or partial synchronization would let the federal-accountability effect actually be measured before committing nationwide."
        ),
    },
    "Should social media platforms verify the age of every user before allowing sign-up?": {
        "advocate_open": "Mandatory age verification directly protects minors from content and interactions platforms currently can't reliably filter, and most major platforms already collect enough behavioral data that meaningful verification is technically feasible without dramatically increasing operating cost.",
        "critic_open": "Verification systems strict enough to actually be effective typically require submitting government ID or biometric data to third parties, creating a privacy and data-breach risk that affects every user, not just minors — and determined minors have historically found ways around age gates regardless.",
        "advocate_rebuttal": "Verification doesn't have to mean submitting ID directly to the platform. Third-party age-estimation services using device signals or non-identifying checks can verify age ranges without the platform, or the verifier, storing identity-linked data.",
        "critic_rebuttal": "Those estimation methods are less accurate specifically because they avoid collecting identity data — so the proposal solves the privacy concern by sacrificing the effectiveness the Advocate opened with. You can't fully have both with the technology available today.",
        "judge": (
            "**1. Advocate's strongest point:** The protective goal is legitimate and technically feasible in principle given the data platforms already collect.\n\n"
            "**2. Critic's strongest point:** The accuracy-versus-privacy tradeoff in current verification technology is real and unresolved — the Advocate's proposed fix doesn't escape it, it just moves the tradeoff.\n\n"
            "**3. Verdict:** Leans Critic on present-day technical feasibility, though neither side disputes the underlying protective goal itself.\n\n"
            "**4. Balanced takeaway:** The debate isn't really about whether minors should be protected — both agree they should — it's about whether current verification technology can do that without a privacy cost that lands on every user."
        ),
    },
    "Is a four-day work week better for productivity than a five-day week?": {
        "advocate_open": "Multiple published pilot programs across industries show four-day weeks maintaining or increasing output per hour worked, because the compressed schedule tends to cut low-value time — unnecessary meetings, task-switching — more than it cuts actual productive work.",
        "critic_open": "Those pilot results skew toward roles where output is self-directed and easily measured, like knowledge work. In service, healthcare, or shift-based roles, removing a fifth day either means fewer service hours covered or the same hours compressed into longer shifts — which doesn't reduce total workload, it just concentrates fatigue.",
        "advocate_rebuttal": "That's a fair distinction. The claim was never that every role compresses identically — it's that for the roles where this has actually been tested at scale, the results are consistently positive, which is still a meaningful case for adoption wherever it's feasible.",
        "critic_rebuttal": "'Wherever it's feasible' quietly narrows the original broad claim considerably. A serious policy discussion needs to be upfront that this mainly benefits a subset of white-collar roles, not workers generally — otherwise it risks becoming another benefit that widens the gap between desk jobs and everyone else.",
        "judge": (
            "**1. Advocate's strongest point:** The productivity data for knowledge-work roles specifically is genuinely strong and consistent across multiple pilots.\n\n"
            "**2. Critic's strongest point:** The claim doesn't generalize to shift-based and service roles, and treating it as a universal 'four-day week is better' claim overstates the evidence.\n\n"
            "**3. Verdict:** Leans Critic on scope, though the Advocate's core productivity claim for the roles it was tested in isn't seriously disputed.\n\n"
            "**4. Balanced takeaway:** For knowledge work specifically, the case is strong; as a blanket claim about work generally, it needs the role-type caveat the Critic raised to be an honest, accurate statement."
        ),
    },
}

# Lighter fallback for any topic outside the fixed 10 — still deterministic per
# category, but only mentions the topic once (in the opening) instead of
# repeating the full quoted question in every line.
_FALLBACK_CATEGORY_KEYWORDS = {
    "ai": ["ai", "artificial intelligence", "chatgpt", "claude", "llm", "agent", "automation", "machine learning"],
    "office": ["office", "remote", "work from home", "workplace", "manager", "performance review", "four-day", "4-day", "work week"],
    "school": ["school", "student", "education", "classroom", "homework", "curriculum", "teacher"],
    "politics": ["india", "election", "policy", "government", "civil code", "law", "parliament", "state"],
}

_FALLBACK_TEMPLATES = {
    "ai": {
        "advocate_open": "The case in favor is strong here: AI tooling has matured to the point where it consistently reduces manual effort and catches issues humans miss under time pressure. The realistic risk isn't that the technology fails, it's that adoption lags behind its actual capability.",
        "critic_open": "I'd resist that framing. The track record of AI systems includes real failure modes — confident-sounding errors and over-reliance by users who stop double-checking. Capability isn't the same as safe, unsupervised deployment.",
        "advocate_rebuttal": "The over-reliance concern is valid in principle, but it's a process problem, not a reason to reject the technology. Clear review checkpoints address exactly that risk without giving up the efficiency gain.",
        "critic_rebuttal": "Process checkpoints only work if they're actually enforced, and in practice, the first thing cut under deadline pressure is the review step.",
    },
    "office": {
        "advocate_open": "The practical case is clear: when we measure actual output rather than assumed effort, the flexible approach consistently performs as well or better, while removing friction that adds cost without adding value.",
        "critic_open": "Output metrics miss what's hard to quantify — spontaneous collaboration, mentorship, and culture, all of which erode quietly and are difficult to rebuild once lost.",
        "advocate_rebuttal": "Culture and mentorship require deliberate structure, not a specific arrangement — companies that redesign for it succeed regardless of setup.",
        "critic_rebuttal": "Most organizations don't actually build that structure well in practice, and the default outcome is erosion, not a redesigned utopia.",
    },
    "school": {
        "advocate_open": "Students benefit most when we prepare them for the tools and skills they'll actually use. Resisting this shift doesn't protect learning outcomes, it just delays the adjustment.",
        "critic_open": "Foundational skills need to be built without shortcuts first — introducing this too early risks students never developing the underlying competence the shortcut depends on.",
        "advocate_rebuttal": "Foundational skills and this shift aren't mutually exclusive — with the right structure, one reinforces the other.",
        "critic_rebuttal": "In practice, resourcing and teacher training rarely keep pace with that kind of structural change.",
    },
    "politics": {
        "advocate_open": "The case for reform rests on consistency and administrative efficiency: a simplified, uniform approach reduces ambiguity and treats citizens more equally under a predictable system.",
        "critic_open": "Uniformity imposed from the top can override legitimate regional or community-specific considerations that a one-size-fits-all approach isn't equipped to handle sensitively.",
        "advocate_rebuttal": "Sensitivity to local context can be built into implementation details without abandoning the core framework.",
        "critic_rebuttal": "Implementation details are exactly where reforms like this tend to fail in practice, and affected communities bear the cost of getting it wrong.",
    },
    "general": {
        "advocate_open": "When we set aside assumption and look at practical outcomes, the case in favor becomes clear: it addresses a real, measurable problem, and the commonly cited downsides tend to be smaller in practice than they appear on paper.",
        "critic_open": "What looks like a clear win on the surface often hides costs that surface later and are harder to reverse — it optimizes for an easily-measured benefit while discounting real second-order effects.",
        "advocate_rebuttal": "That concern is fair in general, but the question isn't whether second-order effects exist, it's whether they outweigh the well-evidenced primary benefit.",
        "critic_rebuttal": "That leans heavily on the effects being 'manageable' without much to back it up — the available evidence is more mixed than a clean success story suggests.",
    },
}

_FALLBACK_JUDGE = (
    "**1. Advocate's strongest point:** The practical/efficiency argument, grounded in a measurable near-term benefit rather than assumption.\n\n"
    "**2. Critic's strongest point:** The caution around second-order or harder-to-measure effects — real, even if less immediately visible.\n\n"
    "**3. Verdict:** This is a genuinely close debate. The Advocate's case is stronger on evidence for the immediate effect; the Critic's case is stronger on caution about what isn't yet known.\n\n"
    "**4. Balanced takeaway:** The most defensible position sits between the two: proceed, but with deliberate attention to the risks the Critic raised, rather than treating either side as fully settled."
)


def _detect_fallback_category(topic):
    t = topic.lower()
    for category, keywords in _FALLBACK_CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw) + r"\b", t):
                return category
    return "general"


def _mock_call(kind, topic):
    time.sleep(random.uniform(0.4, 0.9))  # simulate latency so the UI still feels "live"
    hardcoded = _HARDCODED_DEBATES.get(topic.strip())
    if hardcoded:
        return hardcoded[kind]
    if kind == "judge":
        return _FALLBACK_JUDGE
    category = _detect_fallback_category(topic)
    return _FALLBACK_TEMPLATES[category][kind]


def call_agent(system_prompt, messages, max_tokens=500, topic=None):
    if MOCK_MODE:
        # Pick a mock line based on which agent/phase this is, inferred from the system prompt.
        if "Judge" in system_prompt:
            return _mock_call("judge", topic or "")
        is_advocate = "Advocate" in system_prompt
        is_rebuttal = len(messages) > 1
        if is_advocate:
            return _mock_call("advocate_rebuttal" if is_rebuttal else "advocate_open", topic or "")
        else:
            return _mock_call("critic_rebuttal" if is_rebuttal else "critic_open", topic or "")

    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=messages,
    )
    return response.content[0].text


def run_debate(topic, rounds=3, on_update=None):
    """
    Runs a debate on `topic` for a total of `rounds` exchanges per side.
    Round 1 is always the opening statements. Rounds 2+ are rebuttals.
    e.g. rounds=1 -> openings only, no rebuttal.
         rounds=3 -> openings + 2 rebuttal rounds.
    `on_update(role, text)` is an optional callback fired after each turn —
    used by the Streamlit UI for live streaming; CLI just prints if None.
    Returns the full transcript as a list of (role, text) tuples plus the verdict.
    """
    transcript = []
    advocate_history = []
    critic_history = []

    def emit(role, text):
        transcript.append((role, text))
        if on_update:
            on_update(role, text)
        else:
            print(f"\n--- {role} ---\n{text}\n")

    # Opening statements (always round 1)
    advocate_history.append({"role": "user", "content": f"Debate topic: {topic}\n\nGive your opening argument in favor."})
    opening_a = call_agent(ADVOCATE_SYSTEM, advocate_history, topic=topic)
    advocate_history.append({"role": "assistant", "content": opening_a})
    emit("Advocate", opening_a)

    critic_history.append({"role": "user", "content": f"Debate topic: {topic}\n\nThe Advocate opened with:\n\"{opening_a}\"\n\nGive your opening argument against."})
    opening_b = call_agent(CRITIC_SYSTEM, critic_history, topic=topic)
    critic_history.append({"role": "assistant", "content": opening_b})
    emit("Critic", opening_b)

    last_critic_msg = opening_b
    last_advocate_msg = opening_a

    # Rebuttal rounds (rounds 2..N — round 1 was the opening above).
    # In mock mode, only one rebuttal variant exists per side, so cap at 1
    # rebuttal round regardless of the slider to avoid emitting duplicate text.
    effective_rebuttal_rounds = max(0, rounds - 1)
    if MOCK_MODE:
        effective_rebuttal_rounds = min(effective_rebuttal_rounds, 1)

    for r in range(effective_rebuttal_rounds):
        advocate_history.append({"role": "user", "content": f"The Critic just argued:\n\"{last_critic_msg}\"\n\nRebut their strongest point and reinforce your position."})
        reb_a = call_agent(ADVOCATE_SYSTEM, advocate_history, topic=topic)
        advocate_history.append({"role": "assistant", "content": reb_a})
        emit("Advocate", reb_a)
        last_advocate_msg = reb_a

        critic_history.append({"role": "user", "content": f"The Advocate just argued:\n\"{last_advocate_msg}\"\n\nRebut their strongest point and reinforce your position."})
        reb_b = call_agent(CRITIC_SYSTEM, critic_history, topic=topic)
        critic_history.append({"role": "assistant", "content": reb_b})
        emit("Critic", reb_b)
        last_critic_msg = reb_b

    # Judge
    full_text = "\n\n".join(f"{role}: {text}" for role, text in transcript)
    judge_prompt = [{"role": "user", "content": f"Debate topic: {topic}\n\nFull transcript:\n\n{full_text}\n\nDeliver your verdict."}]
    verdict = call_agent(JUDGE_SYSTEM, judge_prompt, max_tokens=700, topic=topic)
    emit("Judge", verdict)

    return transcript, verdict


if __name__ == "__main__":
    import sys
    topic = " ".join(sys.argv[1:]) or "Remote work is better than office work"
    print(f"\n{'='*60}\nDEBATE TOPIC: {topic}\n{'='*60}")
    run_debate(topic)