# Real-Surface Verification (On-Demand)

- **Load when:** Verifying any code change or validating against `product-design.md`.
- **Skip when:** Running a pure read-only investigation or throwaway prototype.

`"It compiles"`, lint passes, and self-reports are proxies, not proof. `"Inconclusive"` or wrong-surface checks never pass; flag them explicitly.

## 1. Match Verification to the User Surface

| Change surface | Required verification |
| --- | --- |
| **CLI or script** | Run the real command with representative inputs; inspect exit code and stdout/stderr |
| **Web, desktop, or mobile UI** | Drive the changed flow in the running app; inspect DOM state, behavior, or screenshots |
| **Pixel-exact UI (`visual-parity`)** | Run automated pixel diff against a frozen baseline until delta is `0`; never eyeball |
| **API or backend service** | Send real requests to the running handler; verify response and persisted side effects |
| **Storage, migration, or parser** | Replay real fixtures or migrations; read back stored or parsed output directly |
| **Performance or resource usage** | Run [Benchmark](benchmark.md) against matched traces or a frozen harness |

If the matching surface is unreachable locally, state the exact blocker, run the closest executable check, and label the verdict `Not verified:` or `Inconclusive:`.

If the repo ships a project-local `verify-*` or `formal-verify-*` skill for the touched area, read and run it. If none exists on a recurring app or high-stakes state machine, suggest [Verify Infra Create](../playbooks/verify-infra-create.md) or [Formal Verify Create](../playbooks/formal-verify-create.md).

## 2. Test Quality Gate (Two-Mutation Filter)

Prefer zero unit tests over brittle mock-heavy tests coupled to private internals. Keep each new or edited test only if it passes both counterfactuals:

| Hypothetical change | Required outcome | Failure cause if violated |
| --- | --- | --- |
| **Break user-visible behavior** | Must fail | Assertions are too loose or reuse production code |
| **Refactor internal implementation** | Must pass | Test asserts private helpers, call order, or internal state |

## 3. Mapping `product-design.md` and Unified Non-Author Sign-Off

When `doc/<slug>/product-design.md` or an inline brief exists:

1. Map every `SC<n>` row to an observable end-to-end check or demo.
2. Map every `F<n>-AC<m>` rule and `F<n>-E<m>` example across happy paths, **both-sides boundaries** (`9 -> 10` pass; `10 -> 11` reject, state unchanged), and error recovery.
3. Preserve all `SC<n>`, `F<n>`, `F<n>-AC<m>`, and `F<n>-E<m>` IDs in verification receipts.
4. **Avoid duplicate non-author sign-off:** Run author verification locally during coding. Dispatch non-author verification **once** per logic `PATCH_ID` inside [Ship and PR](../playbooks/ship-and-pr.md) (or at the end of local-only Tier 2/3 work when no PR is opened).
