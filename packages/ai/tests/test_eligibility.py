"""Unit tests for the Explainable Eligibility Engine."""
from __future__ import annotations

from unittest.mock import AsyncMock
import pytest

from src.eligibility import (
    Operator, LogicalOp, RuleLeaf, RuleGroup, RuleSpec,
    RuleParser, RuleParseError,
    RuleEvaluator, EvaluationContext, EvalStatus,
    ExpressionEngine,
    ConfidenceScorer, ConfidenceWeights,
    AuditWriter, AuditViewer, AuditRecord,
    ProfileValidator,
    EligibilityEngine, EngineConfig, EligibilityVerdict,
)
from src.eligibility.audit.writer import InMemoryAuditBackend
from src.eligibility.reasoning.reasoner import LLMReasoner, ReasoningOutput


# ─── Fixtures ────────────────────────────────────────────────────────────────

class FakeProfile:
    """Lightweight stand-in for CitizenProfile (no Pydantic deps in tests)."""
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
        self.detected_contradictions = kwargs.get("detected_contradictions", [])
        self.confidence_score = kwargs.get("confidence_score", 0.95)
        self.field_confidences = kwargs.get("field_confidences", {})


@pytest.fixture
def jane():
    """Jane: 34, CA, 3-person household, $28k income, US citizen."""
    return FakeProfile(
        first_name="Jane", age=34, state_of_residence="CA",
        household_size=3, annual_income=28000.0, monthly_income=2333.33,
        income_type="unemployed", citizenship_status="us_citizen",
        is_disabled=False, is_veteran=False, is_pregnant=False,
        number_of_children=2, housing_status="rented",
        marital_status="single",
    )


@pytest.fixture
def snap_rules():
    return [
        RuleSpec(
            rule_code="SNAP_GROSS_INCOME", rule_type="income",
            description="Gross income ≤ $33,500 (130% FPL for 3)",
            citation="7 CFR 273.9(a)",
            expression=RuleLeaf(field="annual_income", operator=Operator.LTE, value=33500),
            is_hard_requirement=True,
        ),
        RuleSpec(
            rule_code="SNAP_CITIZENSHIP", rule_type="citizenship",
            description="US citizen or qualified non-citizen",
            citation="7 CFR 273.4",
            expression=RuleLeaf(
                field="citizenship_status", operator=Operator.IN,
                value=["us_citizen", "permanent_resident", "refugee", "asylee"],
            ),
            is_hard_requirement=True,
        ),
        RuleSpec(
            rule_code="SNAP_HOUSEHOLD", rule_type="household",
            description="Household size ≥ 1",
            expression=RuleLeaf(field="household_size", operator=Operator.GTE, value=1),
            is_hard_requirement=True,
        ),
    ]


@pytest.fixture
def ssi_rules():
    """SSI: (age >= 65 OR is_disabled) AND income <= 943 AND citizenship in [...]"""
    return [
        RuleSpec(
            rule_code="SSI_AGE_OR_DISABILITY", rule_type="categorical",
            description="Age ≥ 65 OR disabled",
            citation="42 U.S.C. § 1382",
            expression=RuleGroup(
                op=LogicalOp.OR,
                children=[
                    RuleLeaf(field="age", operator=Operator.GTE, value=65),
                    RuleLeaf(field="is_disabled", operator=Operator.BOOLEAN, value=True),
                ],
            ),
            is_hard_requirement=True,
        ),
        RuleSpec(
            rule_code="SSI_INCOME", rule_type="income",
            description="Monthly countable income < $943",
            expression=RuleLeaf(field="monthly_income", operator=Operator.LT, value=943),
            is_hard_requirement=True,
        ),
        RuleSpec(
            rule_code="SSI_CITIZENSHIP", rule_type="citizenship",
            description="US citizen or qualified alien",
            expression=RuleLeaf(
                field="citizenship_status", operator=Operator.IN,
                value=["us_citizen", "permanent_resident", "refugee", "asylee"],
            ),
            is_hard_requirement=True,
        ),
    ]


# ─── Expression Engine ───────────────────────────────────────────────────────

class TestExpressionEngine:
    def test_eq_case_insensitive(self):
        assert ExpressionEngine.evaluate(Operator.EQ, "US_CITIZEN", "us_citizen") is True
    def test_lte_passes(self):
        assert ExpressionEngine.evaluate(Operator.LTE, 28000, 33500) is True
    def test_lte_fails(self):
        assert ExpressionEngine.evaluate(Operator.LTE, 50000, 33500) is False
    def test_in(self):
        assert ExpressionEngine.evaluate(Operator.IN, "us_citizen",
                                         ["us_citizen", "permanent_resident"]) is True
    def test_not_in(self):
        assert ExpressionEngine.evaluate(Operator.NOT_IN, "tourist",
                                         ["us_citizen", "permanent_resident"]) is True
    def test_range_inclusive(self):
        assert ExpressionEngine.evaluate(Operator.RANGE, 18, [18, 64]) is True
        assert ExpressionEngine.evaluate(Operator.RANGE, 64, [18, 64]) is True
        assert ExpressionEngine.evaluate(Operator.RANGE, 17, [18, 64]) is False
    def test_exists(self):
        assert ExpressionEngine.evaluate(Operator.EXISTS, 5, True) is True
        assert ExpressionEngine.evaluate(Operator.EXISTS, None, True) is False
    def test_boolean(self):
        assert ExpressionEngine.evaluate(Operator.BOOLEAN, True, True) is True
        assert ExpressionEngine.evaluate(Operator.BOOLEAN, False, True) is False
    def test_missing_actual_returns_none(self):
        assert ExpressionEngine.evaluate(Operator.LTE, None, 100) is None
        assert ExpressionEngine.evaluate(Operator.IN, None, ["a", "b"]) is None
    def test_contains_string(self):
        assert ExpressionEngine.evaluate(Operator.CONTAINS, "hello world", "world") is True
    def test_regex(self):
        assert ExpressionEngine.evaluate(Operator.REGEX, "abc123", r"\d+") is True


# ─── Rule Evaluator ──────────────────────────────────────────────────────────

class TestRuleEvaluator:
    def test_single_leaf_passes(self, jane, snap_rules):
        evaluator = RuleEvaluator()
        ctx = EvaluationContext(citizen_profile=jane)
        result = evaluator.evaluate(snap_rules[0], ctx)
        assert result.passed is True
        assert result.status == EvalStatus.PASS
        assert "annual_income" in result.fields_used

    def test_failing_rule(self, snap_rules):
        evaluator = RuleEvaluator()
        rich = FakeProfile(annual_income=200000, citizenship_status="us_citizen", household_size=3)
        ctx = EvaluationContext(citizen_profile=rich)
        result = evaluator.evaluate(snap_rules[0], ctx)
        assert result.passed is False
        assert result.status == EvalStatus.FAIL

    def test_missing_field_indeterminate(self, snap_rules):
        evaluator = RuleEvaluator()
        empty = FakeProfile()
        ctx = EvaluationContext(citizen_profile=empty)
        result = evaluator.evaluate(snap_rules[0], ctx)
        assert result.status == EvalStatus.INDETERMINATE
        assert "annual_income" in result.missing_fields

    def test_or_group_passes_if_any_child_passes(self, ssi_rules):
        evaluator = RuleEvaluator()
        senior = FakeProfile(age=70, is_disabled=False, monthly_income=500,
                             citizenship_status="us_citizen")
        ctx = EvaluationContext(citizen_profile=senior)
        result = evaluator.evaluate(ssi_rules[0], ctx)
        assert result.passed is True

    def test_or_group_passes_via_second_branch(self, ssi_rules):
        evaluator = RuleEvaluator()
        disabled_young = FakeProfile(age=35, is_disabled=True, monthly_income=500,
                                     citizenship_status="us_citizen")
        ctx = EvaluationContext(citizen_profile=disabled_young)
        result = evaluator.evaluate(ssi_rules[0], ctx)
        assert result.passed is True

    def test_and_group_fails_if_any_child_fails(self):
        evaluator = RuleEvaluator()
        rule = RuleSpec(
            rule_code="AND_TEST", rule_type="composite",
            description="age >= 18 AND citizenship == us_citizen",
            expression=RuleGroup(op=LogicalOp.AND, children=[
                RuleLeaf(field="age", operator=Operator.GTE, value=18),
                RuleLeaf(field="citizenship_status", operator=Operator.EQ, value="us_citizen"),
            ]),
        )
        minor = FakeProfile(age=15, citizenship_status="us_citizen")
        result = evaluator.evaluate(rule, EvaluationContext(citizen_profile=minor))
        assert result.passed is False

    def test_nested_and_or(self):
        evaluator = RuleEvaluator()
        rule = RuleSpec(
            rule_code="NESTED", rule_type="composite",
            description="age >= 65 OR (is_disabled AND income < 1000)",
            expression=RuleGroup(op=LogicalOp.OR, children=[
                RuleLeaf(field="age", operator=Operator.GTE, value=65),
                RuleGroup(op=LogicalOp.AND, children=[
                    RuleLeaf(field="is_disabled", operator=Operator.BOOLEAN, value=True),
                    RuleLeaf(field="monthly_income", operator=Operator.LT, value=1000),
                ]),
            ]),
        )
        p = FakeProfile(age=40, is_disabled=True, monthly_income=500)
        assert evaluator.evaluate(rule, EvaluationContext(citizen_profile=p)).passed is True

    def test_not_negates(self):
        evaluator = RuleEvaluator()
        rule = RuleSpec(
            rule_code="NOT_TEST", rule_type="composite",
            description="NOT is_veteran",
            expression=RuleGroup(op=LogicalOp.NOT, children=[
                RuleLeaf(field="is_veteran", operator=Operator.BOOLEAN, value=True),
            ]),
        )
        civilian = FakeProfile(is_veteran=False)
        assert evaluator.evaluate(rule, EvaluationContext(citizen_profile=civilian)).passed is True

    def test_dynamic_threshold(self):
        evaluator = RuleEvaluator()
        rule = RuleSpec(
            rule_code="DYNAMIC", rule_type="income",
            description="income ≤ 130% FPL (household-size adjusted)",
            expression=RuleLeaf(
                field="annual_income", operator=Operator.LTE,
                value=130, dynamic_threshold="fpl_threshold",
            ),
        )

        def fpl_threshold(ctx):
            hs = ctx.citizen_profile.household_size or 1
            return {1: 19578, 2: 26572, 3: 33566, 4: 40560}[hs]

        ctx = EvaluationContext(
            citizen_profile=FakeProfile(annual_income=28000, household_size=3),
            dynamic_thresholds={"fpl_threshold": fpl_threshold},
        )
        result = evaluator.evaluate(rule, ctx)
        assert result.passed is True
        assert result.expected == 33566


# ─── Rule Parser ─────────────────────────────────────────────────────────────

class TestRuleParser:
    def test_parse_simple_comparison(self):
        parser = RuleParser()
        spec = parser.from_dsl(
            "annual_income <= 33500", rule_code="R1",
            rule_type="income", description="Income limit",
        )
        leaf = spec.expression
        assert isinstance(leaf, RuleLeaf)
        assert leaf.field == "annual_income"
        assert leaf.operator == Operator.LTE
        assert leaf.value == 33500

    def test_parse_in_list(self):
        parser = RuleParser()
        spec = parser.from_dsl(
            "citizenship_status IN ['us_citizen', 'permanent_resident']",
            rule_code="R2", rule_type="citizenship", description="Cit.",
        )
        assert spec.expression.operator == Operator.IN
        assert "us_citizen" in spec.expression.value

    def test_parse_range(self):
        parser = RuleParser()
        spec = parser.from_dsl("age RANGE [18, 64]", rule_code="R3",
                               rule_type="age", description="Working age")
        assert spec.expression.operator == Operator.RANGE
        assert spec.expression.value == [18, 64]

    def test_parse_and_or(self):
        parser = RuleParser()
        spec = parser.from_dsl(
            "age >= 65 OR is_disabled == TRUE", rule_code="R4",
            rule_type="categorical", description="SSI categorical",
        )
        assert isinstance(spec.expression, RuleGroup)
        assert spec.expression.op == LogicalOp.OR
        assert len(spec.expression.children) == 2

    def test_parse_nested_with_parens(self):
        parser = RuleParser()
        spec = parser.from_dsl(
            "age >= 18 AND (is_veteran == TRUE OR is_disabled == TRUE)",
            rule_code="R5", rule_type="composite", description="x",
        )
        assert isinstance(spec.expression, RuleGroup)
        assert spec.expression.op == LogicalOp.AND
        nested = spec.expression.children[1]
        assert isinstance(nested, RuleGroup)
        assert nested.op == LogicalOp.OR

    def test_parse_exists(self):
        parser = RuleParser()
        spec = parser.from_dsl("ssn EXISTS", rule_code="R6",
                               rule_type="procedural", description="SSN required")
        assert spec.expression.operator == Operator.EXISTS

    def test_parse_not(self):
        parser = RuleParser()
        spec = parser.from_dsl(
            "NOT is_veteran == TRUE", rule_code="R7",
            rule_type="composite", description="non-veteran",
        )
        assert isinstance(spec.expression, RuleGroup)
        assert spec.expression.op == LogicalOp.NOT

    def test_parse_error_on_garbage(self):
        parser = RuleParser()
        with pytest.raises(RuleParseError):
            parser.from_dsl("@@@", rule_code="R8", rule_type="x", description="x")


# ─── Confidence Scorer ───────────────────────────────────────────────────────

class TestConfidenceScorer:
    def test_high_when_all_clean(self, jane, snap_rules):
        evaluator = RuleEvaluator()
        ctx = EvaluationContext(citizen_profile=jane)
        evals = evaluator.evaluate_batch(snap_rules, ctx)
        breakdown = ConfidenceScorer().score(evals, jane)
        assert breakdown.overall >= 0.85
        assert breakdown.tier == "high"
        assert breakdown.requires_review is False

    def test_low_when_contradictions(self, jane, snap_rules):
        evaluator = RuleEvaluator()
        ctx = EvaluationContext(citizen_profile=jane)
        evals = evaluator.evaluate_batch(snap_rules, ctx)
        breakdown = ConfidenceScorer().score(
            evals, jane,
            contradictions=["Income reported inconsistently", "Household size unclear"],
        )
        assert breakdown.overall < 0.85
        assert any(p.name == "contradiction_penalty" for p in breakdown.penalties)

    def test_low_when_missing_data(self, snap_rules):
        evaluator = RuleEvaluator()
        empty = FakeProfile()
        ctx = EvaluationContext(citizen_profile=empty)
        evals = evaluator.evaluate_batch(snap_rules, ctx)
        breakdown = ConfidenceScorer().score(evals, empty)
        assert breakdown.overall < 0.60
        assert breakdown.tier == "low"
        assert breakdown.requires_review is True

    def test_borderline_penalty(self, jane, snap_rules):
        evaluator = RuleEvaluator()
        ctx = EvaluationContext(citizen_profile=jane)
        evals = evaluator.evaluate_batch(snap_rules, ctx)
        breakdown = ConfidenceScorer().score(
            evals, jane,
            borderline_field_thresholds=[("annual_income", 32500, 33500)],
        )
        assert any(p.name == "borderline_penalty" for p in breakdown.penalties)

    def test_factor_weights_sum_correctly(self, jane, snap_rules):
        evaluator = RuleEvaluator()
        evals = evaluator.evaluate_batch(snap_rules, EvaluationContext(citizen_profile=jane))
        breakdown = ConfidenceScorer().score(evals, jane)
        assert 0.0 <= breakdown.overall <= 1.0

    def test_why_not_higher_when_below_threshold(self, snap_rules):
        evaluator = RuleEvaluator()
        sparse = FakeProfile(annual_income=28000)  # missing citizenship and household_size
        evals = evaluator.evaluate_batch(snap_rules, EvaluationContext(citizen_profile=sparse))
        breakdown = ConfidenceScorer().score(evals, sparse)
        assert breakdown.why_not_higher is not None


# ─── Profile Validator ───────────────────────────────────────────────────────

class TestProfileValidator:
    def test_no_findings_on_clean_profile(self, jane, snap_rules):
        result = ProfileValidator().validate(jane, rules_to_evaluate=snap_rules)
        assert result.is_valid is True
        assert result.contradictions == []

    def test_detects_income_mismatch(self):
        bad = FakeProfile(annual_income=50000, monthly_income=2000)
        result = ProfileValidator().validate(bad)
        assert any("annual_income" in c.description and "monthly_income" in c.description
                   for c in result.contradictions)

    def test_detects_household_contradiction(self):
        bad = FakeProfile(household_size=2, number_of_children=3)
        result = ProfileValidator().validate(bad)
        assert any("number_of_children" in c.description for c in result.contradictions)

    def test_detects_borderline(self):
        edge = FakeProfile(annual_income=33000)  # 33500 threshold
        result = ProfileValidator().validate(
            edge, thresholds_by_field={"annual_income": (33500, "SNAP_INCOME")},
        )
        assert len(result.borderlines) == 1
        assert result.borderlines[0].field == "annual_income"

    def test_suggests_assumptions_for_missing_booleans(self):
        sparse = FakeProfile(age=30, state_of_residence="CA")
        result = ProfileValidator().validate(sparse)
        assumption_fields = {a.field for a in result.assumptions_needed}
        assert "is_disabled" in assumption_fields
        assert "is_veteran" in assumption_fields

    def test_detects_blocking_missing_fields(self, snap_rules):
        empty = FakeProfile()
        result = ProfileValidator().validate(empty, rules_to_evaluate=snap_rules)
        assert any(m.blocking for m in result.missing_required_fields)
        assert result.is_valid is False


# ─── Audit Writer & Viewer ───────────────────────────────────────────────────

class TestAudit:
    @pytest.mark.asyncio
    async def test_audit_record_persisted_with_checksum(self, jane, snap_rules):
        backend = InMemoryAuditBackend()
        writer = AuditWriter(backend=backend)

        engine = EligibilityEngine(
            audit_writer=writer,
            config=EngineConfig(use_llm_reasoning=False, write_audit_record=True),
        )
        response = await engine.evaluate(
            citizen_profile=jane,
            program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules, citizen_id="c_42",
        )
        assert response.audit_record_id is not None
        record = await backend.get(response.audit_record_id)
        assert record is not None
        assert record.checksum is not None
        assert writer.verify_checksum(record) is True

    @pytest.mark.asyncio
    async def test_audit_tampering_detected(self, jane, snap_rules):
        backend = InMemoryAuditBackend()
        writer = AuditWriter(backend=backend)
        engine = EligibilityEngine(
            audit_writer=writer,
            config=EngineConfig(use_llm_reasoning=False),
        )
        response = await engine.evaluate(
            citizen_profile=jane, program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules, citizen_id="c_1",
        )
        record = await backend.get(response.audit_record_id)
        # Tamper
        record.confidence = 0.99
        assert writer.verify_checksum(record) is False

    @pytest.mark.asyncio
    async def test_append_only_enforcement(self):
        backend = InMemoryAuditBackend()
        record = AuditRecord(
            decision_id="d1", benefit_id="b1", program_code="X",
            verdict="eligible", eligible=True, confidence=0.9, reasoning="x",
        )
        await backend.insert(record)
        with pytest.raises(ValueError):
            await backend.insert(record)

    @pytest.mark.asyncio
    async def test_viewer_render(self, jane, snap_rules):
        backend = InMemoryAuditBackend()
        engine = EligibilityEngine(
            audit_writer=AuditWriter(backend=backend),
            config=EngineConfig(use_llm_reasoning=False),
        )
        response = await engine.evaluate(
            citizen_profile=jane, program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules, citizen_id="c_1",
        )
        viewer = AuditViewer(backend=backend)
        view = await viewer.render(response.audit_record_id)
        assert view is not None
        assert view.program_code == "SNAP"
        assert view.integrity_verified is True
        assert "SNAP" in view.headline


# ─── End-to-end engine ───────────────────────────────────────────────────────

class TestEligibilityEngine:
    @pytest.mark.asyncio
    async def test_jane_is_eligible_for_snap(self, jane, snap_rules):
        engine = EligibilityEngine(config=EngineConfig(use_llm_reasoning=False))
        response = await engine.evaluate(
            citizen_profile=jane, program_code="SNAP",
            program_name="Supplemental Nutrition Assistance Program",
            benefit_id="b_snap", rules=snap_rules,
        )
        assert response.eligible is True
        assert response.verdict == EligibilityVerdict.ELIGIBLE
        assert response.confidence >= 0.80
        assert response.escalation_required is False
        assert len(response.matched_rules) == 3
        assert len(response.failed_rules) == 0
        assert len(response.citations) >= 2

    @pytest.mark.asyncio
    async def test_high_income_is_ineligible(self, snap_rules):
        rich = FakeProfile(
            annual_income=200000, citizenship_status="us_citizen",
            household_size=3, age=40,
        )
        engine = EligibilityEngine(config=EngineConfig(use_llm_reasoning=False))
        response = await engine.evaluate(
            citizen_profile=rich, program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules,
        )
        assert response.eligible is False
        assert response.verdict == EligibilityVerdict.INELIGIBLE
        assert len(response.failed_rules) >= 1

    @pytest.mark.asyncio
    async def test_missing_data_returns_insufficient_data(self, snap_rules):
        empty = FakeProfile()
        engine = EligibilityEngine(config=EngineConfig(use_llm_reasoning=False))
        response = await engine.evaluate(
            citizen_profile=empty, program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules,
        )
        assert response.verdict == EligibilityVerdict.INSUFFICIENT_DATA
        assert response.eligible is False
        assert response.escalation_required is True
        assert len(response.missing_information) > 0

    @pytest.mark.asyncio
    async def test_disabled_young_adult_qualifies_for_ssi(self, ssi_rules):
        p = FakeProfile(
            age=35, is_disabled=True, monthly_income=500,
            citizenship_status="us_citizen", household_size=1,
        )
        engine = EligibilityEngine(config=EngineConfig(use_llm_reasoning=False))
        response = await engine.evaluate(
            citizen_profile=p, program_code="SSI", benefit_id="b_ssi",
            rules=ssi_rules,
        )
        assert response.eligible is True
        assert response.verdict == EligibilityVerdict.ELIGIBLE

    @pytest.mark.asyncio
    async def test_uses_llm_reasoning_when_enabled(self, jane, snap_rules):
        mock_reasoner = AsyncMock(spec=LLMReasoner)
        mock_reasoner.explain.return_value = ReasoningOutput(
            one_line_summary="You qualify for SNAP.",
            reasoning="Based on your income and citizenship, you appear eligible.",
            why_eligible=["Income below threshold", "US citizen"],
            why_not_eligible=[], assumptions=[], suggested_next_steps=["Apply online"],
            narrative_confidence=0.92,
        )
        engine = EligibilityEngine(reasoner=mock_reasoner)
        response = await engine.evaluate(
            citizen_profile=jane, program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules,
        )
        assert response.reasoning.startswith("Based on your income")
        assert mock_reasoner.explain.called

    @pytest.mark.asyncio
    async def test_response_includes_audit_record_id(self, jane, snap_rules):
        engine = EligibilityEngine(config=EngineConfig(use_llm_reasoning=False))
        response = await engine.evaluate(
            citizen_profile=jane, program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules, citizen_id="c_42",
        )
        assert response.audit_record_id is not None

    @pytest.mark.asyncio
    async def test_contradiction_triggers_human_review(self, snap_rules):
        contradictory = FakeProfile(
            age=15, is_veteran=True, annual_income=10000,
            citizenship_status="us_citizen", household_size=2,
        )
        engine = EligibilityEngine(config=EngineConfig(use_llm_reasoning=False))
        response = await engine.evaluate(
            citizen_profile=contradictory, program_code="SNAP", benefit_id="b_snap",
            rules=snap_rules,
        )
        assert response.verdict == EligibilityVerdict.REQUIRES_HUMAN
        assert response.escalation_required is True

    @pytest.mark.asyncio
    async def test_reproducibility(self, jane, snap_rules):
        engine = EligibilityEngine(config=EngineConfig(use_llm_reasoning=False))
        r1 = await engine.evaluate(citizen_profile=jane, program_code="SNAP",
                                   benefit_id="b_snap", rules=snap_rules)
        r2 = await engine.evaluate(citizen_profile=jane, program_code="SNAP",
                                   benefit_id="b_snap", rules=snap_rules)
        assert r1.verdict == r2.verdict
        assert r1.confidence == r2.confidence
        assert [h.rule_code for h in r1.matched_rules] == [h.rule_code for h in r2.matched_rules]
