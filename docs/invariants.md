# Invariants

These rules apply to hosted voice, guided text, REST calls, and retries. Verify them at the backend boundary.

| ID | Rule | Observable violation to test |
| --- | --- | --- |
| I01 | A submission requires the diner's explicit tap on a reviewed cart. Confirmation binds to the active visit and the displayed cart revision and quote. A model or transcript has no submit operation. | A spoken “yes,” stale quote, or unrelated request produces an order. |
| I02 | An authorized retry of an accepted confirmation returns the original outcome. A single reviewed cart produces at most one order, even with distinct retry keys or concurrent requests. Order creation and cart advancement commit together. | Two queue entries appear, or a timeout leaves an order with an editable submitted cart. |
| I03 | The backend validates quantities and availability and computes money in exact decimal rupees from restaurant data. Order lines keep the confirmed price and modification snapshot. Bill totals sum submitted snapshots. | Model text sets a price or a menu change alters the bill for an existing order. |
| I04 | Restaurant menu data supplies ingredient, preparation, availability, and modification facts. Unknown strict dietary compatibility blocks the affected item; follow the staff handoff. Pending ordinary requests appear as pending on both sides. | Diner feedback is used as proof of allergy suitability or an unsupported request appears guaranteed. |
| I05 | Every private operation verifies its visit or staff scope. A table label and a used QR give no private access. Staff close revokes guest access, and the next visit starts with a fresh cart and credentials. | A second phone or stale session reads another visit's cart or bill. |
| I06 | A successful response corresponds to committed state. Staff acknowledgment changes only after an authenticated staff action. A failed action is shown as failed or unconfirmed with a recovery path. | A provider timeout, rejected action, or lost request is described as success without checking state. |
| I07 | Feedback reuse requires consent, a dish the guest ordered, the original meaning, and source attribution. Seeded examples and collected comments carry distinct labels. An individual opinion remains an individual opinion. | A comment gets assigned to the wrong dish or appears as a customer consensus. |
| I08 | Collection and storage use the minimum data needed for the visit and feedback loop. FoodA does not persist raw mic audio or log credentials, raw voice transcripts, or private visit content by default. | A trace or checkout fixture contains a live credential, audio clip, or unrelated diner details. |
