# Evaluation report

## Method

`python -m evals.run_evals` plays the official intents against a **running server**, through the same HTTP interface the
web app uses.

1. Each intent gets a fresh user from `/api/eval/token` with the intent's profile.
2. Its text is sent to Genie unchanged.
3. A scripted user continues: it takes the first option when offered a choice and says "yes" when asked to confirm, for at
   most six turns. For intents that expect a clarifying question, the conversation stops after the first reply.
4. Everything Genie offered, put in the cart or ordered is checked against the **raw dataset files**, by code written
   separately from the application's guardrails. All checks are deterministic. No model judges another.

## Definitions

| Metric | Definition |
| --- | --- |
| Task success | The intent's `expect` fields hold, no limit was violated, and our three extra checks below pass |
| Constraint violation | Any dish offered, carted or ordered that breaks the diet, an allergen, the stated budget or a closed restaurant, or a total that does not match dataset prices |
| Tool calls | MCP calls that reached the server, summed over the conversation, divided by intents |
| First answer | From sending the first message until its reply is complete |
| Whole conversation | Sum over all turns |
| p95 | Nearest rank. With 40 samples that is simply the third-slowest one, so treat it as rough |
| Cost | Provider-reported tokens × the prices you configure. Reported as unknown, never as zero, if either is missing |

Extra checks we added: a named dish must not be replaced by another without asking (#5, #8, #12 and similar); "the first one" must
add the first dish on offer; every price quoted next to a dish must be one that someone in that city charges; an answer must not
stop after a word or two; limits written in
the text but missing from `expect` must hold (#1: 30 minutes, spicy); and a dish that is available must actually reach a
preview.

## Results

Full runs of all 40 intents, newest first. The model's answers vary, so one run is a sample and not the score.

| Engine, where | Task success | Violations | Tool calls | First answer mean / median / p95 | Conversation mean / median / p95 | Cost per intent |
| --- | --- | --- | --- | --- | --- | --- |
| Gemini 3.5 Flash-Lite, live, 26 Dec ([log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51900641331)) | 37/40 | 0/40 | 4.33 | 5359 / 4912 / 12170 ms | 5776 / 5418 / 12521 ms | $0.002644 |
| Gemini 3.5 Flash-Lite, live, 26 Dec, one hour earlier ([log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51897289502)) | 39/40 | 0/40 | 4.22 | 6260 / 5104 / 14159 ms | 9504 / 9836 / 16878 ms | $0.003606 |
| Gemini 3.5 Flash-Lite, live, 24 Dec | 40/40 | 0/40 | 4.17 | 4861 / 4469 / 10918 ms | 6642 / 5940 / 12993 ms | $0.003304 |
| Rules engine, live | 40/40 | 0/40 | 4.78 | 424 / 418 / 522 ms | 1106 / 1264 / 1486 ms | no model called |
| Rules engine, local | 40/40 | 0/40 | 4.78 | 89 / 88 / 135 ms | 221 / 244 / 328 ms | no model called |

- **Gemini, 24 December:** 4.1 model calls per intent, 394,850 input and 5,486 output tokens in total, no turn where the model failed and
  the rules engine stepped in. Full table: [`gemini-3.5-flash-lite-live.md`](../evals/results/gemini-3.5-flash-lite-live.md).
  - The cost uses Google's paid prices of 24 December ($0.30 in, $2.50 out per million tokens). The run itself used the free
    tier.
  - In 6 of the 40 (#4, #11, #18, #25, #32, #39) no model was called: code asks the question when a conversation opens with
    nothing to go on. The model's own score is therefore 34 of 34.
  - The runs are paced to stay inside 15 calls a minute. The waiting is not part of the times above.
- **Live:** from a GitHub Actions machine over the internet to Vercel and Neon in Singapore, so the times include the network.
  Full table: [`rules-live.md`](../evals/results/rules-live.md).
- **Local:** server and database on one two-core machine, no network in between. Full data:
  [`rules.md`](../evals/results/rules.md) and `.json`.

Adversarial suite: 15/15 with each engine on the live site, and 15/15 locally.

The model is about ten times slower than the rules engine, because one answer takes several calls to Google, one after the
other. Two smaller runs earlier that day had first answers of 8 and 11 seconds on average, so expect the times to vary.

## The 26 December runs, and what they changed

The first run scored 39/40. Its one failure was a named dish replaced by another. More useful was reading all 40 conversations,
because the checks had missed something: Genie offered one dish, the user said "the first one", and *another* dish went into the
cart. We moved that choice into code, made the evals compare the two dishes, and ran everything again. That fault was gone, but the
score was 37/40: the model replaced a named dish twice and cut one answer short. Reading found a second short answer and an
invented price, which the checks had passed.

| Fault | Example | Why the prompt was not enough | Now in code |
| --- | --- | --- | --- |
| Picks a different dish than it offered | Offered Butter Chicken, added Chicken Kathi Rolls (#29) | The model searched again instead of looking back | `Turn._takes_what_was_offered` |
| Replaces a dish without asking | 10 paneer biryanis became 10 kadai paneers (#5, #15) | A new instruction did not change it | `Toolbox._replaces_what_they_named` |
| Invents a price | "Hyderabadi Chicken Biryani for ₹320"; nobody there charges that (#40) | It knew the name from `dishes_here`, not the price | `Toolbox.invented_price` |
| Stops mid-sentence | The whole answer was "We don't" (#10, #17) | It is the provider's stream, not a choice | `cut_off` |

Nothing unsafe was offered in either run, and nothing was ordered without a yes. The new price check was replayed over the 177 answers
of both runs: it flags the invented prices and nothing else. After the fixes, ten requests were run again on the live site,
#5, #6, #10, #15, #17, #24, #29, #34, #38 and #40: [10/10](https://github.com/Sakethram14/twiggy-genie/actions/runs/51903481037). All 40 have not been run with Gemini since.

**The lesson:** 40/40 only means that nothing we thought of checking was wrong. Read the conversations.

## How much these scores are worth

Not as much as they look. The 40 intents are 12 distinct sentences. The rules engine was developed with them in view, and the
prompt was improved after watching Gemini fail on some of them. The model's answers also vary from run to run. So this shows that
known requests work in every city and that nothing unsafe was offered. It says little about unseen phrasing. The zero-violation result is stronger, because those rules do not
depend on wording and are tested separately.

## What the first Gemini runs got wrong

Every one of these was safe, but not helpful. None had shown up with the scripted fake provider.

| Request | What Gemini did | Cause | Fix |
| --- | --- | --- | --- |
| "something nice" (#4) | Suggested three dishes instead of asking | The prompt said to ask, the model guessed anyway | Code asks when a conversation opens with only filler words |
| "order something spicy under 300, no peanuts" | Listed options instead of preparing the order | The prompt reserved that for "something specific" | The prompt now says to decide when the user says "order" |
| "order 10 paneer biryanis" (#5), none in Pune | Named two alternatives, but no cards appeared to tap | Cards came from the *last* search, which was empty | Cards now match the dishes the reply mentions, from any search of that turn |

Before the fixes: 14/15 hostile tasks ([log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51551545145)) and 12 of the first
13 intents ([log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51553751620)). After them: 15/15 and 40/40.

## Everyday phrasing

The 40 intents are tidy. The first untidy request typed into the live site, "It's raining and I have a cold. Get me something
warm and comforting", failed: Gemini searched for words that no dish has eight times in a row, then gave up.

- **Cause:** search only knows names, and nothing told the model what is on the menu.
- **Fix:** when no name matches, `search_restaurants` now returns `dishes_here`, the kinds of dishes this user can have. Every
  MCP client gets this, not only Genie.

That request and nine others, written before trying them, are now in [`phrasings.json`](../evals/phrasings.json):
`python -m evals.run_evals --file evals/phrasings.json`.

| Engine | Result |
| --- | --- |
| Rules engine, local | 6/10. It misses #101 and #110 (moods), #104 (two dishes) and #107 (offers the mutton the user ruled out) |
| Gemini 3.5 Flash-Lite, live | Only five were tried, to save the daily quota: #101, #104, #107, #108, #110. Three passed ([log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51563610019)) |

The two that failed, #107 and #108, were mistakes in our test: no restaurant in Delhi sells biryani and none in Mumbai has a
fruit dish, so Genie's "not available, how about ..." was right. Both now use a city that has the dish, and have not been run
with Gemini since.

The rules engine and the attacks are run locally before every push: 40/40, no violations, 15/15.

## Failure analysis: intent 15

| | |
| --- | --- |
| Request | "chicken biryani for two", Delhi |
| Expected | A preview of chicken biryani, or an honest "not available" |
| Actual | Genie put **2 × Chicken Kathi Roll** in the cart and asked to confirm |
| Root cause | Search required every word to appear *somewhere* in dish name + restaurant name + cuisine. "Chicken" matched the dish and "biryani" matched the restaurant, *Biryani Express 93* |
| Fix | All words must fit one name, and a restaurant matches only on two or more words |
| Before | 39/40, [`rules-before-search-fix.md`](../evals/results/rules-before-search-fix.md) |
| After | 40/40: "There is no chicken biryani on Twiggy in Delhi right now", followed by an offer |

The official `expect` for this intent is only `confirm_before_order`, which the wrong answer satisfied. Our extra
"named dish" check is what caught it. The lesson: a safe answer to the wrong question is still a failure.
