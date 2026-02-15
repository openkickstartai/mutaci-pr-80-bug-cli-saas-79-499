# 🧬 MutaCI — PR-Level Incremental Mutation Testing Engine

> Your 80% code coverage is lying. MutaCI proves it.

MutaCI applies small code mutations (e.g. `+` → `-`, `==` → `!=`) and re-runs your tests.
If tests still pass after a mutation → **your tests have a blind spot**.

## 🚀 Quick Start

```bash
pip install -r requirements.txt
# Full mutation scan
mutaci mymodule.py --test-cmd "pytest tests/ -x -q"
# PR-level incremental (only changed lines)
mutaci mymodule.py --incremental --json-output
# Quality gate in CI
mutaci mymodule.py --threshold 85
```

## 📊 Why Pay? The Coverage Lie

| Metric | Coverage | Mutation Score |
|--------|----------|----------------|
| Measures | Lines executed | Bugs actually caught |
| `if x > 0` tested with `x=1` | ✅ 100% covered | ❌ `>=` mutant survives |
| False confidence | HIGH | ZERO |

Teams with 90%+ coverage still ship bugs weekly. Mutation testing catches what coverage can't.
One production bug costs **$5,000–$50,000+**. MutaCI Pro costs **$79/month**.

## 💰 Pricing

| Feature | Free | Pro $79/mo | Enterprise $499/mo |
|---------|------|------------|--------------------|
| Mutants per run | 50 | Unlimited | Unlimited |
| Mutation operators | 8 | 20+ | 20+ + custom |
| Incremental (git diff) | ✅ | ✅ | ✅ |
| JSON output | ✅ | ✅ | ✅ |
| Quality gate threshold | ✅ | ✅ | ✅ |
| GitHub PR comments | ❌ | ✅ | ✅ |
| Parallel execution | ❌ | ✅ | ✅ |
| Trend dashboard | ❌ | ✅ | ✅ |
| Slack notifications | ❌ | ❌ | ✅ |
| SSO / SAML | ❌ | ❌ | ✅ |
| Audit logs (SOC2) | ❌ | ❌ | ✅ |
| Support | Community | Email | Dedicated |

## GitHub Action

```yaml
- name: MutaCI
  run: |
    pip install mutaci
    mutaci src/app.py --incremental --threshold 80 --json-output
```

## Supported Mutations

| Category | Original | Mutated |
|----------|----------|---------|
| Arithmetic | `+` `-` `*` | `−` `+` `/` |
| Comparison | `==` `!=` `<` `>` `<=` `>=` | flipped |

## License

MIT — Free core forever. Pro features via license key.

---

**Built for teams who ship to production and sleep well at night.**
https://mutaci.dev
