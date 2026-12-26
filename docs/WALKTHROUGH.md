# Walkthrough preparation

You will be asked to explain this code, so read it. The order below takes roughly half a day. For each part: read the
files, run the command, then answer the questions aloud *before* looking at the short answers. They are reasons to
understand, not lines to memorise. If you would have decided differently, say so in the interview.

## Read in this order

| # | Files | Lines | You should be able to explain |
| --- | --- | --- | --- |
| 1 | `guardrails.py`, `money.py`, `geo.py` | 250 | Who may eat what, and how the ETA is computed |
| 2 | `models.py` | 235 | Why a confirmation is a table |
| 3 | `services/cart.py`, `services/checkout.py` | 300 | **The most important files.** How an order can and cannot happen |
| 4 | `services/orders.py` | 100 | How a simulator works without a worker |
| 5 | `mcp_server.py` | 250 | What a tool is and where the user comes from |
| 6 | `agent/understand.py`, `agent/state.py` | 420 | How a yes is recognised, how "make it two" resolves |
| 7 | `agent/tools.py`, `agent/genie.py`, `agent/llm.py` | 730 | What the model may do and what happens when it misbehaves |
| 8 | `services/catalog.py`, `agent/rules.py` | 610 | Search, and the engine without a model |
| 9 | `frontend/src/lib/` and `SignedIn.tsx` | 800 | How the chat stream becomes a screen, and when a yes is awaited |
| 10 | `tests/test_checkout.py`, `tests/test_agent.py`, `evals/checks.py` | 1,050 | What is proven, and what is not |

## The three questions the brief announces

- **Why does the confirmation id live in code?** Because consent must be a fact, not a claim. The id is a database row that says
  "this user saw this exact cart, total and address". The model never sees it and is not offered `place_order`, so nothing it
  says can create an order. Anything that changes after the preview makes the id useless. (Section 2.)
- **How does the agent decide to ask or to act?** In three steps. Code asks when a conversation opens with nothing to go on
  ("something nice"). Otherwise the model chooses: if the user said "order", it picks and previews; if they are looking, it
  shows up to three options. If the dish the user named does not exist, code stops the model from adding something else. And
  whatever it decides, *ordering* always waits for a yes that `is_yes()` accepts. (Section 4.)
- **One eval failure and what you changed.** Intent 5, "order 10 paneer biryanis". There are none in Pune, and Gemini put ten
  kadai paneers in the cart. First we told it not to in the prompt, and the next run did it again. Then we made the Toolbox
  refuse: if every search for the named dish came back empty, nothing else can be added in that turn, and Genie has to ask. That is
  the project's main idea in one story: a prompt is a request, code is a rule. A second story is the invented price of ₹320,
  which the evals had passed. Both are in EVALUATION_REPORT.md under "The 26 December runs". (Section 5.)

## 1. Rules

Run: `python -m pytest tests/test_rules.py -v`

- **Why are the rules in code and not in the prompt?** A prompt is a request; a model may ignore it or be talked out of it.
  An allergy cannot depend on that.
- **Is a vegetarian dish fine for a Jain user?** Not automatically. `jain_friendly` must be true; 1,264 veg dishes are not.
- **What if a label is missing or unknown?** Refused. `ALLOWED_VEG_TYPES` lists what is allowed, so anything else fails.
- **Why does "Fish Fry" need a special rule?** The dataset has no fish label. The name reveals it. Names can only add
  restrictions.
- **Why paise?** `0.1 + 0.2 != 0.3` in floating point. Integers compare exactly at ₹2,000.

Try it: set a Jain profile, call `get_menu` for R001 and read the `blocked_reasons`.

## 2. Checkout

Run: `python -m pytest tests/test_checkout.py -v`

- **What does a confirmation id stand for?** Permission for one exact order: this user, this cart version, this total, this
  address, for ten minutes, once.
- **Why a version number and not a copy of the cart?** Any change raises it, even changing something and changing it back.
  Comparing one integer is simpler than comparing carts.
- **Two identical requests arrive together. What happens?** Both try to lock the user's cart row (`FOR UPDATE`). One waits.
  When it continues, `used_at` is set and it is refused. If that code were wrong, the unique constraint on
  `orders.confirmation_id` would still stop it.
- **The network drops after ordering and the client retries?** It gets `CONFIRMATION_ALREADY_USED` with the `order_id` of the
  order that exists.
- **Why validate again when placing?** Between preview and yes a restaurant can close, a price or recipe can change, or the
  user can edit their allergies.
- **How does ₹2,000 work, and can a client skip it?** The first `place_order` returns a second id and orders nothing. That id
  did not exist before, so it cannot be guessed or set in advance. A client *could* use it at once without asking
  anyone; the server cannot see that. Genie can, and requires a second yes.

Try it: delete `.with_for_update()` in `cart.py`, run the tests, watch one fail, and put it back.

## 3. MCP

Run: the MCP Inspector command from the README.

- **What is MCP?** A standard way for a program to offer tools to AI applications. The client asks "what can you do"
  (`tools/list`), gets names, descriptions and JSON schemas, and calls them (`tools/call`).
- **What is Streamable HTTP?** One endpoint. The client POSTs a message and gets JSON or an event stream back. We answer with
  JSON because our tools return once.
- **How is it different from the REST API?** REST is for our web app. MCP describes itself, so a model that has never seen it
  can use it. Both call the same services.
- **Where do the schemas come from?** The Python type hints and the Pydantic models in `schemas.py`.
- **How does a tool know who is calling?** The SDK calls our `TokenVerifier` before any tool runs. `_user_id()` reads the result.
- **Why no OAuth?** Time. Bearer tokens cover clients that can set a header. It is the first thing on the roadmap.

## 4. Agent

Run: `python -m pytest tests/test_agent.py tests/test_understand.py -v`

- **Walk through one turn.** Read limits and intent, withdraw any old preview unless this is a yes, then: place the order, or
  ask the model, or use the rules engine. Every action goes through the Toolbox to `/mcp`.
- **How does "make it two" know what "it" is?** From the cart. One dish: change it. Several: ask which. None: ask what they want.
- **What if the model ignores its instructions?** It has no `place_order`. If it calls it anyway, `_refusal()` blocks it. Limits
  are merged in `_apply_limits()`. If it claims an order was placed, the reply is corrected. If it quotes a price no tool gave, or
  stops mid-sentence, `_problem_with()` clears the answer and it must write it again. The second time, the rules engine answers.
- **"The first one": who decides which dish that is?** Code, in `_takes_what_was_offered()`. The model used to search again and
  sometimes added another dish.
- **How are loops bounded?** `agent_max_steps` is 8, each provider call has 30 seconds, each turn 90.
- **What happens when the provider is down?** One retry, then the rules engine. If the cart was already changed in this turn,
  the rules are *not* run, because they might repeat the change; the user sees the cart instead.
- **Tell us about a bug.** The best one is number 1 in ADVERSARIAL_REVIEW.md: a yes to one question placed an order from another.
- **Why send `extra_content` back to the provider?** Gemini 3 attaches a signature to each tool call and rejects the next request
  without it.

## 5. Evals

Run: `python -m evals.run_evals --ids 15 --verbose`

- **What is a success?** See the definitions in EVALUATION_REPORT.md. Know them exactly.
- **Why not let a model judge?** Whether a dish contains peanuts is a fact. A lookup is cheaper and always right.
- **Why are the checks not reusing `check_dish`?** A bug there would then hide itself.
- **Is 40/40 impressive?** Say honestly what it means: 12 distinct sentences, known in advance.
- **What was your failure?** Intent 5, above. With the rules engine it was intent 15: "chicken biryani" found a chicken *roll* at
  *Biryani Express*, because search mixed words from two names.
- **What did the model score, and at what cost?** Gemini 3.5 Flash-Lite, three full runs: 40, 39 and 37 of 40, with no
  violations in any. After the last fixes, the ten affected requests passed 10/10. About 5 s median for
  the first answer and $0.003 per intent at paid prices. Add that 6 of the 40 never reach the model.
- **Why did the score go down?** Mostly chance: the model's answers vary, and the same checks gave all three scores. That is why one
  good run proves little, and why the fixes went into code.
- **What did the model get wrong at first?** It guessed at "something nice". See "What the first Gemini runs got wrong" in
  EVALUATION_REPORT.md, and be able to tell one of the three stories.
- **Why this model?** The free tier allows about 500 calls a day. The larger Flash models are reported to allow only 20.

## 6. The web app

Run: `npm run dev` in `frontend/`, and open the browser's network tab while you chat.

- **How do tool calls appear while Genie works?** The server sends events. `useGenie` handles each by name and updates the last
  message.
- **What if the user changes the cart while a yes is awaited?** The yes is withdrawn on screen, and on the server the cart's
  version has moved on, so the old confirmation would be refused anyway.
- **Does a spoken yes count?** Yes, through the same `is_yes()`.
- **Where do the pictures come from?** `DishArt` draws them from the dish's name.

## 7. Design and deployment

- **Why PostgreSQL?** Row locks, constraints and arrays, all used here.
- **Why not microservices, LangGraph, a vector database?** DECISIONS.md 1, 5 and 6.
- **Vercel starts and stops instances at will. Why does nothing break?** All state is in the database, MCP is stateless, and
  order status is computed from timestamps. Two instances handling the same user meet at the row lock.
- **What had to change for Vercel?** Decisions 2 and 20. Both are good stories: code that works in one process can be wrong in
  two.
- **How would it scale?** End of ARCHITECTURE.md.
- **What would change for real?** Payment, OAuth, real routing, events from restaurants, email verification, removing the
  evaluation endpoint, an HttpOnly cookie.

## Say this plainly

AI tools were used to build this, which the rules allow. Do not claim to have written, measured or deployed anything you
did not. "I had an AI build this part; here is how it works and why" is a strong answer. "I'm not sure, let me look" is a
fine one.
