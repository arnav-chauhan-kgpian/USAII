"""
Production-quality seed data for 9 benefit programs.

Each program is fully specified: Benefit + EligibilityRules + DocumentRequirements +
ApplicationProcess + RELATED_TO edges to other programs.

Programs:
  1. SNAP                       (USDA, food)
  2. SSI                        (SSA, disability/elderly)
  3. Medicaid                   (CMS, healthcare)
  4. CHIP                       (CMS, child healthcare)
  5. Section 8 Housing Voucher  (HUD, housing)
  6. VA Health Care             (VA, veteran healthcare)
  7. Unemployment Insurance     (DOL, unemployment)
  8. CCDF Child Care Assistance (HHS, child care)
  9. Federal Pell Grant         (Dept of Education, education)
"""
from __future__ import annotations

from typing import NamedTuple

from ...entities import (
    Benefit, EligibilityRule, DocumentRequirement, ApplicationProcess, ApplicationStep,
    RelationshipEdge, BenefitType, RenewalFrequency, RuleType, VerificationType, EdgeType,
    BenefitAmount, IncomeThreshold,
)


class SeedBundle(NamedTuple):
    benefits: list[Benefit]
    rules: list[EligibilityRule]
    documents: list[DocumentRequirement]
    applications: list[ApplicationProcess]
    related_edges: list[RelationshipEdge]


# ─────────────────────────────────────────────────────────────────────────────
# 1. SNAP
# ─────────────────────────────────────────────────────────────────────────────

SNAP = Benefit(
    id="benefit_snap",
    program_code="SNAP",
    name="Supplemental Nutrition Assistance Program",
    short_name="SNAP",
    description=(
        "SNAP (Supplemental Nutrition Assistance Program) provides monthly food benefits to help "
        "low-income individuals and families buy groceries at authorized retailers. Benefits are loaded "
        "monthly onto an EBT (Electronic Benefits Transfer) card."
    ),
    eligibility_summary=(
        "Generally, households must have gross income at or below 130% of the Federal Poverty Level "
        "and net income at or below 100% FPL. Citizenship and asset limits also apply."
    ),
    agency="USDA Food and Nutrition Service",
    federal_or_state="federal",
    state=None,
    program_type=BenefitType.FOOD,
    benefit_amount=BenefitAmount(
        type="range", min_value=23, max_value=1751,
        unit="usd_monthly",
        formula_explanation="Max allotment minus 30% of net household income, varies by household size.",
    ),
    renewal_frequency=RenewalFrequency.BIANNUAL,
    official_url="https://www.fns.usda.gov/snap/recipient/how-apply",
    tags=["food", "groceries", "low_income", "monthly", "ebt", "food_stamps", "nutrition"],
    alternative_names=["Food Stamps", "EBT"],
)

SNAP_RULES = [
    EligibilityRule(
        benefit_id="benefit_snap", rule_code="SNAP_GROSS_INCOME",
        rule_type=RuleType.INCOME,
        description="Gross monthly income must be at or below 130% of the Federal Poverty Level.",
        income_limit=IncomeThreshold(unit="pct_fpl", value=130.0, gross_or_net="gross",
                                     household_size_adjusted=True),
        operator="lte", threshold_value=130.0, threshold_unit="pct_fpl",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="7 CFR 273.9(a)",
    ),
    EligibilityRule(
        benefit_id="benefit_snap", rule_code="SNAP_NET_INCOME",
        rule_type=RuleType.INCOME,
        description="Net monthly income (after allowable deductions) must be at or below 100% FPL.",
        income_limit=IncomeThreshold(unit="pct_fpl", value=100.0, gross_or_net="net",
                                     household_size_adjusted=True),
        operator="lte", threshold_value=100.0, threshold_unit="pct_fpl",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="7 CFR 273.9(b)",
    ),
    EligibilityRule(
        benefit_id="benefit_snap", rule_code="SNAP_CITIZENSHIP",
        rule_type=RuleType.CITIZENSHIP,
        description="Must be a US citizen or qualified non-citizen (LPR after 5 years, refugees, asylees).",
        citizenship_requirement=["us_citizen", "permanent_resident", "refugee", "asylee"],
        operator="in", is_hard_requirement=True, weight=1.0,
        regulatory_citation="7 CFR 273.4",
    ),
    EligibilityRule(
        benefit_id="benefit_snap", rule_code="SNAP_ASSETS",
        rule_type=RuleType.ASSET,
        description="Countable resources must not exceed $2,750 ($4,250 if elderly or disabled member).",
        operator="lte", threshold_value=2750.0, threshold_unit="usd",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="7 CFR 273.8",
    ),
    EligibilityRule(
        benefit_id="benefit_snap", rule_code="SNAP_WORK_REQ_ABAWDS",
        rule_type=RuleType.EMPLOYMENT,
        description="Able-bodied adults without dependents (18-54) must work or train ≥20 hrs/week.",
        special_conditions=["ABAWD time limit: 3 months in 36 unless meeting work requirement"],
        is_hard_requirement=False, weight=0.5,
        regulatory_citation="7 CFR 273.24",
    ),
]

SNAP_DOCS = [
    DocumentRequirement(benefit_id="benefit_snap", name="Proof of Identity",
        document_type="government_id", required=True,
        alternatives=["passport", "drivers_license", "state_id", "birth_certificate"],
        verification_type=VerificationType.DOCUMENT_UPLOAD,
        example_documents=["Driver's license", "State ID", "Passport"]),
    DocumentRequirement(benefit_id="benefit_snap", name="Proof of Income",
        document_type="proof_of_income", required=True,
        alternatives=["pay_stub", "tax_return", "unemployment_letter", "self_employment_records"],
        verification_type=VerificationType.DOCUMENT_UPLOAD, expiry_window_days=30,
        example_documents=["Pay stubs (last 30 days)", "W-2", "Award letters"]),
    DocumentRequirement(benefit_id="benefit_snap", name="Proof of Residency",
        document_type="utility_bill", required=True, expiry_window_days=60,
        alternatives=["lease_agreement", "mortgage_statement"],
        verification_type=VerificationType.DOCUMENT_UPLOAD,
        example_documents=["Utility bill (last 60 days)", "Lease", "Mortgage statement"]),
    DocumentRequirement(benefit_id="benefit_snap", name="Bank Statements",
        document_type="bank_statement", required=True,
        verification_type=VerificationType.DOCUMENT_UPLOAD, expiry_window_days=30,
        example_documents=["Most recent bank statement, all accounts"]),
    DocumentRequirement(benefit_id="benefit_snap", name="Social Security Numbers",
        document_type="social_security_card", required=False,
        verification_type=VerificationType.SELF_ATTESTATION,
        example_documents=["SSN card or self-attestation for all household members"]),
]

SNAP_APP = ApplicationProcess(
    benefit_id="benefit_snap",
    steps=[
        ApplicationStep(order=1, title="Find your state's SNAP application portal",
            description="Each state runs its own SNAP program. Use the USDA state directory to find yours.",
            estimated_minutes=2),
        ApplicationStep(order=2, title="Complete the application form",
            description="Provide household, income, expenses, and citizenship details.",
            estimated_minutes=25),
        ApplicationStep(order=3, title="Upload supporting documents",
            description="Upload proof of identity, income, residency, and bank statements.",
            estimated_minutes=10),
        ApplicationStep(order=4, title="Complete eligibility interview",
            description="A caseworker will interview you (phone or in-person) within 30 days.",
            estimated_minutes=30),
        ApplicationStep(order=5, title="Receive determination and EBT card",
            description="If approved, you'll receive your EBT card and benefits within 30 days "
                       "(7 days for expedited).", estimated_minutes=0),
    ],
    deadlines=["Rolling enrollment - apply anytime"],
    estimated_total_minutes=70,
    online_available=True, online_url="https://www.fns.usda.gov/snap/state-directory",
    phone_available=True, phone_number="1-800-221-5689",
    in_person_available=True, office_locator_url="https://www.fns.usda.gov/snap/state-directory",
    typical_processing_days=30,
    expedited_processing_available=True,
    expedited_criteria=[
        "Household income < $150 AND liquid resources ≤ $100",
        "Combined gross income + liquid resources < monthly rent and utilities",
        "Migrant/seasonal farmworker households with destitute status",
    ],
)

# ─────────────────────────────────────────────────────────────────────────────
# 2. SSI
# ─────────────────────────────────────────────────────────────────────────────

SSI = Benefit(
    id="benefit_ssi",
    program_code="SSI",
    name="Supplemental Security Income",
    short_name="SSI",
    description=(
        "SSI provides monthly cash payments to people who are 65+, blind, or disabled and have very "
        "limited income and resources. SSI is needs-based, unlike SSDI which is work-history-based."
    ),
    eligibility_summary=(
        "Must be 65+, blind, OR have a qualifying disability. Income and resource limits apply: $943/month "
        "federal benefit rate ($1,415 for couples) less countable income. Resource limit: $2,000 individual."
    ),
    agency="Social Security Administration",
    federal_or_state="federal",
    program_type=BenefitType.DISABILITY,
    benefit_amount=BenefitAmount(
        type="range", min_value=0, max_value=943, unit="usd_monthly",
        formula_explanation="Federal benefit rate ($943 individual / $1,415 couple) minus countable income.",
    ),
    renewal_frequency=RenewalFrequency.CONTINUOUS,
    official_url="https://www.ssa.gov/ssi/",
    tags=["disability", "elderly", "blind", "cash_assistance", "low_income", "monthly"],
)

SSI_RULES = [
    EligibilityRule(
        benefit_id="benefit_ssi", rule_code="SSI_AGE_OR_DISABILITY",
        rule_type=RuleType.CATEGORICAL,
        description="Must be 65+, blind, OR have a qualifying disability (per SSA medical criteria).",
        age_requirement={"min": 65, "or_disability": True},
        special_conditions=["Qualifying disability per SSA Listing of Impairments OR substantial gainful activity test"],
        operator="or", is_hard_requirement=True, weight=1.0,
        regulatory_citation="42 U.S.C. § 1382",
    ),
    EligibilityRule(
        benefit_id="benefit_ssi", rule_code="SSI_INCOME",
        rule_type=RuleType.INCOME,
        description="Countable income must be below the federal benefit rate ($943/month individual).",
        operator="lt", threshold_value=943.0, threshold_unit="usd_monthly",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="20 CFR 416.1100",
    ),
    EligibilityRule(
        benefit_id="benefit_ssi", rule_code="SSI_RESOURCES",
        rule_type=RuleType.ASSET,
        description="Countable resources must not exceed $2,000 individual / $3,000 couple.",
        operator="lte", threshold_value=2000.0, threshold_unit="usd",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="20 CFR 416.1205",
    ),
    EligibilityRule(
        benefit_id="benefit_ssi", rule_code="SSI_CITIZENSHIP",
        rule_type=RuleType.CITIZENSHIP,
        description="Must be a US citizen or qualified alien.",
        citizenship_requirement=["us_citizen", "permanent_resident", "refugee", "asylee"],
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="42 U.S.C. § 1382c(a)(1)(B)",
    ),
]

SSI_DOCS = [
    DocumentRequirement(benefit_id="benefit_ssi", name="Social Security Number",
        document_type="social_security_card", required=True,
        verification_type=VerificationType.GOVERNMENT_VERIFY),
    DocumentRequirement(benefit_id="benefit_ssi", name="Proof of Age",
        document_type="birth_certificate", required=True,
        alternatives=["passport", "drivers_license"],
        verification_type=VerificationType.DOCUMENT_UPLOAD),
    DocumentRequirement(benefit_id="benefit_ssi", name="Medical Records",
        document_type="medical_records", required=True,
        verification_type=VerificationType.THIRD_PARTY,
        example_documents=["Treatment records from all doctors", "Hospital records", "Test results"]),
    DocumentRequirement(benefit_id="benefit_ssi", name="Bank Statements",
        document_type="bank_statement", required=True,
        verification_type=VerificationType.DOCUMENT_UPLOAD, expiry_window_days=30),
    DocumentRequirement(benefit_id="benefit_ssi", name="Proof of Disability (if claiming)",
        document_type="proof_of_disability", required=False,
        verification_type=VerificationType.THIRD_PARTY,
        example_documents=["Doctor reports", "Therapist evaluations"]),
]

SSI_APP = ApplicationProcess(
    benefit_id="benefit_ssi",
    steps=[
        ApplicationStep(order=1, title="Schedule SSA appointment",
            description="Call 1-800-772-1213 to schedule an SSI application appointment.",
            estimated_minutes=15),
        ApplicationStep(order=2, title="Complete SSA-8000-BK application",
            description="Fill out the SSI application form (online or with SSA representative).",
            estimated_minutes=60),
        ApplicationStep(order=3, title="Provide medical documentation",
            description="Submit medical records, doctor contacts. SSA may request additional exams.",
            estimated_minutes=30),
        ApplicationStep(order=4, title="Disability Determination Services review",
            description="State DDS reviews medical evidence (typically 3-5 months).",
            estimated_minutes=0),
        ApplicationStep(order=5, title="Receive decision",
            description="Approval, denial (with appeal rights), or request for more information.",
            estimated_minutes=0),
    ],
    deadlines=["Rolling enrollment - apply anytime"],
    estimated_total_minutes=105,
    online_available=True, online_url="https://www.ssa.gov/apply/ssi",
    phone_available=True, phone_number="1-800-772-1213",
    in_person_available=True, office_locator_url="https://secure.ssa.gov/ICON/main.jsp",
    typical_processing_days=120,
    expedited_processing_available=True,
    expedited_criteria=["Presumptive disability conditions (e.g. ALS)", "Terminal illness", "Compassionate Allowance list"],
)

# ─────────────────────────────────────────────────────────────────────────────
# 3. Medicaid
# ─────────────────────────────────────────────────────────────────────────────

MEDICAID = Benefit(
    id="benefit_medicaid",
    program_code="MEDICAID",
    name="Medicaid",
    description=(
        "Medicaid provides free or low-cost comprehensive health coverage to eligible low-income adults, "
        "children, pregnant women, elderly adults, and people with disabilities. Joint federal-state program "
        "with state-specific eligibility variations."
    ),
    eligibility_summary=(
        "In expansion states: adults with income up to 138% FPL. Non-expansion states: typically only "
        "parents/caretakers, pregnant women, children, elderly, and disabled qualify. State residency required."
    ),
    agency="Centers for Medicare & Medicaid Services",
    federal_or_state="federal",
    program_type=BenefitType.HEALTHCARE,
    benefit_amount=BenefitAmount(type="varies", unit="free_service",
        formula_explanation="Free comprehensive health coverage (or very low copays)"),
    renewal_frequency=RenewalFrequency.ANNUAL,
    official_url="https://www.healthcare.gov/medicaid-chip/",
    tags=["healthcare", "insurance", "free_coverage", "low_income", "pregnancy", "children", "elderly", "disability"],
)

MEDICAID_RULES = [
    EligibilityRule(
        benefit_id="benefit_medicaid", rule_code="MEDICAID_INCOME_EXPANSION",
        rule_type=RuleType.INCOME,
        description="In Medicaid expansion states, adults with income at or below 138% FPL qualify.",
        income_limit=IncomeThreshold(unit="pct_fpl", value=138.0, gross_or_net="gross",
                                     household_size_adjusted=True),
        operator="lte", threshold_value=138.0, threshold_unit="pct_fpl",
        is_hard_requirement=True, weight=1.0,
        special_conditions=["Applies only in expansion states; check state-specific rules"],
        regulatory_citation="42 CFR 435.119",
    ),
    EligibilityRule(
        benefit_id="benefit_medicaid", rule_code="MEDICAID_PREGNANT",
        rule_type=RuleType.CATEGORICAL,
        description="Pregnant women up to 200%+ FPL qualify (state-specific thresholds; minimum 138% FPL).",
        is_hard_requirement=False, weight=0.8,
        regulatory_citation="42 CFR 435.116",
    ),
    EligibilityRule(
        benefit_id="benefit_medicaid", rule_code="MEDICAID_CITIZENSHIP",
        rule_type=RuleType.CITIZENSHIP,
        description="Must be US citizen or qualified non-citizen (5-year bar applies to most adult LPRs).",
        citizenship_requirement=["us_citizen", "permanent_resident", "refugee", "asylee"],
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="42 CFR 435.406",
    ),
    EligibilityRule(
        benefit_id="benefit_medicaid", rule_code="MEDICAID_RESIDENCY",
        rule_type=RuleType.RESIDENCY,
        description="Must be a resident of the state where applying.",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="42 CFR 435.403",
    ),
]

MEDICAID_DOCS = [
    DocumentRequirement(benefit_id="benefit_medicaid", name="Government ID",
        document_type="government_id", required=True,
        alternatives=["passport", "drivers_license", "state_id"]),
    DocumentRequirement(benefit_id="benefit_medicaid", name="Proof of Income",
        document_type="proof_of_income", required=True, expiry_window_days=30,
        alternatives=["pay_stub", "tax_return", "unemployment_letter"]),
    DocumentRequirement(benefit_id="benefit_medicaid", name="Proof of Citizenship/Status",
        document_type="birth_certificate", required=True,
        alternatives=["passport", "immigration_documents", "naturalization_certificate"]),
    DocumentRequirement(benefit_id="benefit_medicaid", name="Proof of Residency",
        document_type="utility_bill", required=True, expiry_window_days=60,
        alternatives=["lease_agreement", "mortgage_statement"]),
]

MEDICAID_APP = ApplicationProcess(
    benefit_id="benefit_medicaid",
    steps=[
        ApplicationStep(order=1, title="Apply via HealthCare.gov or state Medicaid agency",
            description="Most states accept applications through the federal Marketplace or directly.",
            estimated_minutes=10),
        ApplicationStep(order=2, title="Complete the application",
            description="Provide household, income, citizenship, residency information.",
            estimated_minutes=30),
        ApplicationStep(order=3, title="Submit verification documents",
            description="Upload requested documents (auto-pulled from federal data when possible).",
            estimated_minutes=10),
        ApplicationStep(order=4, title="Receive determination",
            description="Decision within 45 days (90 if disability-based).", estimated_minutes=0),
    ],
    deadlines=["Rolling enrollment - apply anytime; pregnant women receive presumptive eligibility"],
    estimated_total_minutes=50, online_available=True,
    online_url="https://www.healthcare.gov/apply-and-enroll/how-to-apply/",
    phone_available=True, phone_number="1-800-318-2596",
    typical_processing_days=45,
    expedited_processing_available=True,
    expedited_criteria=["Presumptive eligibility for pregnant women", "Disability-based applications"],
)

# ─────────────────────────────────────────────────────────────────────────────
# 4. CHIP
# ─────────────────────────────────────────────────────────────────────────────

CHIP = Benefit(
    id="benefit_chip",
    program_code="CHIP",
    name="Children's Health Insurance Program",
    short_name="CHIP",
    description=(
        "CHIP provides low-cost health coverage to children in families that earn too much to qualify for "
        "Medicaid but cannot afford private insurance. Covers doctor visits, immunizations, dental, vision, "
        "prescriptions, and hospital care."
    ),
    eligibility_summary=(
        "Children up to age 19 whose family income is above Medicaid limits but typically below 200%-300% FPL "
        "(state-specific). Some states cover pregnant women under CHIP."
    ),
    agency="Centers for Medicare & Medicaid Services",
    federal_or_state="federal",
    program_type=BenefitType.HEALTHCARE,
    benefit_amount=BenefitAmount(type="varies", unit="free_service",
        formula_explanation="Low-cost or free coverage with nominal premiums in some states"),
    renewal_frequency=RenewalFrequency.ANNUAL,
    official_url="https://www.healthcare.gov/medicaid-chip/childrens-health-insurance-program/",
    tags=["children", "healthcare", "insurance", "low_cost", "pediatric", "dental", "vision"],
)

CHIP_RULES = [
    EligibilityRule(
        benefit_id="benefit_chip", rule_code="CHIP_AGE",
        rule_type=RuleType.AGE,
        description="Child must be under age 19.",
        age_requirement={"max": 18},
        operator="lte", threshold_value=18, threshold_unit="years",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="42 U.S.C. § 1397jj(b)(1)",
    ),
    EligibilityRule(
        benefit_id="benefit_chip", rule_code="CHIP_INCOME",
        rule_type=RuleType.INCOME,
        description="Family income typically up to 200% FPL (varies by state, up to 400% in NY/MA/DC).",
        income_limit=IncomeThreshold(unit="pct_fpl", value=200.0, gross_or_net="gross",
                                     household_size_adjusted=True),
        operator="lte", threshold_value=200.0, threshold_unit="pct_fpl",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="42 CFR 457.310",
    ),
    EligibilityRule(
        benefit_id="benefit_chip", rule_code="CHIP_NOT_MEDICAID_ELIGIBLE",
        rule_type=RuleType.CATEGORICAL,
        description="Child must not be eligible for Medicaid (CHIP fills the gap above Medicaid limits).",
        is_hard_requirement=True, weight=1.0,
    ),
    EligibilityRule(
        benefit_id="benefit_chip", rule_code="CHIP_CITIZENSHIP",
        rule_type=RuleType.CITIZENSHIP,
        description="Must be US citizen or qualified non-citizen; states may cover lawfully residing children without 5-year wait.",
        citizenship_requirement=["us_citizen", "permanent_resident", "refugee", "asylee"],
        is_hard_requirement=True, weight=1.0,
    ),
]

CHIP_DOCS = [
    DocumentRequirement(benefit_id="benefit_chip", name="Child's Birth Certificate",
        document_type="birth_certificate", required=True, verification_type=VerificationType.DOCUMENT_UPLOAD),
    DocumentRequirement(benefit_id="benefit_chip", name="Family Proof of Income",
        document_type="proof_of_income", required=True, expiry_window_days=30),
    DocumentRequirement(benefit_id="benefit_chip", name="Parent/Guardian ID",
        document_type="government_id", required=True),
    DocumentRequirement(benefit_id="benefit_chip", name="Proof of Residency",
        document_type="utility_bill", required=True, expiry_window_days=60),
]

CHIP_APP = ApplicationProcess(
    benefit_id="benefit_chip",
    steps=[
        ApplicationStep(order=1, title="Apply via state CHIP program or HealthCare.gov",
            description="Single application typically covers both Medicaid and CHIP.", estimated_minutes=5),
        ApplicationStep(order=2, title="Complete family application",
            description="Provide income, household, and child information.", estimated_minutes=25),
        ApplicationStep(order=3, title="Submit documents and verifications",
            description="Income proof, child's birth certificate, residency.", estimated_minutes=10),
        ApplicationStep(order=4, title="Receive determination and enrollment",
            description="Children typically enrolled within 30 days.", estimated_minutes=0),
    ],
    deadlines=["Rolling enrollment - children may be enrolled mid-year"],
    estimated_total_minutes=40, online_available=True,
    online_url="https://www.healthcare.gov/medicaid-chip/childrens-health-insurance-program/",
    phone_available=True, phone_number="1-877-543-7669",
    typical_processing_days=30,
)

# ─────────────────────────────────────────────────────────────────────────────
# 5. Section 8 Housing Choice Voucher
# ─────────────────────────────────────────────────────────────────────────────

SECTION8 = Benefit(
    id="benefit_section8",
    program_code="SECTION8",
    name="Housing Choice Voucher Program",
    short_name="Section 8",
    description=(
        "The Housing Choice Voucher program (Section 8) helps very low-income families, the elderly, and "
        "people with disabilities afford safe housing in the private market. Vouchers cover the difference "
        "between 30% of household income and the local fair market rent."
    ),
    eligibility_summary=(
        "Income must be below 50% of Area Median Income (AMI); 75% of vouchers go to families below 30% AMI. "
        "Citizenship required. Long waitlists (often years) in most metro areas."
    ),
    agency="Department of Housing and Urban Development",
    federal_or_state="federal",
    program_type=BenefitType.HOUSING,
    benefit_amount=BenefitAmount(type="formula", unit="usd_monthly",
        formula_explanation="Fair Market Rent minus 30% of adjusted monthly household income"),
    renewal_frequency=RenewalFrequency.ANNUAL,
    official_url="https://www.hud.gov/topics/housing_choice_voucher_program_section_8",
    tags=["housing", "rent_assistance", "voucher", "low_income", "long_waitlist", "ami"],
    alternative_names=["Section 8", "HCV", "Housing Voucher"],
)

SECTION8_RULES = [
    EligibilityRule(
        benefit_id="benefit_section8", rule_code="SECTION8_INCOME",
        rule_type=RuleType.INCOME,
        description="Family income must not exceed 50% of Area Median Income (AMI); 75% targeted to ≤30% AMI.",
        income_limit=IncomeThreshold(unit="pct_ami", value=50.0, gross_or_net="gross",
                                     household_size_adjusted=True),
        operator="lte", threshold_value=50.0, threshold_unit="pct_ami",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="24 CFR 5.603",
    ),
    EligibilityRule(
        benefit_id="benefit_section8", rule_code="SECTION8_CITIZENSHIP",
        rule_type=RuleType.CITIZENSHIP,
        description="Each family member must be US citizen or eligible non-citizen.",
        citizenship_requirement=["us_citizen", "permanent_resident", "refugee", "asylee"],
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="24 CFR 5.500",
    ),
    EligibilityRule(
        benefit_id="benefit_section8", rule_code="SECTION8_NO_CRIMINAL",
        rule_type=RuleType.CATEGORICAL,
        description="Cannot have lifetime registered sex offender status or methamphetamine production conviction.",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="24 CFR 5.856",
    ),
]

SECTION8_DOCS = [
    DocumentRequirement(benefit_id="benefit_section8", name="Government ID (all adults)",
        document_type="government_id", required=True),
    DocumentRequirement(benefit_id="benefit_section8", name="Birth Certificates (all members)",
        document_type="birth_certificate", required=True),
    DocumentRequirement(benefit_id="benefit_section8", name="Social Security Cards",
        document_type="social_security_card", required=True),
    DocumentRequirement(benefit_id="benefit_section8", name="Proof of Income (all sources)",
        document_type="proof_of_income", required=True, expiry_window_days=60),
    DocumentRequirement(benefit_id="benefit_section8", name="Bank Statements",
        document_type="bank_statement", required=True, expiry_window_days=30),
]

SECTION8_APP = ApplicationProcess(
    benefit_id="benefit_section8",
    steps=[
        ApplicationStep(order=1, title="Find your local Public Housing Agency (PHA)",
            description="Use HUD's PHA locator. Some PHAs have closed waitlists.", estimated_minutes=5),
        ApplicationStep(order=2, title="Apply for the waitlist",
            description="Submit pre-application. Waitlists may be lottery-based.", estimated_minutes=30),
        ApplicationStep(order=3, title="Wait for selection",
            description="Wait can be months to years depending on PHA.", estimated_minutes=0),
        ApplicationStep(order=4, title="Complete full eligibility review",
            description="Provide all documents; attend briefing.", estimated_minutes=120),
        ApplicationStep(order=5, title="Search for a unit",
            description="Find a unit that accepts vouchers; PHA inspects and approves.", estimated_minutes=0),
    ],
    deadlines=["Waitlist openings announced periodically - apply when waitlist opens"],
    estimated_total_minutes=180, online_available=True,
    online_url="https://www.hud.gov/program_offices/public_indian_housing/pha/contacts",
    phone_available=True, typical_processing_days=730,  # Often 2+ years
    expedited_processing_available=True,
    expedited_criteria=["Homelessness", "Domestic violence survivor", "Veteran with disability", "Aging out of foster care"],
)

# ─────────────────────────────────────────────────────────────────────────────
# 6. VA Health Care
# ─────────────────────────────────────────────────────────────────────────────

VA_HEALTH = Benefit(
    id="benefit_va_health",
    program_code="VA_HEALTH",
    name="VA Health Care",
    description=(
        "Comprehensive health care for eligible veterans including preventive care, primary care, mental "
        "health services, prescription drugs, and specialty care. Most veterans pay nothing or very little."
    ),
    eligibility_summary=(
        "Veterans who served in active military service and were not dishonorably discharged. Priority groups "
        "1-8 based on service-connected disabilities, income, and other factors."
    ),
    agency="Department of Veterans Affairs",
    federal_or_state="federal",
    program_type=BenefitType.VETERAN,
    benefit_amount=BenefitAmount(type="varies", unit="free_service",
        formula_explanation="Free or low-cost comprehensive health care"),
    renewal_frequency=RenewalFrequency.CONTINUOUS,
    official_url="https://www.va.gov/health-care/",
    tags=["veteran", "healthcare", "military", "disability", "mental_health"],
    alternative_names=["VA Healthcare", "VA Medical"],
)

VA_HEALTH_RULES = [
    EligibilityRule(
        benefit_id="benefit_va_health", rule_code="VA_HEALTH_SERVICE",
        rule_type=RuleType.VETERAN,
        description="Must have served active military service and not received dishonorable discharge.",
        veteran_requirement=True, is_hard_requirement=True, weight=1.0,
        regulatory_citation="38 CFR 17.36",
    ),
    EligibilityRule(
        benefit_id="benefit_va_health", rule_code="VA_HEALTH_MIN_SERVICE",
        rule_type=RuleType.VETERAN,
        description="Generally 24 months continuous active service required (exceptions for service-connected conditions).",
        special_conditions=["Exceptions: service-connected disability, discharge for hardship, reserve/guard activation"],
        is_hard_requirement=False, weight=0.5,
        regulatory_citation="38 U.S.C. § 5303A",
    ),
    EligibilityRule(
        benefit_id="benefit_va_health", rule_code="VA_HEALTH_PRIORITY",
        rule_type=RuleType.CATEGORICAL,
        description="Priority groups 1-8 determine enrollment access and copays.",
        special_conditions=[
            "Priority 1: 50%+ service-connected disability",
            "Priority 2-3: lower SC disability ratings",
            "Priority 5: low income (no SC)",
            "Priority 6: Agent Orange/Gulf War/PTSD without SC",
            "Priority 8: above income thresholds (limited enrollment)",
        ],
        is_hard_requirement=False, weight=0.7,
    ),
]

VA_HEALTH_DOCS = [
    DocumentRequirement(benefit_id="benefit_va_health", name="DD-214 (Discharge Papers)",
        document_type="veteran_discharge_papers", required=True,
        verification_type=VerificationType.DOCUMENT_UPLOAD,
        example_documents=["DD-214 Member 4 copy showing character of service"]),
    DocumentRequirement(benefit_id="benefit_va_health", name="Government ID",
        document_type="government_id", required=True,
        alternatives=["military_id", "drivers_license", "passport"]),
    DocumentRequirement(benefit_id="benefit_va_health", name="Income Information",
        document_type="proof_of_income", required=False,
        verification_type=VerificationType.SELF_ATTESTATION,
        example_documents=["Last year's tax return (for income-based priority)"]),
]

VA_HEALTH_APP = ApplicationProcess(
    benefit_id="benefit_va_health",
    steps=[
        ApplicationStep(order=1, title="Apply online via VA.gov",
            description="Use VA Form 10-10EZ online or call.", estimated_minutes=20),
        ApplicationStep(order=2, title="Submit DD-214",
            description="Upload discharge documentation.", estimated_minutes=5),
        ApplicationStep(order=3, title="Receive enrollment determination",
            description="VA assigns priority group and confirms enrollment.", estimated_minutes=0),
        ApplicationStep(order=4, title="Schedule initial appointment",
            description="VA medical center will contact you to schedule.", estimated_minutes=0),
    ],
    deadlines=["Rolling enrollment"],
    estimated_total_minutes=25, online_available=True, online_url="https://www.va.gov/health-care/apply/application/",
    phone_available=True, phone_number="1-877-222-8387", in_person_available=True,
    typical_processing_days=7,
    expedited_processing_available=True,
    expedited_criteria=["Combat veteran", "Service-connected disability", "Homeless veteran"],
)

# ─────────────────────────────────────────────────────────────────────────────
# 7. Unemployment Insurance
# ─────────────────────────────────────────────────────────────────────────────

UI = Benefit(
    id="benefit_ui",
    program_code="UI",
    name="Unemployment Insurance",
    description=(
        "State-administered cash benefits for workers who lose their job through no fault of their own. "
        "Replaces a percentage of weekly wages (typically ~50%) for up to 26 weeks (varies by state)."
    ),
    eligibility_summary=(
        "Must have lost job through no fault of your own (layoff, not termination for cause), meet state work-history "
        "requirements (typically base period earnings), and be actively seeking employment."
    ),
    agency="State Workforce Agencies (per Department of Labor)",
    federal_or_state="state",
    program_type=BenefitType.UNEMPLOYMENT,
    benefit_amount=BenefitAmount(type="range", min_value=200, max_value=1015, unit="usd_monthly",
        formula_explanation="~50% of previous wages, capped at state maximum (varies $235-$1015/week)"),
    renewal_frequency=RenewalFrequency.MONTHLY,
    official_url="https://www.dol.gov/general/topic/unemployment-insurance",
    tags=["unemployment", "job_loss", "wages", "weekly_benefit", "layoff"],
    alternative_names=["UI", "Unemployment", "Jobless Benefits"],
)

UI_RULES = [
    EligibilityRule(
        benefit_id="benefit_ui", rule_code="UI_JOB_LOSS_REASON",
        rule_type=RuleType.EMPLOYMENT,
        description="Must have lost job through no fault of your own (layoff, lack of work; NOT termination for cause).",
        employment_requirement={"reason_for_separation": ["layoff", "reduction_in_force", "lack_of_work"]},
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="State unemployment insurance laws",
    ),
    EligibilityRule(
        benefit_id="benefit_ui", rule_code="UI_WORK_HISTORY",
        rule_type=RuleType.EMPLOYMENT,
        description="Must meet state base-period earnings requirements (typically $1,500-$3,500 in highest quarter).",
        is_hard_requirement=True, weight=1.0,
    ),
    EligibilityRule(
        benefit_id="benefit_ui", rule_code="UI_AVAILABILITY",
        rule_type=RuleType.EMPLOYMENT,
        description="Must be able to work, available for work, and actively seeking employment.",
        special_conditions=["Weekly job search requirement (typically 3+ employer contacts/week)"],
        is_hard_requirement=True, weight=1.0,
    ),
    EligibilityRule(
        benefit_id="benefit_ui", rule_code="UI_CITIZENSHIP",
        rule_type=RuleType.CITIZENSHIP,
        description="Must be US citizen or authorized to work in the US.",
        citizenship_requirement=["us_citizen", "permanent_resident", "refugee", "asylee", "work_authorized"],
        is_hard_requirement=True, weight=1.0,
    ),
]

UI_DOCS = [
    DocumentRequirement(benefit_id="benefit_ui", name="Social Security Number",
        document_type="social_security_card", required=True),
    DocumentRequirement(benefit_id="benefit_ui", name="Government ID",
        document_type="government_id", required=True),
    DocumentRequirement(benefit_id="benefit_ui", name="Employment History (last 18 months)",
        document_type="proof_of_income", required=True,
        example_documents=["Employer names, addresses, dates of employment, gross wages"]),
    DocumentRequirement(benefit_id="benefit_ui", name="Reason for Separation Documentation",
        document_type="separation_notice", required=False,
        example_documents=["Layoff notice", "Termination letter", "Severance agreement"]),
]

UI_APP = ApplicationProcess(
    benefit_id="benefit_ui",
    steps=[
        ApplicationStep(order=1, title="Apply on your state's UI portal",
            description="Each state has its own UI program and portal.", estimated_minutes=10),
        ApplicationStep(order=2, title="Provide employment history",
            description="Last 18 months of employers with wages.", estimated_minutes=30),
        ApplicationStep(order=3, title="Wait for determination",
            description="State reviews claim (typically 2-3 weeks).", estimated_minutes=0),
        ApplicationStep(order=4, title="File weekly certification",
            description="Each week, certify that you remain eligible and report job searches.",
            estimated_minutes=15),
    ],
    deadlines=["File ASAP after job loss - first week is typically a waiting week with no benefits"],
    estimated_total_minutes=55, online_available=True, online_url="https://www.dol.gov/general/topic/unemployment-insurance/state",
    phone_available=True,
    typical_processing_days=21,
    expedited_processing_available=False,
)

# ─────────────────────────────────────────────────────────────────────────────
# 8. Child Care Assistance (CCDF)
# ─────────────────────────────────────────────────────────────────────────────

CCDF = Benefit(
    id="benefit_ccdf",
    program_code="CCDF",
    name="Child Care and Development Fund (Child Care Assistance)",
    short_name="CCDF",
    description=(
        "Federal block grant program (administered by states) that helps low-income working families pay for "
        "child care. Subsidies are paid directly to child care providers; families may pay a copay based on income."
    ),
    eligibility_summary=(
        "Parents must be working, in school, or in training. Family income typically below 85% of State Median Income. "
        "Children under 13 (under 19 for special needs). State-specific eligibility variations."
    ),
    agency="HHS Administration for Children and Families",
    federal_or_state="federal",
    program_type=BenefitType.CHILD_CARE,
    benefit_amount=BenefitAmount(type="formula", unit="usd_monthly",
        formula_explanation="Subsidy = state child care market rate minus family copay (sliding scale)"),
    renewal_frequency=RenewalFrequency.ANNUAL,
    official_url="https://www.acf.hhs.gov/occ",
    tags=["child_care", "daycare", "subsidies", "working_parents", "low_income"],
    alternative_names=["Child Care Subsidy", "CCAP"],
)

CCDF_RULES = [
    EligibilityRule(
        benefit_id="benefit_ccdf", rule_code="CCDF_INCOME",
        rule_type=RuleType.INCOME,
        description="Family income below 85% of State Median Income (SMI); states may set lower thresholds.",
        income_limit=IncomeThreshold(unit="pct_smi", value=85.0, gross_or_net="gross",
                                     household_size_adjusted=True),
        operator="lte", threshold_value=85.0, threshold_unit="pct_smi",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="45 CFR 98.20(a)(2)",
    ),
    EligibilityRule(
        benefit_id="benefit_ccdf", rule_code="CCDF_PARENT_ACTIVITY",
        rule_type=RuleType.EMPLOYMENT,
        description="Parents must be working, in education, or in training program.",
        employment_requirement={"status": ["employed", "in_school", "in_training"]},
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="45 CFR 98.20(a)(1)",
    ),
    EligibilityRule(
        benefit_id="benefit_ccdf", rule_code="CCDF_CHILD_AGE",
        rule_type=RuleType.AGE,
        description="Child must be under age 13 (under 19 for children with special needs).",
        age_requirement={"max": 12},
        operator="lte", threshold_value=12, threshold_unit="years",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="45 CFR 98.20(a)(3)",
    ),
]

CCDF_DOCS = [
    DocumentRequirement(benefit_id="benefit_ccdf", name="Proof of Working/School Status",
        document_type="employment_verification", required=True,
        example_documents=["Pay stubs", "School enrollment letter", "Training program letter"]),
    DocumentRequirement(benefit_id="benefit_ccdf", name="Proof of Income",
        document_type="proof_of_income", required=True, expiry_window_days=30),
    DocumentRequirement(benefit_id="benefit_ccdf", name="Child's Birth Certificate",
        document_type="birth_certificate", required=True),
    DocumentRequirement(benefit_id="benefit_ccdf", name="Parent ID",
        document_type="government_id", required=True),
]

CCDF_APP = ApplicationProcess(
    benefit_id="benefit_ccdf",
    steps=[
        ApplicationStep(order=1, title="Apply through your state's CCDF agency",
            description="Each state administers CCDF differently — find your state's portal.",
            estimated_minutes=10),
        ApplicationStep(order=2, title="Submit application and documents",
            description="Provide work/school proof, income, and child information.",
            estimated_minutes=30),
        ApplicationStep(order=3, title="Choose a participating provider",
            description="Most states require you to choose from licensed/registered providers.",
            estimated_minutes=60),
        ApplicationStep(order=4, title="Receive subsidy determination",
            description="Approval with copay calculation, or waitlist placement.", estimated_minutes=0),
    ],
    deadlines=["Often waitlisted in high-demand areas - apply early"],
    estimated_total_minutes=100, online_available=True, online_url="https://www.acf.hhs.gov/occ/map/ccdf-state-territory-and-tribal-contacts",
    phone_available=True,
    typical_processing_days=45,
)

# ─────────────────────────────────────────────────────────────────────────────
# 9. Federal Pell Grant
# ─────────────────────────────────────────────────────────────────────────────

PELL = Benefit(
    id="benefit_pell",
    program_code="PELL",
    name="Federal Pell Grant",
    short_name="Pell Grant",
    description=(
        "Federal grant for undergraduate students from low-income families to help pay for college. Unlike "
        "loans, Pell Grants do not need to be repaid. Maximum award for 2024-25 is $7,395."
    ),
    eligibility_summary=(
        "Undergraduate students with exceptional financial need (based on Student Aid Index from FAFSA). "
        "Must be enrolled at least half-time at an eligible institution, US citizen or eligible non-citizen."
    ),
    agency="US Department of Education",
    federal_or_state="federal",
    program_type=BenefitType.EDUCATION,
    benefit_amount=BenefitAmount(type="range", min_value=750, max_value=7395, unit="usd_annual",
        formula_explanation="Determined by Student Aid Index, cost of attendance, enrollment status, and full-year status"),
    renewal_frequency=RenewalFrequency.ANNUAL,
    official_url="https://studentaid.gov/understand-aid/types/grants/pell",
    tags=["education", "college", "grant", "no_repayment", "undergraduate", "fafsa", "scholarships"],
    alternative_names=["Pell", "Federal Grant"],
)

PELL_RULES = [
    EligibilityRule(
        benefit_id="benefit_pell", rule_code="PELL_UNDERGRAD",
        rule_type=RuleType.STUDENT,
        description="Must be an undergraduate student who has not earned a bachelor's or first professional degree.",
        student_requirement={"level": "undergraduate", "no_prior_degree": True},
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="34 CFR 690.6",
    ),
    EligibilityRule(
        benefit_id="benefit_pell", rule_code="PELL_FINANCIAL_NEED",
        rule_type=RuleType.INCOME,
        description="Must demonstrate financial need via FAFSA Student Aid Index (SAI ≤ specific threshold).",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="34 CFR 690.62",
        special_conditions=["For 2024-25, SAI must generally be below the maximum Pell threshold"],
    ),
    EligibilityRule(
        benefit_id="benefit_pell", rule_code="PELL_ENROLLMENT",
        rule_type=RuleType.STUDENT,
        description="Must be enrolled at least half-time at an eligible institution participating in Title IV.",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="34 CFR 690.8",
    ),
    EligibilityRule(
        benefit_id="benefit_pell", rule_code="PELL_CITIZENSHIP",
        rule_type=RuleType.CITIZENSHIP,
        description="Must be US citizen or eligible non-citizen (LPRs, refugees, asylees, certain others).",
        citizenship_requirement=["us_citizen", "permanent_resident", "refugee", "asylee"],
        is_hard_requirement=True, weight=1.0,
    ),
    EligibilityRule(
        benefit_id="benefit_pell", rule_code="PELL_SAP",
        rule_type=RuleType.STUDENT,
        description="Must maintain Satisfactory Academic Progress as defined by the institution.",
        is_hard_requirement=True, weight=1.0,
        regulatory_citation="34 CFR 668.34",
    ),
]

PELL_DOCS = [
    DocumentRequirement(benefit_id="benefit_pell", name="Social Security Number",
        document_type="social_security_card", required=True,
        verification_type=VerificationType.GOVERNMENT_VERIFY),
    DocumentRequirement(benefit_id="benefit_pell", name="Federal Tax Returns",
        document_type="tax_return", required=True,
        verification_type=VerificationType.GOVERNMENT_VERIFY,
        example_documents=["Prior-prior year tax return (2022 for 2024-25)", "IRS Data Retrieval Tool transcript"]),
    DocumentRequirement(benefit_id="benefit_pell", name="FSA ID",
        document_type="fsa_id", required=True,
        verification_type=VerificationType.GOVERNMENT_VERIFY),
]

PELL_APP = ApplicationProcess(
    benefit_id="benefit_pell",
    steps=[
        ApplicationStep(order=1, title="Create an FSA ID",
            description="Sign up at fsaid.ed.gov.", estimated_minutes=10),
        ApplicationStep(order=2, title="Complete the FAFSA",
            description="Submit the Free Application for Federal Student Aid.", estimated_minutes=60),
        ApplicationStep(order=3, title="Receive Student Aid Report",
            description="Review your SAR within 1-3 days of FAFSA submission.", estimated_minutes=10),
        ApplicationStep(order=4, title="Receive aid offer from your school",
            description="Your school will provide a financial aid offer including Pell if eligible.", estimated_minutes=0),
        ApplicationStep(order=5, title="Accept the grant",
            description="Accept your award through your school's financial aid portal.", estimated_minutes=10),
    ],
    deadlines=[
        "Federal: June 30 of academic year (e.g. June 30, 2025 for 2024-25)",
        "State and college deadlines vary - apply by Dec 1 to maximize state/institutional aid",
    ],
    estimated_total_minutes=90, online_available=True, online_url="https://studentaid.gov/h/apply-for-aid/fafsa",
    phone_available=True, phone_number="1-800-433-3243",
    typical_processing_days=3,
    expedited_processing_available=False,
)

# ─────────────────────────────────────────────────────────────────────────────
# Related-program edges
# ─────────────────────────────────────────────────────────────────────────────

RELATED_EDGES = [
    # SNAP ↔ Medicaid: very high co-occurrence
    RelationshipEdge(from_id="benefit_snap", to_id="benefit_medicaid", edge_type=EdgeType.RELATED_TO,
        weight=0.85, properties={"relationship": "frequent_co_enrollment",
        "description": "Most SNAP recipients also qualify for Medicaid"}),
    RelationshipEdge(from_id="benefit_medicaid", to_id="benefit_snap", edge_type=EdgeType.RELATED_TO,
        weight=0.85, properties={"relationship": "frequent_co_enrollment"}),

    # Medicaid ↔ CHIP: complementary for households with kids
    RelationshipEdge(from_id="benefit_medicaid", to_id="benefit_chip", edge_type=EdgeType.RELATED_TO,
        weight=0.90, properties={"relationship": "complementary",
        "description": "CHIP covers children whose family income is just above Medicaid limits"}),
    RelationshipEdge(from_id="benefit_chip", to_id="benefit_medicaid", edge_type=EdgeType.RELATED_TO,
        weight=0.90, properties={"relationship": "complementary"}),

    # SSI ↔ Medicaid: SSI recipients usually auto-enroll in Medicaid
    RelationshipEdge(from_id="benefit_ssi", to_id="benefit_medicaid", edge_type=EdgeType.RELATED_TO,
        weight=0.95, properties={"relationship": "auto_enrollment",
        "description": "SSI recipients are automatically Medicaid-eligible in 32 states"}),
    RelationshipEdge(from_id="benefit_medicaid", to_id="benefit_ssi", edge_type=EdgeType.RELATED_TO,
        weight=0.7, properties={"relationship": "potentially_eligible"}),

    # SNAP ↔ Section 8: both income-based, common co-eligibility
    RelationshipEdge(from_id="benefit_snap", to_id="benefit_section8", edge_type=EdgeType.RELATED_TO,
        weight=0.60, properties={"relationship": "shared_eligibility"}),
    RelationshipEdge(from_id="benefit_section8", to_id="benefit_snap", edge_type=EdgeType.RELATED_TO,
        weight=0.60, properties={"relationship": "shared_eligibility"}),

    # UI → SNAP/Medicaid: job loss leads to other benefits
    RelationshipEdge(from_id="benefit_ui", to_id="benefit_snap", edge_type=EdgeType.RELATED_TO,
        weight=0.70, properties={"relationship": "trigger_event",
        "description": "Job loss often triggers SNAP eligibility"}),
    RelationshipEdge(from_id="benefit_ui", to_id="benefit_medicaid", edge_type=EdgeType.RELATED_TO,
        weight=0.65, properties={"relationship": "trigger_event"}),

    # CCDF ↔ CHIP: families with children
    RelationshipEdge(from_id="benefit_ccdf", to_id="benefit_chip", edge_type=EdgeType.RELATED_TO,
        weight=0.55, properties={"relationship": "complementary"}),
    RelationshipEdge(from_id="benefit_chip", to_id="benefit_ccdf", edge_type=EdgeType.RELATED_TO,
        weight=0.55, properties={"relationship": "complementary"}),

    # CCDF ↔ Pell: working parents who are students
    RelationshipEdge(from_id="benefit_ccdf", to_id="benefit_pell", edge_type=EdgeType.RELATED_TO,
        weight=0.45, properties={"relationship": "complementary",
        "description": "Pell-eligible students with children often qualify for CCDF"}),

    # VA Health → SSI (veterans with disabilities)
    RelationshipEdge(from_id="benefit_va_health", to_id="benefit_ssi", edge_type=EdgeType.RELATED_TO,
        weight=0.50, properties={"relationship": "potential_disability"}),
]


# ─────────────────────────────────────────────────────────────────────────────
# Loader
# ─────────────────────────────────────────────────────────────────────────────

def load_seed_programs() -> SeedBundle:
    """Load all 9 seed programs as a SeedBundle."""
    benefits = [SNAP, SSI, MEDICAID, CHIP, SECTION8, VA_HEALTH, UI, CCDF, PELL]
    rules = (SNAP_RULES + SSI_RULES + MEDICAID_RULES + CHIP_RULES + SECTION8_RULES
             + VA_HEALTH_RULES + UI_RULES + CCDF_RULES + PELL_RULES)
    documents = (SNAP_DOCS + SSI_DOCS + MEDICAID_DOCS + CHIP_DOCS + SECTION8_DOCS
                 + VA_HEALTH_DOCS + UI_DOCS + CCDF_DOCS + PELL_DOCS)
    applications = [SNAP_APP, SSI_APP, MEDICAID_APP, CHIP_APP, SECTION8_APP,
                    VA_HEALTH_APP, UI_APP, CCDF_APP, PELL_APP]
    return SeedBundle(
        benefits=benefits, rules=rules, documents=documents,
        applications=applications, related_edges=RELATED_EDGES,
    )
