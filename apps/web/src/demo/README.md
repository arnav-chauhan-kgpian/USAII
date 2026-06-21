# Demo Experience — Sarah's Journey

> **Not fake screenshots. A fully scripted, deterministic, offline-capable demo flow.**

Sarah Johnson is a 29-year-old single mother of two in Austin, TX. She works part-time at a retail store making $28,000/year. In **5 minutes**, the demo walks the audience through her journey: from confused chat to **$1,616/month in approved benefits**.

## How to run

```
pnpm dev
# Visit http://localhost:3000/demo
```

The demo lives at `/demo`. Use the top control bar:
- **Step pills** — jump to any scene
- **Speed dropdown** — 0.5× / 1× / 1.5× / 2× / 3×
- **Restart** — reset all state
- **Next** — manually advance

Most scenes auto-advance — Sarah's conversation types itself, profile fields reveal as the AI extracts them, eligibility cards float in, OCR scanners sweep over documents.

## The 7 scenes

| # | Scene | What it shows | Auto-runs |
|---|---|---|---|
| 1 | **Intro** | Hero with floating feature cards + Sarah's avatar | — |
| 2 | **Intake** | 7-turn conversation typing live; profile builds itself field-by-field on the right | 12-15s |
| 3 | **Eligibility** | Headline counter to $1,616. 4 benefit cards animate in with confidence rings | 4-5s |
| 4 | **Explainability** | 4 tabs: Why eligible / Rules matched / Reasoning trace / Missing info | Manual tab clicks |
| 5 | **Documents** | 3 doc cards. OCR scanner beam sweeps each. Fields reveal one-by-one with confidence | 8-10s |
| 6 | **Review** | Reviewer dashboard. Maria's 6-step workflow animates. Approved card slides in | 6-8s |
| 7 | **Celebration** | Confetti, $1,616/mo headline, 4 benefit tiles, timeline, "what just happened" stats | confetti on entry |

## Package layout

```
src/demo/
├── seed/                         # All scripted data (zero randomness)
│   ├── sarah.ts                  # Sarah's profile
│   ├── eligibility.ts            # 4 benefit results (SNAP / Medicaid / CCDF / Section 8)
│   ├── conversation.ts           # 8-turn AI chat transcript
│   ├── documents.ts              # 3 docs + OCR fields + missing utility bill
│   ├── review.ts                 # Maria Santos + decision package
│   └── audit.ts                  # 7-step audit trail
├── story/
│   └── useDemoStore.ts           # Zustand state machine: step + reveal counters
├── mock_api/
│   └── mock_client.ts            # Offline-only API with adjustable demo speed
├── animations/
│   ├── variants.ts               # 12 Framer Motion variants
│   ├── Confetti.tsx              # Configurable confetti for celebration
│   ├── CountUp.tsx               # Number + confidence animated counters
│   ├── TypewriterText.tsx        # Streaming text effect with cursor
│   └── OCRScanner.tsx            # Sweeping beam + corner brackets effect
├── scenarios/                    # The 7 scene components
├── components/
│   └── DemoFrame.tsx             # Sticky header + step pills + speed dropdown
└── index.ts                      # Public exports
```

## Sarah's numbers (exact, deterministic)

| Program | Confidence | Monthly value | Tier |
|---|---|---|---|
| SNAP                        | 94% | $740   | Auto-approve |
| Medicaid (kids)             | 92% | Free   | Auto-approve |
| CCDF Child Care             | 89% | $876   | Auto-approve |
| Section 8 Housing           | 68% | (queue)| **Soft review → Maria approves** |
| **Total monthly benefits** |     | **$1,616** | + healthcare value ~$1,200/mo |

## Design principles

### 1. Deterministic
No randomness. No API calls. Same demo every time. The audience never sees a 404 or a missing OCR field.

### 2. Variable speed
The speed dropdown lets the presenter slow down for explanation or speed up for time-constrained slots. All `setTimeout` calls go through `scaledDelay()`.

### 3. Auto-advance, but interruptible
Scenes that auto-progress (intake, eligibility cards revealing, OCR sweeping) can be paused/replayed via the step pills. The Next button is always available for manual control.

### 4. Real component reuse
The demo doesn't fork the production components — it imports the same `Badge`, `ConfidenceMeter`, animation variants, and `cn` utility. What the audience sees IS the production UI.

### 5. Story over features
Every scene shows a moment in Sarah's life: "I don't know what's available" → "Oh wow, $1,616/month" → "And here's exactly why I qualify" → "And I see the human reviewer approving."

## The closing pitch (script for the 5th minute)

The audience should leave with three takeaways:

1. **This isn't a chatbot — it's a coordinated system.** 6 AI agents, 28 rules evaluated, 12 regulatory citations, 47 audit events — all in 8 minutes.

2. **The AI never pretends certainty.** When confidence dropped to 68% on Section 8, the case escalated automatically with a full package for a human reviewer.

3. **Every decision is auditable.** Every rule cites a specific regulation (7 CFR 273.9, 24 CFR 5.603). Every action has a SHA-256-checksummed audit record. This is what responsible AI looks like.

## Customization

To swap to a different demo character:
1. Edit `seed/sarah.ts` (name, age, income, location, kids)
2. Recompute eligibility in `seed/eligibility.ts`
3. Update conversation script in `seed/conversation.ts`
4. Adjust review scenario in `seed/review.ts` if a different program triggers escalation

All other scenes auto-adapt from the seed data.
