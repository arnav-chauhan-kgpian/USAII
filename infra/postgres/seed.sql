-- =============================================================================
-- Sentinel — Seed Data
-- Federal and major state benefit programs
-- =============================================================================

-- Supplemental Nutrition Assistance Program (SNAP)
INSERT INTO benefits (id, program_code, program_name, agency, level, description, eligibility_summary, required_documents, max_income_pct_fpl, application_url, is_active)
VALUES
(
    uuid_generate_v4(),
    'SNAP',
    'Supplemental Nutrition Assistance Program',
    'USDA Food and Nutrition Service',
    'federal',
    'SNAP provides monthly food benefits to help low-income individuals and families buy groceries.',
    'Most households must have gross income at or below 130% of the federal poverty level (FPL) and net income at or below 100% FPL.',
    '["proof_of_income", "government_id", "utility_bill", "bank_statement"]',
    130.00,
    'https://www.fns.usda.gov/snap/recipient/how-apply',
    true
),

-- Medicaid
(
    uuid_generate_v4(),
    'MEDICAID',
    'Medicaid',
    'Centers for Medicare & Medicaid Services',
    'federal',
    'Medicaid provides free or low-cost health coverage to millions of Americans, including low-income adults, children, pregnant women, elderly adults and people with disabilities.',
    'Eligibility varies by state. Generally covers adults with income up to 138% FPL in expansion states.',
    '["government_id", "proof_of_income", "birth_certificate", "immigration_documents"]',
    138.00,
    'https://www.healthcare.gov/medicaid-chip/',
    true
),

-- Supplemental Security Income (SSI)
(
    uuid_generate_v4(),
    'SSI',
    'Supplemental Security Income',
    'Social Security Administration',
    'federal',
    'SSI provides monthly payments to adults and children with a disability or blindness who have income and resources below specific financial limits.',
    'Must be aged 65+, blind, or disabled. Income and resource limits apply.',
    '["government_id", "social_security_card", "medical_records", "bank_statement", "proof_of_disability"]',
    NULL,
    'https://www.ssa.gov/ssi/',
    true
),

-- Temporary Assistance for Needy Families (TANF)
(
    uuid_generate_v4(),
    'TANF',
    'Temporary Assistance for Needy Families',
    'Department of Health and Human Services',
    'federal',
    'TANF provides cash assistance and support services to low-income families with children.',
    'Must have children under 18, meet income and asset limits. Work requirements apply for adults.',
    '["government_id", "birth_certificate", "proof_of_income", "utility_bill"]',
    NULL,
    'https://www.benefits.gov/benefit/613',
    true
),

-- WIC
(
    uuid_generate_v4(),
    'WIC',
    'Special Supplemental Nutrition Program for Women, Infants, and Children',
    'USDA Food and Nutrition Service',
    'federal',
    'WIC provides nutritious foods, nutrition education, and healthcare referrals to low-income pregnant, postpartum, and breastfeeding women, and to infants and children up to age 5.',
    'Must be pregnant, postpartum, or breastfeeding woman, or infant/child up to age 5. Income at or below 185% FPL.',
    '["government_id", "proof_of_income", "medical_records"]',
    185.00,
    'https://www.fns.usda.gov/wic',
    true
),

-- CHIP
(
    uuid_generate_v4(),
    'CHIP',
    "Children's Health Insurance Program",
    'Centers for Medicare & Medicaid Services',
    'federal',
    'CHIP provides low-cost health coverage to children in families that earn too much money to qualify for Medicaid.',
    'Children up to age 19 whose families earn too much to qualify for Medicaid but cannot afford private insurance.',
    '["government_id", "birth_certificate", "proof_of_income"]',
    200.00,
    'https://www.healthcare.gov/medicaid-chip/childrens-health-insurance-program/',
    true
),

-- Housing Choice Voucher (Section 8)
(
    uuid_generate_v4(),
    'SECTION8',
    'Housing Choice Voucher Program (Section 8)',
    'Department of Housing and Urban Development',
    'federal',
    'Helps low-income families, elderly, and disabled people afford safe, decent housing in the private market.',
    'Income must be below 50% of area median income (AMI). Priority for those at 30% AMI or below.',
    '["government_id", "proof_of_income", "bank_statement", "lease_agreement"]',
    NULL,
    'https://www.hud.gov/topics/housing_choice_voucher_program_section_8',
    true
),

-- Low Income Home Energy Assistance Program (LIHEAP)
(
    uuid_generate_v4(),
    'LIHEAP',
    'Low Income Home Energy Assistance Program',
    'Department of Health and Human Services',
    'federal',
    'Helps low-income households with their heating and cooling energy costs, home energy crises, and weatherization.',
    'Income at or below 150% FPL or 60% of state median income, whichever is higher.',
    '["government_id", "proof_of_income", "utility_bill"]',
    150.00,
    'https://www.acf.hhs.gov/ocs/programs/liheap',
    true
);

-- =============================================================================
-- Eligibility Rules for SNAP
-- =============================================================================

INSERT INTO eligibility_rules (benefit_id, rule_code, rule_type, rule_description, rule_logic, operator, threshold_value, threshold_unit, weight, is_hard_requirement, regulatory_citation, is_active)
SELECT
    b.id,
    'SNAP_GROSS_INCOME',
    'income',
    'Gross monthly income must be at or below 130% of the Federal Poverty Level',
    '{"conditions": [{"field": "annual_income", "operator": "lte", "value": 1.30, "unit": "pct_fpl", "household_size_adjusted": true}], "logic": "AND"}',
    'lte',
    130.00,
    'pct_fpl',
    1.0,
    true,
    '7 CFR 273.9(a)',
    true
FROM benefits b WHERE b.program_code = 'SNAP';

INSERT INTO eligibility_rules (benefit_id, rule_code, rule_type, rule_description, rule_logic, operator, threshold_value, threshold_unit, weight, is_hard_requirement, regulatory_citation, is_active)
SELECT
    b.id,
    'SNAP_NET_INCOME',
    'income',
    'Net monthly income (after deductions) must be at or below 100% of the Federal Poverty Level',
    '{"conditions": [{"field": "net_income", "operator": "lte", "value": 1.00, "unit": "pct_fpl", "household_size_adjusted": true}], "logic": "AND"}',
    'lte',
    100.00,
    'pct_fpl',
    1.0,
    true,
    '7 CFR 273.9(b)',
    true
FROM benefits b WHERE b.program_code = 'SNAP';

INSERT INTO eligibility_rules (benefit_id, rule_code, rule_type, rule_description, rule_logic, operator, threshold_value, threshold_unit, weight, is_hard_requirement, regulatory_citation, is_active)
SELECT
    b.id,
    'SNAP_CITIZENSHIP',
    'citizenship',
    'Must be a US citizen or qualified non-citizen',
    '{"conditions": [{"field": "citizenship_status", "operator": "in", "value": ["us_citizen", "permanent_resident", "refugee", "asylee"]}], "logic": "OR"}',
    'in',
    NULL,
    NULL,
    1.0,
    true,
    '7 CFR 273.4',
    true
FROM benefits b WHERE b.program_code = 'SNAP';

INSERT INTO eligibility_rules (benefit_id, rule_code, rule_type, rule_description, rule_logic, operator, threshold_value, threshold_unit, weight, is_hard_requirement, regulatory_citation, is_active)
SELECT
    b.id,
    'SNAP_ASSETS',
    'assets',
    'Countable resources must not exceed $2,750 (or $4,250 if household has elderly/disabled member)',
    '{"conditions": [{"field": "asset_value", "operator": "lte", "value": 2750, "unit": "usd"}, {"exception": "elderly_or_disabled", "threshold": 4250}], "logic": "AND"}',
    'lte',
    2750.00,
    'usd',
    1.0,
    true,
    '7 CFR 273.8',
    true
FROM benefits b WHERE b.program_code = 'SNAP';

-- =============================================================================
-- Eligibility Rules for SSI
-- =============================================================================

INSERT INTO eligibility_rules (benefit_id, rule_code, rule_type, rule_description, rule_logic, operator, threshold_value, threshold_unit, weight, is_hard_requirement, regulatory_citation, is_active)
SELECT
    b.id,
    'SSI_AGE_OR_DISABILITY',
    'categorical',
    'Must be age 65 or older, OR blind, OR have a qualifying disability',
    '{"conditions": [{"field": "age", "operator": "gte", "value": 65, "unit": "years"}, {"field": "is_blind", "operator": "eq", "value": true}, {"field": "is_disabled", "operator": "eq", "value": true}], "logic": "OR"}',
    'gte',
    65,
    'years',
    1.0,
    true,
    '42 U.S.C. § 1382',
    true
FROM benefits b WHERE b.program_code = 'SSI';

INSERT INTO eligibility_rules (benefit_id, rule_code, rule_type, rule_description, rule_logic, operator, threshold_value, threshold_unit, weight, is_hard_requirement, regulatory_citation, is_active)
SELECT
    b.id,
    'SSI_CITIZENSHIP',
    'citizenship',
    'Must be a US citizen or qualified alien',
    '{"conditions": [{"field": "citizenship_status", "operator": "in", "value": ["us_citizen", "permanent_resident", "refugee", "asylee"]}], "logic": "OR"}',
    'in',
    NULL,
    NULL,
    1.0,
    true,
    '42 U.S.C. § 1382c(a)(1)(B)',
    true
FROM benefits b WHERE b.program_code = 'SSI';
