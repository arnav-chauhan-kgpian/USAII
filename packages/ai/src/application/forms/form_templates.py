"""
Form templates for major benefit programs.

Each template lists the sections + fields + their data sources (citizen profile
or extracted document fields). The FormFiller uses these to do safe autofill.
"""
from __future__ import annotations

from ..schemas.form import FormField, FormSection


def _f(field_id: str, label: str, field_type: str = "text",
       source_field: str | None = None, source_document_field: str | None = None,
       required: bool = True, sensitive: bool = False,
       options: list[str] | None = None) -> FormField:
    return FormField(
        field_id=field_id, label=label, field_type=field_type,
        source_field=source_field, source_document_field=source_document_field,
        required=required, sensitive=sensitive, options=options,
    )


# ─── SNAP ────────────────────────────────────────────────────────────────────

SNAP_TEMPLATE: list[FormSection] = [
    FormSection(
        section_id="applicant_info", section_title="Applicant Information",
        description="Personal details for the primary applicant.",
        fields=[
            _f("first_name", "First Name", source_field="first_name"),
            _f("last_name",  "Last Name",  source_field="last_name"),
            _f("date_of_birth", "Date of Birth", "date", source_field="date_of_birth"),
            _f("ssn", "Social Security Number", "ssn", sensitive=True, required=True),
            _f("phone", "Phone Number", "phone", source_field="phone_number"),
            _f("email", "Email", "email", source_field="user.email"),
        ],
    ),
    FormSection(
        section_id="address", section_title="Address & Residency",
        fields=[
            _f("address_line_1", "Street Address", source_field="address_line_1"),
            _f("city", "City", source_field="city"),
            _f("state", "State", "select", source_field="state_of_residence"),
            _f("zip_code", "ZIP Code", source_field="zip_code"),
            _f("housing_status", "Housing Status", "select", source_field="housing_status",
               options=["owned", "rented", "homeless", "shelter", "temporary", "other"]),
        ],
    ),
    FormSection(
        section_id="household", section_title="Household Composition",
        fields=[
            _f("household_size", "Number of People in Household", "number",
               source_field="household_size"),
            _f("number_of_children", "Number of Children Under 18", "number",
               source_field="number_of_children", required=False),
            _f("marital_status", "Marital Status", "select", source_field="marital_status",
               options=["single", "married", "divorced", "widowed", "separated", "domestic_partnership"]),
        ],
    ),
    FormSection(
        section_id="income", section_title="Income",
        fields=[
            _f("monthly_gross_income", "Gross Monthly Income (Household)", "currency",
               source_field="monthly_income"),
            _f("annual_gross_income", "Annual Gross Income", "currency",
               source_field="annual_income"),
            _f("income_type", "Income Type", "select", source_field="income_type",
               options=["employed", "self_employed", "unemployed", "disability", "retired", "student", "none"]),
            _f("employer_name", "Current Employer (if any)", required=False,
               source_document_field="pay_stub.employer_name"),
        ],
    ),
    FormSection(
        section_id="assets", section_title="Resources & Assets",
        fields=[
            _f("liquid_resources", "Total Liquid Resources ($)", "currency",
               source_field="asset_value", required=False),
            _f("vehicle_count", "Number of Vehicles", "number", required=False),
        ],
    ),
    FormSection(
        section_id="signature", section_title="Signature & Certification",
        fields=[
            _f("certification_check", "I certify the above is true", "checkbox", required=True),
            _f("signature", "Signature", "signature", sensitive=True, required=True),
            _f("signature_date", "Date", "date", required=True),
        ],
    ),
]


# ─── Medicaid ────────────────────────────────────────────────────────────────

MEDICAID_TEMPLATE: list[FormSection] = [
    FormSection(
        section_id="applicant_info", section_title="Applicant Information",
        fields=[
            _f("first_name", "First Name", source_field="first_name"),
            _f("last_name", "Last Name", source_field="last_name"),
            _f("date_of_birth", "Date of Birth", "date", source_field="date_of_birth"),
            _f("ssn", "SSN", "ssn", sensitive=True),
            _f("gender", "Gender", "select", source_field="gender",
               options=["male", "female", "non_binary", "prefer_not_to_say"]),
        ],
    ),
    FormSection(
        section_id="address", section_title="Address & Residency",
        fields=[
            _f("address_line_1", "Street Address", source_field="address_line_1"),
            _f("city", "City", source_field="city"),
            _f("state", "State", "select", source_field="state_of_residence"),
            _f("zip_code", "ZIP Code", source_field="zip_code"),
        ],
    ),
    FormSection(
        section_id="household_income", section_title="Household & Income",
        fields=[
            _f("household_size", "Household Size", "number", source_field="household_size"),
            _f("annual_income", "Annual Income", "currency", source_field="annual_income"),
            _f("citizenship_status", "Citizenship Status", "select",
               source_field="citizenship_status",
               options=["us_citizen", "permanent_resident", "refugee", "asylee", "other"]),
        ],
    ),
    FormSection(
        section_id="health_status", section_title="Health Status",
        fields=[
            _f("is_pregnant", "Currently Pregnant?", "checkbox", source_field="is_pregnant", required=False),
            _f("is_disabled", "Have a Disability?", "checkbox", source_field="is_disabled", required=False),
        ],
    ),
    FormSection(
        section_id="signature", section_title="Signature",
        fields=[
            _f("certification_check", "I certify the above is true", "checkbox", required=True),
            _f("signature", "Signature", "signature", sensitive=True, required=True),
        ],
    ),
]


# ─── SSI ─────────────────────────────────────────────────────────────────────

SSI_TEMPLATE: list[FormSection] = [
    FormSection(
        section_id="applicant_info", section_title="Applicant Information",
        fields=[
            _f("first_name", "First Name", source_field="first_name"),
            _f("last_name", "Last Name", source_field="last_name"),
            _f("date_of_birth", "Date of Birth", "date", source_field="date_of_birth"),
            _f("ssn", "Social Security Number", "ssn", sensitive=True),
            _f("phone", "Phone", "phone", source_field="phone_number"),
        ],
    ),
    FormSection(
        section_id="basis_of_claim", section_title="Basis of Claim",
        fields=[
            _f("claim_basis", "Claiming SSI Based On", "select", required=True,
               options=["age_65_plus", "blindness", "disability"]),
            _f("is_disabled", "Have a Qualifying Disability?", "checkbox",
               source_field="is_disabled"),
        ],
    ),
    FormSection(
        section_id="income_resources", section_title="Income & Resources",
        fields=[
            _f("monthly_income", "Monthly Countable Income ($)", "currency",
               source_field="monthly_income"),
            _f("liquid_resources", "Liquid Resources ($)", "currency",
               source_field="asset_value"),
            _f("living_arrangement", "Living Arrangement", "select",
               source_field="housing_status"),
        ],
    ),
    FormSection(
        section_id="signature", section_title="Signature",
        fields=[
            _f("signature", "Signature", "signature", sensitive=True),
            _f("signature_date", "Date", "date"),
        ],
    ),
]


# ─── Registry ────────────────────────────────────────────────────────────────

FORM_TEMPLATES: dict[str, list[FormSection]] = {
    "SNAP": SNAP_TEMPLATE,
    "MEDICAID": MEDICAID_TEMPLATE,
    "SSI": SSI_TEMPLATE,
}


def get_form_template(program_code: str) -> list[FormSection] | None:
    """Get a deep copy of the template for a program."""
    template = FORM_TEMPLATES.get(program_code.upper())
    if not template:
        return None
    return [section.model_copy(deep=True) for section in template]
