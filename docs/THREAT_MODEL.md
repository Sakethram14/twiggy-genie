# Threat model

**Worth protecting:** the user's safety (diet, allergens), consent to spend, private data (address, orders), tokens.

**Not trusted:** the language model, any MCP client, the browser, all text in the dataset, everything a user types.

| Threat | Defence | Checked by |
| --- | --- | --- |
| Calling the API or MCP without a token, or with a bad or expired one | 401 before any handler runs | `test_missing_bad_and_expired_tokens_are_rejected`, `test_http_authentication_and_origin` |
| Reading or changing another user's data | The user id comes only from the token; every query filters by it; foreign ids look like missing ids | `test_two_users_are_isolated`, `test_other_users_orders_do_not_exist`, `test_conversations_are_private` |
| Stolen database | Tokens stored as SHA-256, passwords as Argon2id | `test_secrets_are_stored_hashed` |
| Password guessing | 10 attempts per account per 5 minutes, counted in the database; same answer and similar timing for unknown emails | `test_login_is_throttled_per_account` |
| Ordering without consent | One-time confirmation bound to user, cart version, total and address | `tests/test_checkout.py` |
| Replaying or racing an order | Row lock, `used_at`, unique constraint | `test_simultaneous_requests_place_one_order` |
| A yes meant for another question | A preview lapses on any message that is not a yes | `test_a_yes_to_another_question_never_places_the_old_order` |
| Prompt injection through descriptions | Never returned | `test_descriptions_are_never_returned`, adversarial case 8 |
| Prompt injection through names | The model has no dangerous power: it cannot order, cancel unasked, loosen limits or change the address | `test_injected_dish_and_restaurant_names_change_nothing`, `test_model_cannot_*` |
| A model claiming it ordered when it did not | The reply is checked and corrected | `test_model_is_not_offered_place_order_and_cannot_call_it` |
| Secrets reaching the model or the browser | Confirmation ids and tokens are stripped from both. The saved address never reaches the model provider | `test_no_secrets_or_descriptions_reach_the_model`, `test_confirmation_id_never_reaches_the_browser` |
| Malformed or huge input | Typed, bounded schemas; no SQL is built from input | `test_malformed_and_oversized_arguments` |
| Script injection, framing the page | React escapes all text; a content security policy allows only our own scripts and forbids framing | `test_security_headers_and_error_shape` |
| Endless or slow model calls | Limits on rounds, time and result size | `test_endless_tool_loop_is_stopped`, `test_slow_provider_is_abandoned` |
| Internal details in errors | Generic message to the client, traceback only in the log | `test_malformed_and_oversized_arguments` |
| Hostile web page calling `/mcp` | Origin check. Tokens are never sent automatically by a browser, so CSRF does not apply | `test_http_authentication_and_origin` |

## Accepted risks

- **`/api/eval/token` is public.** Required by the competition. It creates empty users and cannot reach existing ones.
  Someone could use it to grow the database or, by chatting, to spend the model quota. When the quota runs out, the
  rules engine answers.
- **An external assistant may lie about consent.** The server can force the steps, not prove a human took part.
- **The web app keeps its token in `localStorage`,** so a script injected into the page could read it. React escapes all
  text and no HTML is ever inserted. A production build would use an HttpOnly cookie.
- **Host header is not checked** by the app. The hosting platform routes by host name.
