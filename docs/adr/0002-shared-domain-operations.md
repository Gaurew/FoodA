# Let conversation propose actions and the backend commit them

**Status:** Accepted in Q6, Q11, Q19, and Q20

Voice and text both produce untrusted intent. Keep pricing, stock checks, strict dietary handling, cart revisions, and order submission inside shared backend operations. A diner tap confirms a reviewed cart. A structured operation can propose a cart update, and the model has no order-submit tool.

| Considered option | Trade-off |
| --- | --- |
| Model-led workflow that writes state directly | Faster to illustrate in a prompt, with different failure behavior across guest, model, and retry paths. |
| Shared deterministic operations | Requires explicit schemas and fixtures. A single implementation governs both modes and is testable without providers. |

The team can choose a voice framework or model after testing without changing the order contract. The no-key interpreter can implement fewer phrases while running the same business operations.
