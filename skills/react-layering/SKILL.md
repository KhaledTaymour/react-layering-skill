---
name: react-layering
description: Split React code into view / hook / domain-model / gateway layers (the "Modularizing React Applications with Established UI Patterns" approach by Juntao Qiu on martinfowler.com). Use this whenever the user wants to refactor a busy or bloated React component, pull logic out of JSX, untangle fetching + mapping + state + rendering living in one file, replace scattered `if (type === "x")` / per-country / per-tenant / per-plan branches with a strategy, plan the files/structure of a new React screen or feature that reads an API (before any code exists), keep backend field names out of components so an API rename touches one file instead of many, or review a React diff/PR for separation-of-concerns problems. Also trigger on phrases like "this component does too much", "clean architecture for React", "where should this logic live", "presentation-domain-data", "anti-corruption layer for the API", "shotgun surgery", or "make this testable without rendering", even when the article is not named.
---

# React layering

React is the **view** of a frontend application, not the whole application. Most of the code in a growing component is not view code at all: it fetches, converts API shapes, decides defaults, calculates, and branches per variant. Mixed together, every change forces the reader to hold all of it in their head, and views change far more often than the rules behind them. Pulling the non-view code out makes each piece small, testable without rendering, and safe to change alone.

## The 4 layers

| Layer | Holds | Must not hold | Test with |
|---|---|---|---|
| **View** (components) | JSX, event forwarding, props in → markup out | fetching, API-shape knowledge, business conditions, math, formatting rules | render tests, few |
| **Hook** (view state) | `useState`/`useReducer`, derived view values, handlers; a small state machine: event in, new state out | pure calculations (delegate them), raw fetch code, API shapes | `renderHook`, or not at all if trivially thin |
| **Domain model** (plain TS) | entities with behaviour (`order.isOverdue`, `method.isDefault`, `label`), variant strategies, pure functions | React imports, `fetch` | plain unit tests, fast |
| **Gateway** (plain TS) | `fetch` call, error mapping, converting remote JSON → domain objects (anti-corruption layer) | React state/hooks, UI text | unit tests with a stubbed `fetch`/MSW |

Dependencies point one way: view → hook → model ← gateway. The model never imports from the others. The gateway is the only place that knows the server's field names, so a backend rename touches 1 file.

**Server state:** where the project uses TanStack Query / SWR / RTK Query, the gateway function *is* the `queryFn`, and the "hook" for server data is just `useQuery({ queryKey, queryFn: fetchThings })`. Do not hand-write `useEffect` + `useState` fetching to imitate the original article; it predates that convention.

## Decide first: is layering worth it here?

Layering has a cost: more files, more jumping around. Don't split for its own sake.

- **Leave it together** when the component is small, cohesive, has no API conversion and no business branching (a form field, a card, a one-screen todo).
- **Extract** when you see one of the smells below, or the user is about to add a requirement that would make one appear.
- Extract a hook even for a single use when it holds non-trivial state: it keeps state out of the rendering function. A one-line `useState` stays inline.
- Stop when each file reads in one sitting. If understanding a feature now means opening 8 files of 5 lines each, you split too far; merge back.

## Smells → moves

| Smell (what you see) | Move | Lands in |
|---|---|---|
| `useEffect` fetch + `.map` reshaping inside the component | Extract the fetch + conversion into a gateway function; consume via query hook | gateway + hook |
| Anonymous inline conversion (`.map(m => ({ id: m.uuid, label: ... }))`) | Name it: `toThing(remote)` / a model class wrapping the remote shape | gateway / model |
| Business condition in JSX (`item.status === "cash"`, `user.plan !== "free" && ...`) | Give the model a named property (`isDefault`, `canExport`) | model |
| Math / formatting inside a hook or JSX (tips, totals, rounding, date windows) | Pure function or model method; hook just calls it | model |
| `Date.now()` / `new Date()` / `Math.random()` inside a rule or a render | Pass `now` in as a parameter; read the clock once at the edge (hook or caller) | model takes it, hook supplies it |
| Large `.map` rendering block | Extract a presentational sub-component taking plain props | view |
| Same variant check (`country === "JP"`, `tenant === "acme"`) in several files: **shotgun surgery** | Strategy: one object per variant holding the varying data + functions, chosen once at the edge and passed down | model |
| Network code inside a hook (retries, error mapping growing there) | Move to gateway; hook stays a thin wrapper | gateway |
| Server field names (`remote.provider_name`) visible in components | Convert at the gateway boundary; components only see domain types | gateway |

### Strategies, the light way

Prefer a **plain object or one parametrised class** over a subclass per variant. Functions are values in JS, so the varying behaviour can be passed in:

```ts
// model/pricing.ts
export type Region = {
  currency: string;
  roundUp: (amount: number) => number;
};

export const regions = {
  AU: { currency: "$", roundUp: (a) => Math.floor(a + 1) },
  JP: { currency: "¥", roundUp: (a) => Math.floor(a / 100 + 1) * 100 },
} satisfies Record<string, Region>;

export const tipFor = (region: Region, amount: number) => region.roundUp(amount) - amount;
```

Pick the strategy once (route param, user context, a prop with a sensible default), then every consumer calls `region.roundUp(x)`; no consumer checks the region code again. Adding a region = 1 new entry. If an interface ends up with a single implementation, inline it; don't keep speculative abstractions.

## How to work, by mode

### Refactor existing code

1. Read the component and the code around it (callers, existing hooks/models/API clients, tests). Reuse the project's existing gateway/client and query conventions rather than inventing new ones.
2. List the smells you see with line references, and say which you'll fix and which you'll leave (with the reason). Skip moves that don't pay off.
3. If tests exist, run them before and after. If none exist and the logic is non-trivial, add unit tests for the extracted pure model/gateway code; that is the payoff of the split.
4. Refactor in small behaviour-preserving steps, roughly: extract hook → extract presentational sub-component → model the data (name conversions, move conditions onto the model) → pull pure math out of the hook → strategy for scattered variant checks → move network code to the gateway. Not every step applies.
5. Keep rendered output and user-visible behaviour identical. Note anything you could not keep identical.
6. Report: the layer map (which file holds what), the smells fixed, what you deliberately left alone, and any behaviour that changed (even small timing changes like query retries).

If the honest answer at step 2 is "this is fine as one piece", say so and make at most the small fix that pays (e.g. type the `any`, name one condition). Leaving good code alone is a valid result of this skill.

### Design new code

Before writing code, sketch the feature's layers: domain types and their behaviour, the gateway function(s) and remote → domain conversion, the hook(s) and the state they own, and the components. Then build bottom-up (model + gateway with tests first, view last) so the view stays thin by construction.

### Review a diff

Don't edit. Read the diff twice:

1. **Behaviour pass first.** Mixed-up code hides bugs, and a reviewer who only looks at structure will propose a tidy refactor that faithfully preserves them. Look for: two places computing the "same" number differently (a summary and a list that disagree), stale responses when a prop changes mid-fetch, missing error/loading states, unhandled variants that silently fall through to a default, timezone/unit mistakes. Each one is a finding on its own, and the layering fix should be designed so the bug can't come back (one shared rule instead of two copies).
2. **Structure pass.** For each finding give: `file:line`, the smell, why it hurts here (concretely: what change becomes harder), and the suggested move + target layer.

Rank all findings by impact; correctness bugs usually outrank structure. Say explicitly when a component is fine as one piece, because over-splitting is also a finding. Don't flag a tiny cohesive component just because it has a `useState`.

## Fit the project, not the article

Folder names in the article (`components/`, `hooks/`, `models/`) are an example. Follow the repo's existing structure and rules (CLAUDE.md, lint): feature folders, import style, no-barrel rules, query library, naming. The layering is about **dependency direction and where knowledge lives**, not about directory names.

For a full before/after walk-through, read `references/worked-example.md`.
