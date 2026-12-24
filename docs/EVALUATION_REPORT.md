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

Extra checks we added: a named dish must not be silently replaced by another (#5, #8, #12 and similar); limits written in
the text but missing from `expect` must hold (#1: 30 minutes, spicy); and a dish that is available must actually reach a
preview.

## Results

Rules engine, 24 December 2026.

| Where | Task success | Violations | Tool calls | First answer mean / median / p95 | Conversation mean / median / p95 | Cost |
| --- | --- | --- | --- | --- | --- | --- |
| Live site | 40/40 | 0/40 | 4.78 | 424 / 418 / 522 ms | 1106 / 1264 / 1486 ms | no model called |
| Local | 40/40 | 0/40 | 4.78 | 89 / 88 / 135 ms | 221 / 244 / 328 ms | no model called |

- **Live:** from a GitHub Actions machine over the internet to Vercel and Neon in Singapore, so the times include the network.
  Full table: [`rules-live.md`](../evals/results/rules-live.md).
- **Local:** server and database on one two-core machine, no network in between. Full data:
  [`rules.md`](../evals/results/rules.md) and `.json`.

Adversarial suite: 15/15 in both places.

**Language model: not yet measured.** No provider key was available while this was built. The model loop has been tested
only against a scripted fake provider. To measure it, set the `LLM_*` values and prices, then run the same command. The
results file will be named after the model. Look at "turns where the model failed": if it is not zero, part of the score
belongs to the rules engine.

## How much 40/40 is worth

Not as much as it looks. The 40 intents are 12 distinct sentences, and the rules engine was developed with them in view.
It shows that known requests work in every city and that nothing unsafe was offered. It says little about unseen
phrasing, which is what the language model is for. The zero-violation result is stronger, because those rules do not
depend on wording and are tested separately.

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
