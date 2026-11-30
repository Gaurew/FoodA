# Product context and requirements

## Product vision

FoodA is a digital restaurant captain that helps a diner predict what a dish will be like, choose it with confidence, and get the order to restaurant staff. It should be conversational and clearly identify itself as an AI assistant. Restaurant staff remain available for safety, exceptions, and payment.

## Where the idea comes from

| Status | What we know or want to test |
| --- | --- |
| Lived observations | Diners ask waiters for suggestions, call friends who have visited, or ask people at nearby tables what they ordered. Menus can leave questions about texture, heat, portion, and preparation. Some diners arrive ready to order. Staff can be busy, and detailed dish feedback may be lost. |
| Product hypothesis | Grounded descriptions and relevant experiences may help diners predict whether they will enjoy a dish. Cravings such as “succulent, spicy yet comforting” may be easier to say than to express through menu filters. |
| Business hypothesis | Owners may value fewer repetitive menu questions and clearer dish feedback. Staff may accept the workflow if starting visits, acknowledging orders, and dealing with exceptions fit service. |
| Unknowns | How often these problems matter, whether diners will speak at a table, what staff can reliably verify, whether feedback changes choices, and whether the workflow adds or removes work. |

The observations come from the founders and people they know. They are starting points for discovery. There is no partner dependency for the prototype and no validated revenue, adoption, or staffing impact.

## Users and distribution

The first diner is deciding at an unfamiliar independent restaurant or café. The same entry point supports an adventurous diner, someone with an exact order in mind, and one person ordering for a group with differing preferences. Returning diners can use the same guest flow. Remembered profiles are deferred.

The independent owner is the buyer. Captains and waiters introduce the QR, acknowledge orders, check exceptions, and handle the bill. Kitchen staff receive accurate items and notes through the restaurant's staff handoff. The initial adoption path is a single owner or captain trying one service setup, with no POS integration. Before a real pilot, check who maintains menu facts and availability, who watches the queue, and whether the per-visit QR fits table turnover. For the hackathon, use the published Izipizi Street menu snapshot with simulated table visits and illustrative dish imagery.

## Discovery and differentiation

| Lens | How it shapes FoodA |
| --- | --- |
| Proven → Better → New | Diners already ask for guidance. FoodA makes that guidance available at the table, with visible evidence and a direct route to ordering. It then lets a new diner's dish-specific experience help the next party. |
| Double Diamond | Use observed workarounds to discover, define the prototype around choice confidence, develop a small menu and phone interaction, then deliver and observe a complete dining flow. Fit any customer conversations around milestone boundaries and update the ledger when evidence changes the scope. |
| Input → Process → Output | A diner supplies a craving or an exact order. FoodA grounds it in restaurant data, checks constraints, and proposes choices or cart edits. The diner sees a reason, a reviewed cart, and an order or a clear handoff. |
| Distribution backwards | Staff introduce the product at the table. The diner can scan and act immediately as a guest. An owner or captain must see staff handoff and menu upkeep before judging whether the workflow belongs in service. |
| Verification | Show a working staff acknowledgment and actual feedback reuse on fresh visits. Observe whether diners can explain why a suggestion fits. Keep new features behind those checks. |

| Product risk | First check |
| --- | --- |
| Value | Observe whether a diner choosing an unfamiliar dish can explain the fit and feels ready to decide. Ask what they normally do and what FoodA added. |
| Usability | Observe a phone scan, a noisy voice turn, text recovery, and cart confirmation. Watch a staff member try opening and acknowledging a visit. |
| Feasibility | Compare voice candidates on the same bilingual fixtures, then test on a phone. Verify isolation, retry behavior, acknowledgment, and feedback persistence independently. |
| Viability | If an owner or captain is available, ask them to walk through QR issuance, queue ownership, menu upkeep, and exceptions. Record reactions as qualitative observations. |

## Confirmed prototype requirements

Priority **Core** is needed to demonstrate the differentiating flow or protect the user. **Lifecycle** is included at limited depth.

| ID | Priority | Behavior and acceptance | Decisions |
| --- | --- | --- | --- |
| P01 | Core | Staff open a table visit and display a fresh QR. One guest phone claims it, keeps access on refresh, and sees the restaurant and table. A second phone sees no private visit data. Closing the visit expires its access. | Q3, Q4, Q8, Q14, Q21 |
| P02 | Core | The digital captain welcomes the diner without a questionnaire and follows the language of the first meaningful turn. Opening the hosted craving panel starts the voice conversation. The microphone stays ready during the welcome and spoken replies. Diners can interrupt by speaking or stop capture with the mic button. Pauses end individual utterances. Show listening status during speech and keep Ask exchanges in the active visit for context. Support correction and typing. Route spoken requests directly to the assistant. Reply aloud in configured voice mode, address diners respectfully in Hindi and Hinglish, and present decision-critical details visually. English and Hinglish are the first phone acceptance targets. | Q2, Q4, Q5, Q9, Q11, Q17, Q25, Q36, Q38, Q39, Q40, Q41, Q42, Q43, Q45, Q50 |
| P03 | Core | A diner can describe a craving, ask about an unfamiliar dish, compare relevant dishes, or give differing preferences for a group. Explain why each suggestion fits from available evidence. Ask only when uncertainty affects the choice or action. Direct orders can skip discovery. | Q2, Q4, Q8, Q16, Q20 |
| P04 | Core | A diner can add, remove, and change quantities or modifiers. Quantities, distinct variants, unit menu prices, and requests pending staff review appear in the cart. The aggregate appears at billing. Strict dietary uncertainty blocks the affected item and offers staff help. Hosted conversation applies clear selections and corrections to the review cart in one turn and opens cart review when the diner explicitly asks to place the order. | Q6, Q16, Q19, Q38, Q41, Q42, Q45, Q50 |
| P05 | Core | A tap on the reviewed summary submits one order. Staff can see and acknowledge it. The diner sees the actual acknowledgment. Duplicate submissions and changes during review follow the [invariants](invariants.md). | Q6, Q10, Q19 |
| P06 | Lifecycle | The guest can place another order, call staff, and request the bill. The bill reflects submitted orders. Staff handle payment and see the request. | Q15 |
| P07 | Core | Before the visit closes, a diner can give feedback about a dish they ordered. Bind it to the correct dish with consent, preserve the diner's meaning, and make a relevant comment retrievable in a fresh visit with individual attribution and source type. | Q7, Q16, Q20, Q21 |
| P08 | Core | A public checkout can complete discovery, order, staff acknowledgment, service, bill, and feedback reuse in labeled no-key mode. The configured demo exercises real voice and the same business operations. | Q11, Q17, Q20, Q22 |

## A representative service

Staff open a simulated Izipizi Street visit. Diner A scans the QR and asks for something “spicy but comforting, aur chicken soft ho.” FoodA shows a menu match and explains the available evidence. Diner A asks for two and adds a preparation request for staff, checks the displayed cart, and taps **Place order**. Staff acknowledge it. Later Diner A requests the bill and consents to saving feedback about the chicken. Staff close the visit. Diner B opens a fresh visit, describes a related craving, and sees the comment attributed to one diner alongside menu facts. See the [evaluation fixtures](evaluation.md) for variants and failures.

## Scope boundaries

Defer accounts, remembered taste, social recommendations, multi-phone carts, restaurant-managed tablets, payments, POS integration, diner-visible kitchen-stage tracking, and real-time menu administration. Gallery-quality media, broad menu coverage, and live hosting can be cut while retaining the core acceptance criteria.
