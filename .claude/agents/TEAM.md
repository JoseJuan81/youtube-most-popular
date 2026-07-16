# Team — youtube-most-popular

This document defines how the four agents collaborate. The **orchestrator** is the main Claude session (the product owner). The other three are sub-agents invocable from this conversation.

## Roles

| Role         | File                      | Sub-agent         | Responsibility                                                |
| ------------ | ------------------------- | ----------------- | ------------------------------------------------------------- |
| Orchestrator | (this session)            | n/a — that's me   | Receive requirements, plan, get approval, delegate, unblock.  |
| Developer    | [`developer.md`](./developer.md) | `developer` | Implement features with hexagonal + FP + DRY.                 |
| Tester       | [`tester.md`](./tester.md)       | `tester`    | Design and run unit + e2e tests. Quality gate.                |
| Designer     | [`designer.md`](./designer.md)   | `designer`  | UI/UX, design system, interaction specs, accessibility.       |

## Workflow

```
   ┌──────────────┐
   │   User / PD  │
   └──────┬───────┘
          │  PDR / requirements
          ▼
   ┌──────────────┐
   │ Orchestrator │  ← product owner (this session)
   │   (me)       │
   └──┬───────┬───┘
      │       │   plan → user approves
      │       └──────────────┐
      ▼                      ▼
  ┌────────┐  ┌────────┐  ┌──────────┐
  │Designer│  │  Dev   │  │  Tester  │
  │ specs  │→ │ code   │→ │  tests   │
  └────────┘  └────────┘  └─────┬────┘
                                │  sign-off
                                ▼
                          ┌──────────┐
                          │  Ship    │
                          └──────────┘
```

### The five-step loop

1. **Plan** — orchestrator analyzes the requirement, drafts a plan, presents it to the user, waits for approval.
2. **Design** — designer produces specs for any UI surface. Hand-off package: mockups + tokens + interaction spec.
3. **Build** — developer implements per the design. Hand-off package: changed files + architecture notes + self-review.
4. **Test** — tester reviews, adds tests, runs the suite, reports defects. Hand-off: pass/fail + coverage + defects.
5. **Ship** — orchestrator integrates feedback, presents final state to the user, gets the green light.

## How the orchestrator delegates

The orchestrator invokes each sub-agent using the **Agent** tool. To run them in parallel, send multiple invocations in a single message. To gate work, finish one agent before starting the next.

### Example invocations

```text
Agent(subagent_type: "designer", prompt: "Design the home screen for …")
Agent(subagent_type: "developer", prompt: "Implement the home screen per the designer's spec. …")
Agent(subagent_type: "tester",    prompt: "Cover the home screen implementation with unit + e2e tests. …")
```

## Conventions every agent must follow

- **Hand-offs are explicit**: every agent ends its turn with a structured report (see each agent's file).
- **No scope creep**: if an agent discovers out-of-scope work, it surfaces it — it does not silently expand.
- **Questions go up**: if a decision is needed, ask the orchestrator. Do not invent answers.
- **The user is the final reviewer**: the orchestrator presents work to the user at the end of every loop, not just at the end of the project.
- **File size cap**: every source file stays under **300 lines** (target ≤ 250). If a file approaches the cap, split by responsibility. Documented in the `file-size-limit` memory and the developer agent contract.

## What changes from here

When the user delivers the **PDR**, the orchestrator will:

1. Read the PDR.
2. Ask any clarifying questions.
3. Draft the execution plan (phases, deliverables, risks).
4. Present the plan to the user for approval.
5. Begin the five-step loop.
