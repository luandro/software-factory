# Part specs

One tab per part of the factory, numbered as in the Overview's responsibility map. Every part spec uses the same sections so they can be compared and reviewed side by side:

1. **Responsibility**: what it owns and what it does not.
2. **Inputs**: what it reads.
3. **Decision rules**: its rule table, first matching row wins (routers only).
4. **Behaviour**: how it works, step by step.
5. **Outputs**: the ledger events it writes.
6. **Who does the work**: rules, scripts or model tiers.
7. **People**: when it calls a human.
8. **Never**: what it must not do, and how that is enforced.
9. **Failure and recovery**.
10. **Dials**: what the policy file controls.
11. **Acceptance fixtures**: tests that must pass before it ships.
12. **Decisions**.

Each spec ends with the decisions taken for it. Numbers not covered by a decision are defaults, set in the policy file.
