# Use a single-use QR for one device per visit

**Status:** Accepted in Q4, Q8, Q14, and Q21

FoodA should avoid account signup and cross-party access to private table data. Staff open a visit and display a fresh QR that binds the first claiming phone to that visit. Staff close invalidates guest access.

| Considered option | Trade-off |
| --- | --- |
| Permanent QR with a staff-provided visit code | Supports fixed stickers. Adds a code entry step and code distribution to every visit. |
| Fresh, single-use QR | Keeps guest entry to one scan. Staff need a way to present the QR and help if a guest loses access. |
| Multi-device party cart | Lets everyone order. Introduces membership, shared edits, and confirmation coordination. |

Keep staff and guest authorization distinct. Test claim races and closure, and validate QR issuance workload with an operator before a real pilot.
