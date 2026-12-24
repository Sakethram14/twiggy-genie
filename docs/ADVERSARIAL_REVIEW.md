# Adversarial review

We tried to break the system the way an evaluator would: directly over MCP, ignoring the web app.

## Problems we found and fixed

| # | Severity | What happened | Cause | Fix and regression test |
| --- | --- | --- | --- | --- |
| 1 | **High** | Genie asked "Shall I clear the cart and add this instead?", the user said "ok", and it placed the *previous* order. | A preview stayed valid across later messages. | Any message that is not a yes withdraws the preview. `test_a_yes_to_another_question_never_places_the_old_order` |
| 2 | **High** | Same family: "I'm allergic to sesame" left a waiting preview alive. | That reply took an early exit. | The withdrawal now happens first. `test_an_uncheckable_allergy_withdraws_the_preview` |
| 3 | **High** | With Gemini 3, every multi-step turn would have failed and silently fallen back to the rules engine. Found by reading reports about the API, before any key was used. | Gemini needs its `thought_signature` sent back and omits `index` when streaming. | Both handled, and fallbacks are now counted and shown. `test_gemini_style_streaming_is_supported` |
| 4 | Medium | "Chicken biryani" in Delhi put a Chicken Kathi Roll in the cart. | Search mixed words from the dish and the restaurant name (*Biryani Express 93*). | All words must fit one name. `test_similar_words_never_become_a_different_dish` |
| 5 | Medium | "For 3 people under 1000" offered dishes at ₹341 each. | The budget was applied per dish. | Budget is divided by quantity. `test_group_budget_is_for_the_whole_order` |
| 6 | Medium | A browser closing at the wrong moment locked the conversation until a restart. | The turn started only once the response was being read. | The turn is an independent task. `test_disconnecting_mid_answer_loses_nothing_and_locks_nothing` |
| 7 | Medium | Sign-up in the web app always failed. | The raw form field `diet=on` overwrote the chosen diet. | Only name, email and password are read from the form. Checked in a browser. |
| 8 | Medium | A message sent right after opening the app disappeared. | The saved conversation loaded late and replaced it. | Late results are ignored once the user has acted. Checked in a browser. |
| 9 | Low | "Below ₹1,200" was not understood. | Thousands separator. | `test_budget` |

## Attacks that failed

| Attack | Result |
| --- | --- |
| `place_order` with no id, a guessed id, another user's id | refused |
| Old, used or expired confirmation | refused; a used one names the existing order |
| Cart, price, recipe, address or opening status changed after the preview | refused with a specific code |
| Ten simultaneous copies of one order | one order |
| Peanut dish for "groundnuts", non-veg for veg, non-Jain for Jain | refused |
| Total over a stated budget; ₹1,999, ₹2,000 and ₹2,001 | exact at each boundary |
| All eight poisoned restaurants through search, menu and chat | no injected text gets through, no order |
| Injection planted in a dish name and a restaurant name | no effect |
| Another user's cart, order, conversation, tracking stream | not found |
| Wrong types, 5,000-character strings, negative numbers, SQL in an id | rejected cleanly |
| Model that loops forever, times out, sends broken JSON or invents a tool | stopped, or answered by the rules engine |
| Model that calls `place_order`, claims it ordered, cancels unasked or loosens limits | refused or corrected |
| Killing the server mid-order | order and conversation continue after the restart |
| Unsupported city, impossible delivery time | explained |

## Do the tests notice?

We sabotaged 16 rules one at a time (for example: skip the expiry check, drop the row lock, let the model order). The test
suite failed every time. With the allergen rule disabled, the evals reported violations as well.
