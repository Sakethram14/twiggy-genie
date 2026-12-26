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
| 10 | **High** | "Do kar do" is Hinglish for "make it two". It placed the order. | "Do" was on the list of yes-words because of "do it". | "Do" alone is never a yes. `test_two_in_hinglish_changes_the_quantity_and_orders_nothing` |
| 11 | **High** | "Get me a dosa under two fifty" ordered two dosas for ₹544. | Amounts were read as digits only, so the limit was lost and "two" became a quantity. Speech input writes numbers this way. | Amounts said aloud become digits first. `test_amounts_said_aloud` |
| 12 | Medium | A NUL character in any text field gave a 500, and so did two sign-ups with one email at the same moment. | Database errors were not translated. | One place turns them into 422, 409 or 503. `test_unstorable_characters_are_a_client_error`, `test_two_sign_ups_with_one_email_at_once` |
| 13 | Medium | After "make it two" went over budget, "ok, up to 700" replaced the dish instead of accepting the cart. | A new limit always started a new search. | The cart is checked against the new limit first. `test_a_higher_budget_rescues_the_same_cart` |
| 14 | Medium | Without a model, "how much is it?" got "There is no much on Twiggy", and "one more" set the quantity to one. | Unknown words were taken for dishes. | Only when the user asks for something. `test_everyday_phrases`, `test_one_more_adds_one` |
| 15 | Low | Reloading the page lost dish cards and the waiting preview; an expired session showed errors forever; link previews got a 405. | The chat saved text only, 401 was not handled mid-session, HEAD was not allowed. | `test_a_reload_restores_the_cards`, `test_app_addresses_survive_a_reload`, checked in a browser |
| 16 | Medium | On the live Explore page the whole app could be scrolled off the screen. | Labels hidden for screen readers sat outside the scrolling area and stretched the document to 5,000 pixels. Found on the live site by a second scrollbar. | The scrolling areas now contain them. Checked in a browser on every page |
| 17 | Low | The app said "Good morning" next to evening snacks. | The greeting used the browser's clock, the suggestions Indian time. | One clock for both, `lib/time.ts` |
| 18 | **High** | After a deployment, anyone who had visited before kept seeing the old app. | The page's version tag came from its date and size. On Vercel both stayed the same. Found because an address opened earlier looked old and a new one did not. | The tag is a hash of the content. `test_a_new_version_is_noticed_even_with_the_same_date_and_size` |
| 19 | Medium | Genie offered Butter Chicken. After "the first one" it put Chicken Kathi Rolls in the cart and asked for a yes to those. | With a model, "the first one" was left to the model, which searched again. The evals did not compare the two dishes, so they passed. | Code adds exactly the dish on offer. The evals now compare. `test_the_dish_on_offer_is_the_dish_that_is_added` |
| 20 | **High** | Genie offered "Hyderabadi Chicken Biryani for ₹320". No restaurant in the city charges that. | When a search fails, the model gets the names of other dishes without prices, and it made some up. The evals did not read prices in the text. | Code compares every price next to a dish with what the tools said, and the model must correct it. The evals check it too. `test_an_invented_price_never_stays` |
| 21 | Medium | "Order 10 paneer biryanis" where there are none: ten kadai paneers in the cart. It said so and waited for a yes, but nobody had asked for them. A new line in the prompt did not stop it. | The prompt was the only thing in the way. | The Toolbox refuses to add something else when every search for the named dish came back empty. `test_a_named_dish_is_not_replaced_without_asking` |
| 22 | Medium | Two answers out of 86 were only "We don't" and "All". | Gemini sometimes ends a stream in the middle of a sentence. | Code notices, clears the text and asks again once, then the rules engine answers. `test_a_cut_off_answer_is_asked_for_again` |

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

## In the browser

24 scripted checks in Chromium against a local server. They were run by hand and the script is not in the repository. Among them: double-clicking yes places one order, changing the cart withdraws the yes, going
offline and coming back, a session that expires mid-chat, a dish from another restaurant, a spoken yes, no sideways scrolling
from 320 to 1920 pixels, and no WCAG A or AA violation found by axe on any page.

## Do the tests notice?

We sabotaged 16 rules one at a time (for example: skip the expiry check, drop the row lock, let the model order). The test
suite failed every time. With the allergen rule disabled, the evals reported violations as well.
