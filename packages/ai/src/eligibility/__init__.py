"""
Explainable Eligibility Engine.

Architecture:
    Rule Engine  +  LLM Reasoning  +  Confidence Engine  +  Audit Trail
       ↓               ↓                  ↓                   ↓
    Deterministic   Human-readable    Multi-factor       Immutable record
    rule eval       explanations      scoring            of every decision

NOT a prompt asking "is this person eligible?". A structured pipeline:
    Validate → Evaluate rules → Score confidence → LLM reasoning → Audit log
"""
from .schemas.decision import (
    EligibilityVerdict, EligibilityResponse, RuleHit, MissingField, Assumption, Citation,
)
from .schemas.rule import (
    RuleSpec, RuleNode, RuleLeaf, RuleGroup, Operator, LogicalOp,
)
from .schemas.audit import AuditRecord, AuditEventKind
from .schemas.confidence import ConfidenceBreakdown, ConfidenceFactor

from .engine.eligibility_engine import EligibilityEngine, EngineConfig
from .rules.parser import RuleParser, RuleParseError
from .rules.evaluator import RuleEvaluator, EvaluationContext
from .rules.expressions import ExpressionEngine
from .reasoning.reasoner import LLMReasoner
from .confidence.scorer import ConfidenceScorer
from .audit.writer import AuditWriter
from .audit.viewer import AuditViewer
from .validators.profile_validator import ProfileValidator

__all__ = [
    # Schemas
    "EligibilityVerdict", "EligibilityResponse", "RuleHit", "MissingField", "Assumption", "Citation",
    "RuleSpec", "RuleNode", "RuleLeaf", "RuleGroup", "Operator", "LogicalOp",
    "AuditRecord", "AuditEventKind",
    "ConfidenceBreakdown", "ConfidenceFactor",
    # Engine
    "EligibilityEngine", "EngineConfig",
    # Rules
    "RuleParser", "RuleParseError",
    "RuleEvaluator", "EvaluationContext",
    "ExpressionEngine",
    # Reasoning
    "LLMReasoner",
    # Confidence
    "ConfidenceScorer",
    # Audit
    "AuditWriter", "AuditViewer",
    # Validators
    "ProfileValidator",
]
