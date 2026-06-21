# Demo Script — Word-for-word narration for the 5-minute demo

> Use this when presenting `/demo` to judges. The demo runs deterministically at 1× speed in **~5 minutes**.
> Use the speed dropdown (top-right) if you have less time.

---

## Setup (30 seconds before you start)

1. Open `http://localhost:3000/demo` in a full browser window.
2. The demo opens on the **Intro** scene.
3. Optional: drop the speed to 1.5× if you're tight on time.

---

## Scene 1 — Intro (0:00 – 0:30)

**[On screen: Hero with Sarah's avatar, floating feature cards]**

> "Twenty-five percent of Americans eligible for benefits never receive them. Not because they don't qualify — because the system is unnavigable.
>
> Meet **Sarah Johnson**. She's 29, a single mother of two in Austin, Texas, working part-time at a retail store making $28,000 a year. Right now, she has no idea what she qualifies for.
>
> In the next five minutes, you'll watch her discover **$1,616 a month** in benefits she didn't know existed — and you'll see exactly how the AI gets her there. Let's start."

**[Click "Start the demo"]**

---

## Scene 2 — AI Intake (0:30 – 1:30)

**[On screen: Chat starts, Sarah's profile builds on the right]**

> "This isn't a chatbot. It's the **Intake Agent** — one of six AI agents in the system. Its only job is to extract structured profile fields from natural conversation.
>
> Watch the right side. As Sarah talks, the AI is silently building a `CitizenProfile` — state, household size, income type, citizenship — each field tagged with an extraction confidence score.
>
> Notice the AI never stacks three questions into one. One question per turn. And notice the green chips — those are extracted fields, flowing live from the conversation into the profile."

**[Wait for conversation to play through ~1 minute. When the "See what Sarah qualifies for" button appears, click it.]**

---

## Scene 3 — Eligibility Results (1:30 – 2:15)

**[On screen: Big $1,616 banner, 4 benefit cards animate in]**

> "In under a second, the **Eligibility Agent** evaluated **28 rules across 4 programs**. Notice this is deterministic — `temperature=0.0`. The LLM is not making this decision. A typed rule engine with 11 operators is.
>
> Look at the confidence scores:
> - SNAP at **94%** — auto-approve
> - Medicaid at **92%** — auto-approve
> - CCDF Child Care at **89%** — auto-approve
> - Section 8 at **68%** — that drops below our auto-approve threshold. The AI is going to escalate that one to a human reviewer. We'll see that in a moment.
>
> Sarah is now looking at over **nineteen thousand dollars a year** in benefits she didn't know existed. But she also wants to know — **why am I eligible?**"

**[Click "See the explainability"]**

---

## Scene 4 — Explainability (2:15 – 3:00)

**[On screen: 4 tabs — Why I qualify, Rules matched, AI reasoning trace, Missing info]**

> "Every claim the AI makes traces back to evidence. The first tab — **Why I qualify** — restates each rule outcome in plain language. The second tab — **Rules matched** — shows the actual regulatory citation: 7 CFR 273.9, 7 CFR 273.4. These are real federal regulations.
>
> Click the third tab: **AI reasoning trace**. This is the step-by-step audit trail of how the AI got to its decision. Step 1: compute FPL ratio. Step 2: compare to threshold. Step 3: verify citizenship. Each step shows the evidence and how much it weighed in the final score.
>
> If a judge or a case worker — or a citizen — wants to contest this decision, every link in the reasoning chain is visible and citable. This is what responsible AI looks like."

**[Click through the tabs while talking. Then click "Upload Sarah's documents"]**

---

## Scene 5 — Documents (3:00 – 3:45)

**[On screen: 3 document cards with OCR scanner beams sweeping]**

> "Sarah uploads three documents: her driver's license, her pay stub, and her bank statement. Watch the scanning beam — that's GPT-4 Vision running OCR on each document.
>
> But it's doing more than OCR. It's:
> - **Classifying** the document type (98% confidence on the driver's license)
> - **Extracting structured fields** — name, DOB, employer, gross pay, balance — each with its own confidence score
> - **Verifying** the document against six checks: expired, blurry, missing pages, type mismatch, outside window, duplicate
> - **Cross-checking** the extracted income against what Sarah told us
>
> If the pay stub said $44,000 but Sarah said $28,000, the system would flag a contradiction and refuse to autofill the application. We have a hard blocklist — SSN, signature, PIN, bank account numbers — that can never be autofilled, no matter how high the confidence."

**[Wait for documents to verify. Then click "See human review in action"]**

---

## Scene 6 — Human Review (3:45 – 4:30)

**[On screen: Maria Santos's reviewer dashboard]**

> "Remember Section 8 came back at 68% confidence — below the auto-approve threshold. So the **Escalation Agent** automatically built a complete review package and routed it to a senior reviewer.
>
> Meet **Maria Santos** — senior case worker at the Austin Housing Authority. 97% historical decision quality. She didn't have to come find this case. The AI assigned it to her based on her skills, capacity, and quality score.
>
> Maria sees the AI's summary first — three sentences explaining who, what, why escalated. Then the AI's recommendation: approve, with the rationale and the risk if she follows that recommendation.
>
> Watch her workflow — she opens the case, reviews the AI summary, verifies the pay stub, cross-checks income against the area median income threshold, and approves. Four minutes from queue to decision.
>
> And every action — Maria's notes, her timing, her decision — is now permanently written to an immutable audit log with a SHA-256 checksum. If anyone tampers with it, the system detects it on read."

**[Wait for approval card to slide in. Click "See Sarah's results"]**

---

## Scene 7 — Celebration (4:30 – 5:00)

**[On screen: Confetti, big $1,616, 4 benefit tiles, timeline]**

> "Sarah opens her dashboard and sees this:
> - **All four benefits approved**
> - **$1,616 a month** in direct benefits — that's nineteen thousand a year
> - **Plus free healthcare for both kids**
> - **Plus a Section 8 voucher in the queue**
>
> The AI generated her timeline automatically: SNAP benefits load to her EBT card within a week. CCDF child care starts within a month. Renewal reminders are already scheduled — at 60, 30, 14, and 7 days before each deadline. She won't lose coverage by forgetting to renew.
>
> Scroll down — here's what just happened technically: **6 AI agents, 28 rules evaluated, 12 regulatory citations, 47 audit events**. Eight minutes from her first message to all four benefits approved.
>
> That's the system. Thank you."

---

## Backup Q&A — Anticipated questions

### "How is this different from a ChatGPT wrapper?"

> The LLM never decides eligibility. A deterministic typed rule engine does. The LLM only translates rule outcomes into warm narrative. That's the entire architecture in one sentence — and it's the difference between "AI that might be wrong" and "AI that's auditable."

### "What if the AI hallucinates a regulation?"

> It can't. Citations are stored as `regulatory_citation` fields on the knowledge graph rule entities. They propagate by reference through the eligibility engine to the response. The LLM doesn't generate them — it just embeds them in the explanation prose.

### "Why do you escalate at 0.60 confidence?"

> That's calibrated. We score confidence on six factors: profile completeness, rule coverage, evidence quality, hard requirement clarity, LLM self-reported certainty, with penalties for contradictions, borderline values, and assumptions. Below 0.60, the system can't honestly call it. Above 0.85, it's safe to auto-approve.

### "How long would it take to add a new program?"

> About 30 minutes. Add a `Benefit` entity, attach `EligibilityRule` objects with regulatory citations, attach `DocumentRequirement` objects, and the knowledge graph + retrieval engine + eligibility engine automatically pick it up. We seeded nine programs — see `packages/ai/src/knowledge/data/seed/seed_programs.py`.

### "What about state-specific variations?"

> The rule engine supports dynamic thresholds — for example, the FPL-based income threshold changes by household size. State overrides are first-class fields on `IncomeThreshold`. Currently we've seeded federal programs; state-specific Medicaid + TANF would extend the same pattern.

### "What's the role of the LLM then?"

> Five things, all narrative or extraction — never decision-making:
> 1. Conversational intake (extract structured fields from natural language)
> 2. OCR + field extraction from documents (GPT-4 Vision)
> 3. Human-readable explanation of rule decisions
> 4. Document classification
> 5. Generating the escalation package summary
>
> Nothing the LLM produces is load-bearing for the eligibility decision itself.

---

## If something breaks during the demo

The demo is **fully offline and deterministic** — no API calls, no randomness. If you see anything unexpected:

1. **Hit the restart button** (top-right circular arrow) — that resets all state cleanly.
2. **Use the step pills** to jump directly to any scene.
3. **Try a different speed** — if animations seem stuck, switch to 1× from a higher speed.
4. **If the page itself errors** — `pnpm dev` again in a fresh terminal. The mock API never fails.

---

## Closing one-liner (if you have 10 extra seconds)

> "We didn't build a chatbot. We built the system that should be running every state benefits portal. Thank you."
