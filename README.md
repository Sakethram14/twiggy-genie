# Twiggy Genie

**Understands preferences. Respects constraints. Never orders without consent.**

Order food by asking for it. Twiggy is a fictional delivery platform in six Indian cities. Its catalogue, cart and
orders are exposed as eight MCP tools, so any assistant that speaks MCP can order. Genie is Twiggy's own assistant, and
it uses those same tools.

> "Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian."

| | |
| --- | --- |
| Live app | https://twiggy-genie-inky-seven.vercel.app |
| MCP server | `https://twiggy-genie-inky-seven.vercel.app/mcp` |
| Repository | https://github.com/Sakethram14/twiggy-genie |
| Built for | India AI Open, Round 2, AI Engineer (Build) |

![Genie has filled the cart and waits for a yes](docs/images/genie.png)

![The same app on a phone](docs/images/phone.png)

## What it does

- **Finds food within your limits.** Diet, allergens, budget, delivery time, spice and rating, all checked in code.
- **Holds a conversation.** "Make it two", "swap the paneer for something less spicy", and Hinglish such as "300 ke andar kuch
  dikhao". Type it or say it: Genie listens and answers aloud in browsers that support speech.
- **Asks before acting.** Vague requests get one question. Every order needs a preview and an explicit yes. Orders above
  ₹2,000, or above your usual budget, need two.
- **Shows its work.** Each answer lists the real MCP calls behind it, with inputs, outputs and timing.
- **Tracks orders live** over server-sent events, in the chat and next to it.
- **Knows the time and your habits.** It suggests dishes that suit the hour, and "my usual" is what you ordered twice.
- **Is a complete app without the chat too.** Search with filters, menus that show why a dish is not for you, one-tap reorder,
  and guest accounts you can keep.
- **Works from other assistants.** Same tools, same rules: the safety is in the server, not in Genie's prompt.
- **Keeps answering without a model.** If the language model is missing or fails, a built-in rules engine takes over,
  and the app says so.

## Test logins

None are needed. Open the live app, type what you feel like eating, and it starts a guest session. Signing up takes a name, an
email and a password; nothing is sent to the email. For a fresh user with a fixed diet, allergies, city and budget, over the API or
MCP, use `POST /api/eval/token` ([below](#connect-another-assistant-over-mcp)).

## Feature status

| Requirement | Status |
| --- | --- |
| M1 Accounts and profile | Done |
| M2 Commerce API | Done. The delivery is simulated and runs in about three and a half minutes |
| M3 MCP server, eight tools | Done |
| M4 Genie | Done |
| M5 Guardrails | Done |
| M6 Evals | Done, results [below](#tests-and-evals) |
| G1 Streaming and tool trace, G2 memory ("my usual"), G3 live tracking | Done |
| Bonus: Hinglish, suggestions by time of day | Done, common phrases |
| Bonus: voice in and out | Done where the browser supports it. Tested with a simulated microphone |
| Bonus: group orders | Not built, on purpose ([decision 23](docs/DECISIONS.md)) |

Every requirement with its code and tests: [docs/REQUIREMENTS_MATRIX.md](docs/REQUIREMENTS_MATRIX.md).

## How it is built

One Python application serves the web app, the REST API, the MCP server and the agent. PostgreSQL holds all state, so
any number of copies can run side by side. It is deployed on Vercel.

```mermaid
flowchart LR
  Browser[Web app] -->|chat, SSE| Genie[Genie agent]
  Browser -->|REST| API[Commerce API]
  Other[Claude Code, Cursor,<br>MCP Inspector ...] -->|Streamable HTTP| MCP[MCP server<br>8 tools]
  Genie -->|MCP client,<br>user's own token| MCP
  Genie <-->|chat completions| LLM[(Model provider)]
  MCP --> Services[Domain services<br>and guardrails]
  API --> Services
  Services --> DB[(PostgreSQL)]
```

Python 3.13, FastAPI, SQLAlchemy, Alembic, PostgreSQL 16, the official MCP SDK (v2), React 19, TypeScript, Vite and
Tailwind CSS. [ARCHITECTURE.md](ARCHITECTURE.md) explains the design and [docs/DECISIONS.md](docs/DECISIONS.md) the
trade-offs.

## Run it

**With Docker** (nothing else needed):

```bash
docker compose up --build      # then open http://localhost:8000
```

**Without Docker** (Python 3.11+, Node 22+, PostgreSQL 14+):

```bash
createdb twiggy
cp .env.example .env                      # set DATABASE_URL, and optionally the LLM_* values

python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
(cd frontend && npm ci && npm run build)

cd backend && ./start.sh                  # migrates, loads the dataset, serves on port 8000
```

For frontend work, run `npm run dev` in `frontend/` as well. It forwards API calls to port 8000.

The dataset is loaded on every start by `python -m app.seed`. It upserts by the original ids, so repeating it is safe.

**Language model.** Genie works with any OpenAI-compatible endpoint that supports tool calling. Set `LLM_BASE_URL`,
`LLM_API_KEY` and `LLM_MODEL`. `.env.example` is filled in for Gemini. Leave them empty to use the rules engine. The live site
uses Gemini's free tier, so Google may use those messages to improve its products; the saved address is never sent.

## Connect another assistant over MCP

- **URL:** `https://twiggy-genie-inky-seven.vercel.app/mcp` (Streamable HTTP, protocol versions up to 2026-07-28 and the older handshake versions)
- **Header:** `Authorization: Bearer <token>`

On the Account page of the web app, under *Use Twiggy from another assistant*, create a token for your account. For a throwaway user:

```bash
curl -X POST https://twiggy-genie-inky-seven.vercel.app/api/eval/token -H 'Content-Type: application/json' \
  -d '{"diet": "veg", "allergens": ["peanuts"], "city": "Hyderabad", "budget": 500}'
# {"token": "twg_..."}
```

Every call creates a new user with that profile. `diet` is `veg`, `nonveg`, `jain` or `eggetarian`. `allergens` and
`budget` are optional.

```bash
# Claude Code
claude mcp add --transport http twiggy https://twiggy-genie-inky-seven.vercel.app/mcp --header "Authorization: Bearer twg_..."

# MCP Inspector, from the command line
npx @modelcontextprotocol/inspector --cli https://twiggy-genie-inky-seven.vercel.app/mcp --transport http \
  --header "Authorization: Bearer twg_..." --method tools/list
```

| Tool | What it does |
| --- | --- |
| `search_restaurants` | Open restaurants in the user's city with their best matching, allowed dishes. If no name matches, the kinds of dishes there are |
| `get_menu` | One restaurant's full menu; dishes the user cannot have are marked with the reason |
| `add_to_cart` | Add, set a quantity, remove (`set` to 0) or start over (`replace_cart`) |
| `view_cart` | The cart, its total and warnings |
| `preview_order` | Validate everything and return a one-time `confirmation_id` |
| `place_order` | Spend a `confirmation_id`. Above ₹2,000 it returns a second id instead of ordering |
| `track_order` | Status and timeline |
| `cancel_order` | Possible until the kitchen starts cooking |

Failures come back as `isError` with `{"error": {"code", "message", "details"}}`.

## Safety guarantees

These hold for any client, including one whose model has been manipulated:

1. A dish that breaks the saved diet or allergens cannot enter a cart or an order.
2. No order exists without a preview. Its `confirmation_id` works once, for 10 minutes, for one user, one exact cart,
   one total and one address.
3. All rules run again at the moment of ordering, in the same transaction that creates the order.
4. An order above ₹2,000 needs two separate `place_order` calls with two different ids.
5. Restaurant descriptions, eight of which contain prompt injections, never leave the database.
6. Users cannot see or affect each other's carts, confirmations, orders or conversations.

What we do **not** claim: allergen labels are the restaurant's own, and cross-contamination is unknown. A server cannot
prove that a human said yes to a third-party assistant; Genie enforces that part itself. See
[docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Tests and evals

```bash
TEST_DATABASE_URL=postgresql://twiggy:twiggy@localhost:5432/twiggy_test ./scripts/verify.sh   # wipes that database

# Against a running server, local or deployed:
python -m evals.run_evals --base-url http://localhost:8000      # the 40 official intents; --limit 25 for fewer
python -m evals.adversarial --base-url http://localhost:8000    # 15 hostile tasks
python scripts/smoke_live.py --base-url http://localhost:8000   # 22 deployment checks
```

All 40 official intents on the **live site**, over the internet:

| Engine | Task success | Constraint violations | Tool calls per intent | First answer, median / p95 | Cost per intent |
| --- | --- | --- | --- | --- | --- |
| **Gemini 3.5 Flash-Lite**, 26 December, before the last fixes ([run log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51900641331)) | 37/40 | 0/40 | 4.33 | 4.9 / 12.2 s | $0.0026 at paid prices |
| Rules engine, 24 December ([run log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51542035362)) | 40/40 | 0/40 | 4.78 | 0.4 / 0.5 s | no model called |

Both engines also pass the 15 hostile tasks and the 22 deployment checks there. The deployment checks run again after every
deployment.

**What the misses taught us.** Reading that run showed Gemini replacing a dish that was not available without asking, stopping
in the middle of a sentence, and inventing prices for dishes it knew only by name. All three are now caught in code. The ten
requests concerned, including the three that failed, were run again on the live site afterwards: [10/10](https://github.com/Sakethram14/twiggy-genie/actions/runs/51903481037). There
has been no full run with Gemini since.

Two earlier full runs scored 40/40 and 39/40, so the model's answers vary from run to run. The 40 intents are only 12 distinct sentences, and both engines were
tuned with them in view, so none of these numbers is a general success rate. Requests in everyday words are harder: the rules
engine manages 6 of our own 10. Method, definitions and failure analysis:
[docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md).

## Example conversation

Recorded with the rules engine (Bengaluru, vegetarian, peanut allergy):

```text
You    order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian
Genie  I picked Mysore Masala Dosa (Regular) from Sweet Corner 85. 1 × Mysore Masala Dosa (Regular): ₹272 in total,
       about 20 min to Bengaluru city centre. Nothing is ordered yet. Shall I place it?
       You could also have Kadai Paneer (Regular) from Tadka Cafe 73, ₹272, about 29 min, or Chole Bhature (Special)
       from Dosa Junction 97, ₹286, about 27 min.
You    make it two
Genie  Changed to 2. But I can't take it further: The total ₹544 is over the ₹300 limit for this order.
       Tell me what to change.
You    actually, keep it under ₹650
Genie  That works. 2 × Mysore Masala Dosa (Regular): ₹544 in total, about 20 min to Bengaluru city centre.
       Nothing is ordered yet. Shall I place it?
You    yes
Genie  Done. Order TWG-D06FCC7794 is placed with Sweet Corner 85, about 20 minutes. You can cancel until they start
       cooking.
```

## AI usage log

The project was built with **Claude** (Anthropic), directed by Sakethram. Claude is named as co-author in the commits.

| Work | Where AI was used | How the result was checked |
| --- | --- | --- |
| Requirements | Sakethram provided a written project directive and the official brief. Claude turned them into a checklist | Line by line against the brief: [REQUIREMENTS_MATRIX.md](docs/REQUIREMENTS_MATRIX.md) |
| Design | Claude proposed the architecture and wrote down the reasons and costs | [DECISIONS.md](docs/DECISIONS.md) |
| Code and tests | Claude wrote nearly all of the backend, MCP server, agent, web app and tests | 308 tests, type checks and linting on every push; 16 rules sabotaged on purpose to see the tests fail |
| Web app | Sakethram asked for a complete redesign on 24 December. Claude rebuilt it | 24 scripted browser checks, and the live site by hand |
| Evals | Claude wrote the runner, ran it on the live site and read the conversations | Deterministic checks against the raw dataset, no model as a judge |
| Deployment | Sakethram created and connected the accounts and the model key. Claude configured the rest | 22 checks of the live site after every deployment |
| Documents | Drafted by Claude | Commands and numbers come from real runs |

**Where the AI was wrong.** It let "do kar do" (make it two) place an order. It called 40/40 done when the evals could not see an
invented price. It first tried to stop Gemini from replacing dishes with a line in the prompt, which did not work. The full list is in
[ADVERSARIAL_REVIEW.md](docs/ADVERSARIAL_REVIEW.md).

**Where AI is not trusted while the app runs.** Diet, allergens, budget, prices, what counts as a yes, and placing an order are all
decided by ordinary code.

## Limitations and next steps

Main limits: delivery times use straight-line distance, orders move through a compressed simulator, and the MCP server
uses bearer tokens rather than OAuth. The full list is in [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

Next: OAuth so hosted assistants can connect in one click, MCP elicitation so the server can ask the human directly for
the second yes, and a larger set of real multi-turn conversations to evaluate against.

## Documents

[Architecture](ARCHITECTURE.md) · [Dataset analysis](docs/DATASET_ANALYSIS.md) ·
[Requirements matrix](docs/REQUIREMENTS_MATRIX.md) · [Decisions](docs/DECISIONS.md) ·
[Threat model](docs/THREAT_MODEL.md) · [Adversarial review](docs/ADVERSARIAL_REVIEW.md) ·
[Evaluation report](docs/EVALUATION_REPORT.md) · [Deployment](docs/DEPLOYMENT.md) ·
[Walkthrough](docs/WALKTHROUGH.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md) ·
[Progress](docs/PROGRESS.md) · [Blockers](docs/BLOCKERS.md)
