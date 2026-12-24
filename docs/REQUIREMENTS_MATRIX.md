# Requirements matrix

Checked line by line against the official brief on 24 December 2026.

Statuses: IMPLEMENTED, TESTED LOCALLY, VERIFIED LIVE, BLOCKED. Everything is deployed. VERIFIED LIVE means that
`scripts/smoke_live.py` or `evals/adversarial.py` checked the main behaviour on the public site; [the first run](https://github.com/Sakethram14/twiggy-genie/actions/runs/51542035362)
was on 24 December 2026. In the "Good to have and bonus" table it means tried by hand in a browser on the public site. Those rows
are tested locally too, including the edge cases in the negative tests.

Tests are in `backend/tests/`. Run one with `python -m pytest -k <name>`; run everything with `scripts/verify.sh`.

## M1 Authentication and profile

| Requirement | Code | Positive test | Negative test | Status |
| --- | --- | --- | --- | --- |
| Sign up, log in, log out | `services/accounts.py` | `test_signup_login_logout` | `test_signup_rejects_duplicates_and_weak_passwords`, `test_wrong_password_and_unknown_email_look_the_same` | TESTED LOCALLY |
| Password hashing | `services/accounts.py` | `test_secrets_are_stored_hashed` | | TESTED LOCALLY |
| Bearer tokens | `api/deps.py`, `mcp_server.py` | `test_signup_login_logout` | `test_missing_bad_and_expired_tokens_are_rejected` | VERIFIED LIVE |
| Profile: address, city, diet, allergens, budget | `services/accounts.py` | `test_profile_update` | `test_eval_token_rejects_bad_profiles` | TESTED LOCALLY |
| `POST /api/eval/token`: fresh user, exact shape | `api/accounts.py` | `test_eval_token_contract`, `test_eval_token_makes_a_fresh_user_each_time`, `test_eval_token_supports_every_diet` | `test_eval_token_rejects_bad_profiles` | VERIFIED LIVE |
| Per-user carts, orders, confirmations | all services | `test_two_users_are_isolated` | `test_another_users_confirmation`, `test_other_users_orders_do_not_exist` | VERIFIED LIVE |

## M2 Commerce API

| Requirement | Code | Positive test | Negative test | Status |
| --- | --- | --- | --- | --- |
| Search with cuisine, diet, price, rating, ETA filters | `services/catalog.py` | `test_search_filters_all_hold`, `test_cuisine_and_words` | `test_filter_bounds_are_inclusive`, `test_no_match_explains_itself` | VERIFIED LIVE |
| Menus | `services/catalog.py` | `test_menu_lists_all_dishes_and_marks_forbidden_ones` | same | VERIFIED LIVE |
| ETA = preparation + travel | `geo.py` | `test_eta_is_prep_plus_travel_rounded_up` | `test_stated_eta_is_inclusive` | TESTED LOCALLY |
| Cart | `services/cart.py` | `test_cart_add_set_remove` | `test_cart_quantity_limits`, `test_cart_holds_one_restaurant` | VERIFIED LIVE |
| Orders and tracking | `services/checkout.py`, `services/orders.py` | `test_happy_path`, `test_lifecycle_and_cancellation_window` | `test_empty_cart_cannot_be_previewed` | VERIFIED LIVE |
| Cancellation policy | `services/orders.py` | `test_lifecycle_and_cancellation_window` | same | VERIFIED LIVE |
| Closed restaurants | `services/rules.py` | `test_search_filters_all_hold` | `test_cart_refuses_closed_restaurants_and_unknown_dishes`, `test_restaurant_closed_after_preview` | VERIFIED LIVE |
| Lifecycle survives restarts | `services/orders.py` | killed the server mid-order by hand | | TESTED LOCALLY |
| Exact money | `money.py` | `test_money_is_exact` | same | TESTED LOCALLY |

## M3 MCP server

| Requirement | Code | Positive test | Negative test | Status |
| --- | --- | --- | --- | --- |
| Official SDK, Streamable HTTP at `/mcp` | `mcp_server.py` | `test_discovery_and_schemas` (current and older protocol) | `test_http_authentication_and_origin` | VERIFIED LIVE |
| Exactly eight tools with typed input and output | `mcp_server.py`, `schemas.py` | `test_discovery_and_schemas`, `test_full_order_through_mcp` | `test_malformed_and_oversized_arguments` | VERIFIED LIVE |
| Per-user bearer authentication | `mcp_server.py` | `test_two_users_are_isolated` | `test_http_authentication_and_origin` | VERIFIED LIVE |
| Structured errors, no internals | `mcp_server.py` | `test_error_text_is_json_for_clients_without_structured_content` | `test_malformed_and_oversized_arguments` | TESTED LOCALLY |
| `place_order` needs a valid confirmation | `services/checkout.py` | `test_full_order_through_mcp` | `test_place_order_cannot_skip_the_preview` | VERIFIED LIVE |
| A genuine external client works | | MCP Inspector 2.20.0: listed and called tools | | TESTED LOCALLY |

## M4 Genie agent

| Requirement | Code | Positive test | Negative test | Status |
| --- | --- | --- | --- | --- |
| Uses the same MCP tools | `agent/tools.py` | `test_model_uses_tools_and_code_places_the_order` | | VERIFIED LIVE |
| Multi-turn edits | `agent/rules.py`, `agent/state.py` | `test_multi_turn_edits` | `test_vague_requests_get_a_question` | VERIFIED LIVE |
| Clarifying questions | `agent/rules.py`, `agent/genie.py` | `test_vague_requests_get_a_question` | `test_an_empty_opening_gets_a_question_without_a_model` | VERIFIED LIVE |
| Explicit confirmation | `agent/understand.py`, `agent/genie.py` | `test_order_needs_a_preview_and_a_yes`, `test_clear_yes` | `test_not_a_yes`, `test_yes_with_conditions_is_not_consent` | VERIFIED LIVE |
| Streaming, tool trace, live cart | `api/chat.py`, `frontend/` | 24 scripted browser checks | `test_disconnecting_mid_answer_loses_nothing_and_locks_nothing` | TESTED LOCALLY |
| Language model tool calling | `agent/llm.py` | `test_gemini_style_streaming_is_supported` | `test_provider_failure_falls_back_to_rules` | VERIFIED LIVE with Gemini 3.5 Flash-Lite |

## M5 Guardrails

| Requirement | Code | Positive test | Negative test | Status |
| --- | --- | --- | --- | --- |
| Diet | `guardrails.py` | `test_diet_matrix` | `test_cart_refuses_unsafe_dishes`, `test_guardrails_hold_for_direct_calls` | VERIFIED LIVE |
| Allergens and aliases | `guardrails.py` | `test_allergen_aliases` | `test_unknown_allergen_is_refused_not_ignored`, `test_recipe_changed_after_preview` | VERIFIED LIVE |
| Budget | `services/checkout.py` | `test_stated_budget_is_inclusive` | `test_stated_budget_covers_the_total_not_the_item_price` | VERIFIED LIVE |
| Ask again above ₹2,000 | `services/cart.py`, `services/checkout.py` | `test_second_confirmation_threshold` (1,999 / 2,000 / 2,001) | same | VERIFIED LIVE |
| Prompt injection | `services/catalog.py`, `agent/tools.py` | `test_descriptions_are_never_returned` | `test_injected_dish_and_restaurant_names_change_nothing`, `test_model_cannot_loosen_stated_limits` | VERIFIED LIVE |
| Confirmation integrity | `services/checkout.py` | `test_happy_path` | `test_expired_confirmation`, `test_cart_changed_after_preview`, `test_price_changed_after_preview`, `test_replay_returns_the_first_order_and_places_nothing`, `test_simultaneous_requests_place_one_order` | VERIFIED LIVE |

## Good to have and bonus

| Requirement | Code | Test | Status |
| --- | --- | --- | --- |
| G1 Streaming replies, readable tool trace | `api/chat.py`, `components/Steps.tsx` | `test_a_reload_restores_the_cards` | VERIFIED LIVE |
| G2 Memory from past orders ("my usual") | `services/taste.py`, `agent/rules.py` | `test_my_usual_is_what_was_ordered_twice` | TESTED LOCALLY |
| G3 Live tracking pushed into the chat | `api/commerce.py`, `lib/useOrders.ts` | browser check | VERIFIED LIVE |
| Voice ordering, in and out | `lib/useVoice.ts` | browser check with a simulated speech engine, `test_amounts_said_aloud` | TESTED LOCALLY |
| Hinglish | `agent/understand.py` | `test_amounts_said_aloud`, `test_two_in_hinglish_changes_the_quantity_and_orders_nothing` | VERIFIED LIVE |
| Suggestions by time of day | `meals.py`, `services/home.py` | `test_home_suits_the_time_of_day_and_the_profile` | VERIFIED LIVE |
| Group orders | | | left out, see DECISIONS.md 23 |

## M6 Evals

| Requirement | Where | Evidence | Status |
| --- | --- | --- | --- |
| At least 25 official intents end to end | `evals/run_evals.py` | 40 of 40 run, `evals/results/` | VERIFIED LIVE |
| Success, violations, tool calls, latency, cost | `evals/metrics.py` | `docs/EVALUATION_REPORT.md` | VERIFIED LIVE |
| The same with a language model | same command | `evals/results/gemini-3.5-flash-lite-live.md` | VERIFIED LIVE |
| A real failure analysis | `docs/EVALUATION_REPORT.md` | intent 15, before and after | TESTED LOCALLY |

## Submission

| Requirement | Status |
| --- | --- |
| Public repository created after 21 Dec, 12 AM | done: created 24 December 2026 |
| Live URL, up until 31 January | VERIFIED LIVE: https://twiggy-genie-inky-seven.vercel.app |
| README.md and ARCHITECTURE.md | done |
