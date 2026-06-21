# Explainable Eligibility Engine

> **Not a prompt asking "Is this person eligible?"** This is a Rule Engine + LLM Reasoning + Confidence Engine + Audit Trail.

The eligibility decision is made by a **deterministic typed rule engine**. The LLM is consulted only to translate that decision into warm, plain-language explanation. Confidence is computed from six structured factors. Every decision is persisted to an immutable, checksum-protected audit record.

---

## Architecture

```
                          ┌──────────────────────────────┐
   Citizen Profile  ───→  │      ProfileValidator        │
   Benefit (rules)  ───→  │  contradictions, borderlines │
   KG Context       ───→  │  assumptions, missing fields │
                          └─────────────┬────────────────┘
                                        ▼
                          ┌──────────────────────────────┐
                          │       RuleEvaluator          │   ←── Deterministic.
                          │  walks RuleSpec expression   │      Never the LLM.
                          │  tree, tri-valued logic      │
                          │  (PASS / FAIL / INDETERMINATE)│
                          └─────────────┬────────────────┘
                                        ▼
                          ┌──────────────────────────────┐
                          │   Verdict Resolver           │
                          │  ELIGIBLE / PARTIAL /        │
                          │  INELIGIBLE / INSUFFICIENT / │
                          │  REQUIRES_HUMAN              │
                          └─────────────┬────────────────┘
                                        ▼
                          ┌──────────────────────────────┐
                          │   ConfidenceScorer           │   ←── Multi-factor:
                          │  6 factors, 3 penalties      │      completeness,
                          │  → score + breakdown + tier  │      rule coverage,
                          └─────────────┬────────────────┘      evidence, etc.
                                        ▼
                          ┌──────────────────────────────┐
                          │   LLMReasoner                │   ←── EXPLANATION only.
                          │  GPT-4.1 structured output   │      Never decides.
                          │  + self-reported confidence  │      Never contradicts.
                          └─────────────┬────────────────┘
                                        ▼
                          ┌──────────────────────────────┐
                          │   AuditWriter                │   ←── Immutable.
                          │  full input/output snapshot  │      Checksummed.
                          │  + SHA-256 checksum          │      Append-only.
                          └─────────────┬────────────────┘
                                        ▼
                          ┌──────────────────────────────┐
                          │  EligibilityResponse         │
                          └──────────────────────────────┘
```

---

## Package layout

```
src/eligibility/
├── schemas/
│   ├── rule.py             # RuleSpec, RuleLeaf, RuleGroup, Operator, LogicalOp
│   ├── decision.py         # EligibilityResponse, RuleHit, MissingField, Assumption
│   ├── confidence.py       # ConfidenceBreakdown, ConfidenceFactor
│   └── audit.py            # AuditRecord, AuditEventKind
├── rules/
│   ├── expressions.py      # ExpressionEngine — 11 operators, tri-valued logic
│   ├── evaluator.py        # RuleEvaluator — walks expression trees, AND/OR/NOT
│   ├── parser.py           # RuleParser — dict / DSL / KG-rule conversion
│   └── field_access.py     # Safe dotted-path field access
├── confidence/
│   └── scorer.py           # ConfidenceScorer — 6 factors + 3 penalties
├── reasoning/
│   └── reasoner.py         # LLMReasoner — GPT-4.1 narrative only
├── audit/
│   ├── writer.py           # AuditWriter — checksum, append-only persist
│   └── viewer.py           # AuditViewer — replay, diff, integrity verify, render
├── validators/
│   └── profile_validator.py# Contradictions, borderlines, assumptions, missing
└── engine/
    └── eligibility_engine.py  # The orchestrator
```

---

## The 11 supported operators

| Operator | Meaning | Example |
|---|---|---|
| `==`     | equality (case-insensitive for strings) | `income == 0` |
| `!=`     | inequality | `status != 'denied'` |
| `>` / `<` / `>=` / `<=` | numeric comparison | `annual_income <= 33500` |
| `IN`     | value is in a list | `citizenship_status IN ['us_citizen', 'permanent_resident']` |
| `NOT_IN` | value is not in a list | `state NOT_IN ['AK', 'HI']` |
| `EXISTS` | field is not None | `ssn EXISTS` |
| `NOT_EXISTS` | field is None | `disability_end_date NOT_EXISTS` |
| `RANGE`  | value within [min, max] inclusive | `age RANGE [18, 64]` |
| `BOOLEAN`| field truthy matches expected | `is_veteran == TRUE` |
| `CONTAINS` | substring/element check | `tags CONTAINS 'urgent'` |
| `REGEX`  | regex match | `phone REGEX '^\d{10}$'` |

All operators are **tri-valued**: they return `True`, `False`, or `None` (when the input is missing). Missing data never silently fails a rule — it produces `INDETERMINATE`, which propagates upward to verdict resolution.

---

## Logical combinators

```python
# AND / OR / NOT — arbitrarily nested
RuleGroup(op=LogicalOp.OR, children=[
    RuleLeaf(field="age", operator=Operator.GTE, value=65),
    RuleGroup(op=LogicalOp.AND, children=[
        RuleLeaf(field="is_disabled", operator=Operator.BOOLEAN, value=True),
        RuleLeaf(field="monthly_income", operator=Operator.LT, value=1000),
    ]),
])
```

DSL form (parsed by `RuleParser.from_dsl()`):
```
age >= 65 OR (is_disabled == TRUE AND monthly_income < 1000)
```

Three-valued resolution per logical op:
| Op  | Children   | Result |
|-----|------------|--------|
| AND | any FAIL   | FAIL |
| AND | any INDET, no FAIL | INDETERMINATE |
| AND | all PASS   | PASS |
| OR  | any PASS   | PASS |
| OR  | all FAIL   | FAIL |
| OR  | otherwise  | INDETERMINATE |
| NOT | PASS       | FAIL |
| NOT | FAIL       | PASS |
| NOT | INDET      | INDETERMINATE |

---

## Verdict resolution

```python
if blocking_contradiction:    → REQUIRES_HUMAN
if any hard rule FAILED:      → INELIGIBLE
if any hard rule INDET:       → INSUFFICIENT_DATA
if any soft rule FAILED:      → PARTIALLY_ELIGIBLE
otherwise:                    → ELIGIBLE
```

Hard requirements have absolute precedence. A soft requirement failing does NOT make a citizen ineligible — it lowers confidence.

---

## Confidence scoring

Six factors combine into a calibrated [0, 1] score:

| Factor | Weight | What it measures |
|---|---|---|
| `profile_completeness`    | 0.25 | % of relevant profile fields populated |
| `rule_coverage`           | 0.30 | % of rules cleanly evaluated (not INDETERMINATE) |
| `evidence_quality`        | 0.20 | mean extraction confidence on fields used |
| `hard_requirement_clear`  | 0.10 | all hard rules have clear pass/fail |
| `llm_certainty`           | 0.15 | reasoner's self-reported narrative confidence |

Three penalties subtract from the score:
- `contradiction_penalty`: 0.10 per contradiction (max 3)
- `borderline_penalty`: 0.05 per field within 5% of a hard threshold (max 3)
- `assumption_penalty`: 0.05 per assumed/defaulted value

**Tiers**:
- ≥ 0.85 → **high** (auto-approve range, no review)
- 0.60 – 0.85 → **medium** (soft review, case worker spot-checks)
- < 0.60 → **low** (mandatory escalation)

Every score exposes its full breakdown — case workers see WHY a score was what it was.

---

## Responsible AI guarantees

| Guarantee | How it's enforced |
|---|---|
| **Never hallucinate eligibility** | LLM cannot output the verdict — it gets the rule engine's verdict as input and may not contradict it. |
| **Never claim certainty if uncertain** | Confidence is computed from structured factors, not asked from the LLM. The LLM's self-reported confidence is one of six inputs, weighted 15%. |
| **Always expose confidence + sources + limitations** | Every response includes `confidence_breakdown`, `citations[]`, `missing_information[]`, and `assumptions[]`. |
| **Every decision is auditable** | `AuditRecord` is immutable, checksum-protected (SHA-256), and replayable. DB schema enforces append-only via rules. |
| **No silent failures** | Missing data → INDETERMINATE → INSUFFICIENT_DATA verdict (never silently treated as fail). |

---

## End-to-end example

```python
engine = EligibilityEngine()
response = await engine.evaluate(
    citizen_profile=jane,
    program_code="SNAP",
    program_name="Supplemental Nutrition Assistance Program",
    benefit_id="benefit_snap",
    rules=snap_rules,
    citizen_id="c_42",
)
# →
# response.verdict           = EligibilityVerdict.ELIGIBLE
# response.eligible          = True
# response.confidence        = 0.94
# response.escalation_required = False
# response.matched_rules     = [3 RuleHit objects with citations]
# response.failed_rules      = []
# response.reasoning         = "Based on your household income of $28,000…"
# response.citations         = [Citation(7 CFR 273.9(a)), Citation(7 CFR 273.4)]
# response.confidence_breakdown = { full breakdown }
# response.audit_record_id   = "5c7d-..."
```

See [`examples/eligibility_examples.md`](../../examples/eligibility_examples.md) for full input/output examples at all three confidence tiers (0.94, 0.72, 0.40).

---

## Why this beats a "GPT eligibility prompt"

| Plain LLM | This engine |
|---|---|
| Output varies between runs | Rule outcomes are deterministic; same inputs → same verdict |
| Hallucinates eligibility rules | Rules are typed records; LLM cannot invent or skip them |
| No source citations (or hallucinated) | Citations come from `regulatory_citation` field, propagated to response |
| "Confident" answers regardless | Confidence is a 6-factor score with penalties, fully explainable |
| No tracing | Every rule's branch_trace logged; full audit record with replay support |
| Silent failure on missing data | INDETERMINATE → INSUFFICIENT_DATA → asks the citizen for what's needed |
| No tamper detection | SHA-256 checksum verifies record integrity; DB rules enforce append-only |
