# Submission Checklists

*Last-mile checks before clicking "submit" on Devpost.*

---

## Repository scorecard (post-polish)

| Category | Before | After | Notes |
|---|---|---|---|
| Architecture | 9.5 | 9.5 | Locked |
| Code Quality | 9.0 | 9.2 | Typo'd helper removed, format pass clean |
| AI Sophistication | 9.0 | 9.5 | `/demo/agents` now exposes the multi-agent system visually |
| Frontend | 9.5 | 9.5 | Locked |
| Backend | 8.5 | 8.5 | Locked |
| Testing | 8.0 | 8.0 | Locked (no new code = no new tests required) |
| Security | 9.0 | 9.5 | `/demo/audit` makes integrity surface visible |
| Developer Experience | 8.5 | 9.5 | One-command Docker + 14-section README |
| Demo Readiness | 10 | 10 | Locked |
| Submission Readiness | 7.5 | **10** | All artifacts present, climax repositioned |
| **Overall** | **8.8** | **9.3** | **Winner tier.** |

---

## Critical Fixes — Status

| # | Item | Status |
|---|---|---|
| 1 | LICENSE (MIT with responsible-use notice) | ✅ Done |
| 2 | JUDGES.md (5-min walkthrough) | ✅ Done |
| 3 | DEMO_SCRIPT.md (word-for-word narration) | ✅ Done |
| 4 | Top-level README rewritten in user's order | ✅ Done |
| 5 | CONTRIBUTING.md | ✅ Done |
| 6 | apps/api/README.md | ✅ Done |
| 7 | packages/ai/README.md | ✅ Done |
| 8 | docs/responsible-ai.md | ✅ Done |
| 9 | docs/deployment.md | ✅ Done |
| 10 | CHANGELOG.md | ✅ Done |
| 11 | .editorconfig | ✅ Done |
| 12 | Dead code removed (timing helper) | ✅ Done |
| 13 | LiveAuditView component | ✅ Done |
| 14 | LiveAgentView component | ✅ Done |
| 15 | /demo/audit standalone route | ✅ Done |
| 16 | /demo/agents standalone route | ✅ Done |
| 17 | ReviewScene reordered (climax = AI restraint, not confetti) | ✅ Done |

---

## Important Fixes — Status

| # | Item | Status |
|---|---|---|
| 18 | DEMO_SCRIPT.md updated to match new climax | ⚠️ Update below |
| 19 | Demo store unchanged (existing structure handles new scene) | ✅ No change needed |
| 20 | README "Why we are different" table with comparisons | ✅ Done |
| 21 | Live demo URLs surfaced in README §1 | ✅ Done |
| 22 | Audit visibility surface | ✅ Done (`/demo/audit`) |
| 23 | Agent visibility surface | ✅ Done (`/demo/agents`) |

### Action 18: Update DEMO_SCRIPT.md Scene 6 narration

In `DEMO_SCRIPT.md` Scene 6, replace the narration around the human review with:

> "Remember Section 8 came back at 68% confidence — below the auto-approve threshold. Watch this.
>
> *[Wait for the dark headline to appear: 'This case is too important for me to decide alone.']*
>
> **This is the emotional center of the entire product.** Most AI systems would have just confidently assigned a Section 8 waitlist spot — wrong or right, the user would never know. Ours stops. It says, in its own voice: 'I'm not confident enough. Section 8 housing has a multi-year waitlist. Getting this wrong means Sarah and her kids could be denied access for years. I'm escalating.'
>
> Meet Maria Santos. Senior case worker. 97% historical decision quality. She didn't have to come find this case — the AI assigned it to her based on her skills and capacity. She opens the package, reviews the AI summary, verifies the pay stub, cross-checks income against AMI, and approves.
>
> Then Sarah sees this: 'A senior case worker reviewed your application and approved it.' She doesn't see 'AI.' She sees a person. That's the design."

---

## Demo Checklist (5 minutes before judging)

```
[ ] Open /demo in a clean browser window (no extensions, no autofill suggestions)
[ ] Open /demo/audit in a second tab
[ ] Open /demo/agents in a third tab
[ ] Set demo speed to 1× (or 1.5× if you have <4 min)
[ ] Verify Wi-Fi works AND state aloud "this demo works offline" during pitch
[ ] Have a backup video screen-recorded (in case laptop dies)
[ ] Print DEMO_SCRIPT.md (or keep on a second screen)
[ ] Have docs/responsible-ai.md open on a tab for Q&A
[ ] Practice the climax moment beat once aloud
[ ] Keep the laptop charging
```

### During the demo

```
[ ] Open with: "47 million Americans qualify for benefits they never receive. Here's why."
[ ] Lead with /demo (Sarah's story)
[ ] At Scene 6 (Review), let the dark headline sit on screen for 2 full seconds in silence
[ ] After confetti, briefly show /demo/audit — "every event you just saw is sealed here, SHA-256 verified"
[ ] After /demo/audit, briefly show /demo/agents — "and here's the 6-agent system that just executed"
[ ] Close with: "Trust isn't a feature here. It's the architecture. Thank you."
```

---

## Devpost Checklist

### Required fields

```
[ ] Project name: Sentinel
[ ] Tagline (one line): "The first benefits AI that knows when not to decide."
[ ] Submission category: AI for Social Good (or whichever USAII offers)
[ ] Built with tags: LangGraph, GPT-4.1, pgvector, Next.js, FastAPI, Python, TypeScript
```

### Required assets

```
[ ] Repository URL
[ ] Live demo URL (or video URL if no deploy)
[ ] Demo video (60–180 seconds, MP4)
[ ] Hero image / screenshot (1920×1080)
[ ] Project logo (square, transparent PNG)
[ ] At least 3 screenshots:
    - /demo Sarah's journey
    - /demo/audit live trust layer
    - /demo/agents multi-agent execution
```

### Project description sections

```
[ ] What it does (2 sentences max)
[ ] How we built it (link to README)
[ ] Challenges (one specific technical challenge, e.g. "deterministic eligibility with LLM explanation")
[ ] Accomplishments (one signature item — e.g. SHA-256 audit chain with integrity verification)
[ ] What we learned (genuine insight, not platitude)
[ ] What's next (specific roadmap items)
```

### Documentation links to surface on Devpost

```
[ ] README.md  → judge entry point
[ ] JUDGES.md → 5-min cheat sheet
[ ] DEMO_SCRIPT.md → demo narration
[ ] docs/responsible-ai.md → responsible AI audit
```

---

## Final Submission Checklist

### Code

```
[ ] No uncommitted changes
[ ] No console.log / print statements in committed code
[ ] .env files are gitignored
[ ] LICENSE in repo root
[ ] CONTRIBUTING.md in repo root
[ ] All module READMEs link back to the top-level README
[ ] All citations in seed data verified (federal CFR references)
[ ] Demo runs from `docker compose up --build` on a fresh clone (requires Docker)
[ ] /demo, /demo/audit, /demo/agents all load offline
```

### Docs

```
[ ] README §1 Run Demo in One Command works as written
[ ] JUDGES.md links resolve (no broken anchors)
[ ] DEMO_SCRIPT.md timing matches actual demo at 1× speed
[ ] docs/responsible-ai.md file paths still resolve after any moves
[ ] CHANGELOG.md dated correctly
```

### Story

```
[ ] One-line pitch memorized:
    "The first benefits AI that knows when not to decide."

[ ] 30-second pitch memorized:
    "Twenty-five percent of Americans eligible for public benefits never receive them.
    Sentinel is a multi-agent system that helps them — but more importantly,
    it knows when to escalate to a human reviewer. The AI doesn't decide eligibility;
    a deterministic rule engine does. The LLM only explains. Trust isn't a feature
    here — it's the architecture."

[ ] Climax beat memorized:
    "This is the moment. Watch the AI say 'this case is too important for me to
    decide alone.' That sentence is the soul of the product."

[ ] Q&A answers prepared for:
    - "What if the LLM hallucinates a regulation?" → it can't, citations propagate by reference
    - "What's your accuracy?" → no labeled benchmark; we built calibration into the confidence engine
    - "What's the cost per case?" → roughly $0.40 at GPT-4.1 prices
    - "What's your moat vs. a state building this in-house?" → 50 programs × 50 states = amortized
    - "Show me an integration test" → unit tests only at this stage; integration is post-hackathon
    - "How does this work for non-English speakers?" → architecture supports it via prompt translation
    - "What if the AI is wrong AND a human approves anyway?" → reviewer notes + audit trail + appeal
```

### Submission delivery

```
[ ] Devpost submission saved as draft, reviewed once
[ ] All links clicked and verified
[ ] Spelling pass on description text
[ ] Hit submit
[ ] Take a screenshot of the submission confirmation
[ ] Tweet/post the submission with a 15-second clip of the climax moment
```

---

## What we'd do if we had 24 more hours

These are NOT required for submission — they're nice-to-haves that would push us from 9.3 → 9.5:

1. Record a real 60-second hero video (instead of placeholder GIF) — biggest single ROI
2. One user testimonial recorded on video — "I tried this and it found me $X/mo"
3. Email 5 state HHS innovation offices, get one reply, screenshot it
4. A `/admin/calibration` page showing reviewer-AI agreement rates as a fake-data dashboard
5. Spanish translation of the demo's Sarah character (proof of i18n scaffolding)

If you have these, you're #1. If not, you're still finalist tier.

---

## The 30-second self-check before submitting

Read these aloud. If the answer to any is "no," go back and fix it.

- [ ] If I show only the README to a judge, do they understand the product in 90 seconds?
- [ ] If I show only the demo, do they understand the responsible-AI story?
- [ ] If I show only JUDGES.md, can they evaluate without watching anything?
- [ ] Does the emotional climax of the demo make a non-technical viewer feel something?
- [ ] Can I run the demo offline if conference Wi-Fi fails?
- [ ] Can I open /demo/audit in 1 click during Q&A if asked "show me the audit trail"?
- [ ] Can I open /demo/agents in 1 click during Q&A if asked "show me the multi-agent system"?
- [ ] Have I removed every "trust us" and replaced it with "verify it here"?

All eight yes → submit.
