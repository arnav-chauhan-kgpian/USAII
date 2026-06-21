# Contributing to Sentinel

Thank you for your interest in contributing. This project exists to help low-income Americans access the benefits they qualify for — every contribution moves that mission forward.

## Ground rules

1. **Responsible AI is non-negotiable.** No PR may weaken any guarantee in [`docs/responsible-ai.md`](docs/responsible-ai.md). Specifically: the LLM may never decide eligibility, sensitive fields may never be autofilled, and audit records may never be mutable.

2. **Citations are required.** Any new eligibility rule must include a `regulatory_citation` (federal CFR, state code, or program memo). PRs that add rules without citations will be rejected.

3. **Confidence honesty.** New scoring factors must be calibrated against the test suite. Don't fudge defaults to make scores look higher.

4. **Tests are part of the PR.** New rule operators, agents, or services ship with unit tests in `packages/ai/tests/`.

## Workflow

```bash
# 1. Fork and clone
git clone https://github.com/<you>/sentinel && cd sentinel

# 2. Install
pnpm install
cd packages/ai && uv sync --all-extras && cd ../..

# 3. Run infra
pnpm infra:up

# 4. Create a branch
git checkout -b feat/your-change

# 5. Make your changes
# 6. Run checks
pnpm lint           # TypeScript
pnpm type-check
cd packages/ai && pytest && ruff check .

# 7. Commit and push
git commit -m "feat: short description"
git push origin feat/your-change

# 8. Open a PR
```

## Commit message format

We use Conventional Commits:

```
<type>(<scope>): <short summary>

<optional body>

<optional footer>
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`.

Examples:
- `feat(eligibility): add REGEX operator to rule engine`
- `fix(review): prevent double-claim race in InMemoryQueueBackend`
- `docs(api): add Section 8 voucher endpoint examples`

## What to contribute

### High-value contributions

- **New programs**: state-specific Medicaid, TANF, LIHEAP rules. Follow the pattern in [`packages/ai/src/knowledge/data/seed/seed_programs.py`](packages/ai/src/knowledge/data/seed/seed_programs.py).
- **New document types**: extend `DocumentType` enum + add to `FieldExtractor` prompt + verifier rules.
- **Localization**: the architecture supports i18n; English is the only language shipped.
- **Accessibility**: WCAG AA improvements to the frontend always welcome.
- **Test coverage**: integration and e2e tests are the biggest gap.

### Out of scope (please don't PR)

- Replacing the rule engine with an LLM (no — that's the central architectural decision)
- Removing the audit trail's checksum / append-only enforcement
- Adding any field to `AUTOFILL_BLACKLIST` exceptions
- Removing regulatory citations

## Code style

### Python

- `ruff` for linting + formatting (config in each `pyproject.toml`)
- `mypy --strict` aspirational; minimum `mypy` with default settings
- Type-hint everything. We use Python 3.12+ syntax (`list[X]`, `X | None`).
- Pydantic v2 for all schemas.

### TypeScript

- Strict mode on. No `any` without an explanatory comment.
- Tailwind class ordering: layout → spacing → typography → color → state.
- Prefer `function Component()` over `const Component = ()`.
- Server components by default; `"use client"` only when needed.

### Comments

We prefer to write self-documenting code over commented code. Only add comments when:
- The *why* is non-obvious
- There's a subtle invariant a future reader would miss
- Documenting a workaround for a specific bug

## Reporting issues

Please include:
- What you were trying to do
- What you expected
- What actually happened
- Environment (Node version, Python version, OS)
- Minimal reproduction if possible

## Security issues

Do **not** open public issues for security vulnerabilities. Email security@sentinel.ai (or whatever the project's designated contact is) instead.

## Code of conduct

Be kind. Assume good intent. Disagreement is fine; rudeness is not. The audience of this project is people in difficult circumstances — that informs how we should treat each other too.

## License

By contributing, you agree your contributions are licensed under the [MIT License](LICENSE).
