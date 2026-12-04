# Moving forward plan (no payments yet)

Use this **after** core features work locally. Billing (Stripe, etc.) stays **off** until the exit criteria at the bottom are met. See also [release-plan.md](release-plan.md), [local-dev.md](local-dev.md), [release-steps.md](release-steps.md).

---

## Where you are now

| Area | Status |
|------|--------|
| Plan, Progress, Budget, Ideas, Suggestions, Track | Built |
| Guest nav + trust pages (Pricing, Help) | In progress / recently fixed |
| Pro billing in code | ~85%; **not required to use the app** |
| Stripe / payments | **Not configured** — intentional for now |
| Local config | `properties.yml` → `values.yml`, paywall optional via `billing.enforce_paywall` |

**Goal for the next 4–8 weeks:** prove the **monthly loop** is useful without you (or 3–5 others) needing help — not optimize revenue.

---

## North-star user loop

One sentence: **set a monthly budget → log buys on Progress → open Budget and see if the month is on track.**

Success = you (then others) repeat that for **four consecutive months** with no “how does this number work?” confusion.

---

## Phase A — Solo dogfood (weeks 1–2)

**Owner:** you only.

| # | Task | Done when |
|---|------|-----------|
| A1 | Run the API locally ([local-dev.md](local-dev.md)); `billing.enforce_paywall: false` in `values.yml` | App starts, no checkout needed |
| A2 | One real **Budget plan** (symbols, monthly amount, start/end months) | Plan saves and reloads |
| A3 | Log **every buy** in Progress for those symbols in-window | Budget shows non-zero spent / on-track rows |
| A4 | Hit **Refresh** on Budget after each Progress change | Numbers update without errors |
| A5 | Read [help/calculations](/help/calculations) once; note anything wrong vs what you see | List of doc fixes (if any) |
| A6 | Export account data (`/account` if export enabled) | You have a backup file |

**Do not:** Stripe keys, config server billing keys, Pro paywall testing, Postgres migration.

**If Budget/Progress bugs appear:** fix those before inviting anyone else.

---

## Phase B — Polish for a friend (weeks 2–3)

Minimum bar so a non-developer can try it.

| # | Task | Done when |
|---|------|-----------|
| B1 | Guest can browse **Plan, Pricing, Ideas, Suggestions** with stable nav (Sign in + same links on every page) | Manual check logged out |
| B2 | **Welcome** or Home points to Budget / Progress in plain steps | New account lands somewhere sensible |
| B3 | Mobile spot-check: Plan, Progress, Budget on phone width | Usable without horizontal panic |
| B4 | Greek (EL) spot-check on pages you care about | No blank or broken labels on Budget/Progress |
| B5 | Note pain in a single list (max 10 bullets) | `docs/beta-feedback.md` or your own doc |

**Optional:** enable SMTP on a test config and try monthly email once (not required for beta).

---

## Phase C — Small beta (weeks 3–6)

**3–5 people**, known to you, EU/timezone-friendly.

| # | Task | Done when |
|---|------|-----------|
| C1 | Shared **one-pager**: what the app is / is not (not advice, quotes delayed) | Link to Pricing + Help |
| C2 | Each user: register → Budget → 2+ Progress buys in first week | You confirm in DB or they screenshot |
| C3 | 15-minute call or async form after week 2 | Top 3 confusions collected |
| C4 | Fix **only** blockers (crashes, wrong totals, can’t complete loop) | Retest with one user |
| C5 | **Phase 1 exit** from [release-plan.md](release-plan.md) | 3–5 users completed month status **unaided** |

**Do not:** charge money; do not promise Pro features unless you grant Pro manually (`scripts/grant_pro_local.py`) for testing limits.

---

## Phase D — Decide on payments (week 6+, only if beta succeeded)

Start **only if** Phase C exit is met and you still want €1.99/mo.

| # | Task | Reference |
|---|------|-----------|
| D1 | Stripe **test** account + staging host | [staging-walkthrough.md](staging-walkthrough.md) |
| D2 | Config: `billing.enabled`, keys on server or `values.yml` | [billing-config.md](billing-config.md) |
| D3 | Phase 2 exit: card → Pro → 2 plans → portal cancel | [release-steps.md](release-steps.md) §2.7 |
| D4 | Phase 3: Postgres, backups, monitoring | [hosting.md](hosting.md), [release-plan.md](release-plan.md) |

If beta fails: improve the loop (Budget matching, UX, help text) — **not** payment integration.

---

## Weekly rhythm (lightweight)

| Day | 15 minutes |
|-----|------------|
| Mon | Log any Progress buys for the month |
| Wed | Open Budget; note on-track / off-track |
| Fri | Export or backup if you changed a lot of data |
| End of month | One line: “Would I pay for this?” (honest note; payment still optional) |

---

## Do / don’t summary

| Do now | Defer |
|--------|--------|
| Dogfood Budget ↔ Progress | Stripe, Mollie, PayPal live |
| Fix trust-breaking bugs | Pro paywall as business focus |
| Guest nav + help clarity | Multi-provider checkout UI |
| 3–5 beta users | Production Postgres unless you host multi-user SaaS |
| `docs/beta-feedback` style notes | Sentry, rate limits at scale |
| [monitoring-current-phase.md](monitoring-current-phase.md) (daily/weekly checks) | Full Phase 3 observability |
| Local file config (`values.yml`) | HTTP config server secrets until deploy |

---

## Exit criteria: “ready to turn on billing”

All must be true:

1. **Phase C complete** — beta users finished the monthly loop unaided.  
2. **You** would use Budget monthly for at least 3 months without abandoning.  
3. A **staging URL** exists (not only `127.0.0.1`) for webhooks and `billing.public_url`.  
4. Willing to handle **support** (password reset, “why is my plan wrong?”).

Until then, the app is **worth it** as a planner — billing is optional infrastructure.

---

## Quick commands (local)

```bash
# Config check
PYTHONPATH=backend .venv/bin/python scripts/check_billing_config.py   # NOT READY is OK

# Run API
PYTHONPATH=backend .venv/bin/uvicorn main:app --reload --app-dir backend

# Tests before sharing a build
PYTHONPATH=backend .venv/bin/pytest -q

# Grant Pro locally (optional paywall test)
PYTHONPATH=backend .venv/bin/python scripts/grant_pro_local.py --email you@example.com
```

---

## Optional: `docs/beta-feedback.md` template

Create when you start Phase C:

```markdown
# Beta feedback

## Participant (initials only)
## Week
- What they tried:
- What confused them:
- Blockers (P0/P1):
- Quotes/data issues:
```

Add this file when the first beta user starts; not required for Phase A.