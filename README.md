# react-layering-skill

A Claude Code skill that keeps React components thin: it moves fetching, API mapping, business rules and math out of JSX into small layers you can test without rendering, and it knows when a component is fine as it is.

Based on the ideas in [Modularizing React Applications with Established UI Patterns](https://martinfowler.com/articles/modularizing-react-apps.html) by Juntao Qiu (martinfowler.com). The skill is written in its own words, with its own examples, and updated for TanStack Query.

---

## The problem, in one picture

```
 Before: 1 component does everything        After: each layer has 1 job

 ┌─────────────────────────────┐            ┌──────────┐  JSX only
 │ PlanPicker.tsx              │            │  View    │
 │  useEffect(fetch...)        │            └────┬─────┘
 │  .map(p => ({ code: p.plan_ │            ┌────▼─────┐  useState, useQuery
 │  tenant === "eu" ? "€" : …  │    ──▶     │  Hook    │
 │  price * seats * (1 + vat)  │            └────┬─────┘
 │  <li>…</li>                 │            ┌────▼─────┐  ┌──────────┐
 └─────────────────────────────┘            │  Model   │◀─│ Gateway  │
                                            └──────────┘  └──────────┘
                                         rules, math,     fetch + convert
                                         per-tenant table  the API shape
```

**One sentence:** *React is the view of your app, not the whole app.*

---

## The 4 layers

| Layer | Holds | Never holds |
|---|---|---|
| **View** | JSX, event forwarding | fetch, API field names, business `if`s, math |
| **Hook** | view state, `useQuery`, handlers | pure calculations, raw fetch code |
| **Model** (plain TS) | entities, rules, per-variant tables | React, `fetch` |
| **Gateway** (plain TS) | `fetch`, error mapping, API → model conversion | React, UI text |

Imports point one way: view → hook → model ← gateway. Only the gateway knows the server's field names, so a backend rename touches 1 file.

---

## What it does

| You say | It does |
|---|---|
| "this component does too much", "refactor X.tsx" | lists the problems with line numbers, splits step by step, keeps behaviour identical, adds tests for the extracted logic, reports what changed |
| "I'm starting a new screen that reads `/api/...`" | plans the layers first, builds model + gateway with tests, view last |
| "review this PR for separation of concerns" | bugs first (counts that disagree, stale responses), then structure, each with `file:line` and where the code should move |
| "apply clean architecture to this 20-line component" | says no, explains why, maybe fixes 1 small thing |

Scattered `if (country === "JP")` / `tenant === "acme"` checks become 1 typed table:

```ts
export const regions = {
  AU: { currency: "$", roundUp: (a) => Math.floor(a + 1) },
  JP: { currency: "¥", roundUp: (a) => Math.floor(a / 100 + 1) * 100 },
} satisfies Record<string, Region>;
```

Adding a region = 1 new line. No class per variant.

---

## Install

```
/plugin marketplace add KhaledTaymour/react-layering-skill
/plugin install react-layering@react-layering-skill
```

It loads by itself when your request matches, or call it with `/react-layering`.

Update later with `/plugin marketplace update react-layering-skill`.

---

## Tested

`evals/` holds the test prompts and sample inputs used to build the skill.

| Test | With skill | Without skill |
|---|---|---|
| Refactor a busy component + add a tenant | 10/10 | 9/10 |
| New feature from an API spec | 8/8 | 8/8 |
| Review a PR | 9/9 | 8/9 |
| Leave a small component alone | 3/3 | 3/3 |

Triggering: 20/20 on 10 should-load and 10 near-miss prompts (`evals/trigger-eval.json`, checked with `evals/trigger_check.py`).

---

## License

MIT
