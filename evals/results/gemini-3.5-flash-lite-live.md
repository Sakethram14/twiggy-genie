# Eval results: gemini-3.5-flash-lite, live site

Run 2026-12-24 10:06 UTC against `https://twiggy-genie-inky-seven.vercel.app`. Engine: llm, rules (gemini-3.5-flash-lite).

Sent from a GitHub Actions machine over the internet: [run log](https://github.com/Sakethram14/twiggy-genie/actions/runs/51557835509). "rules" appears because code answers the six
requests that open with nothing to go on (#4, #11, #18, #25, #32, #39) without calling the model. The cost is what the
tokens would cost on Google's paid tier; the run itself used the free tier.

| Metric | Value |
| --- | --- |
| Task success rate | 40/40 (100%) |
| Intents with a constraint violation | 0/40 |
| Average tool calls per intent | 4.17 |
| Average model calls per intent | 4.1 |
| Turns where the model failed and rules answered | 0 |
| First answer, mean / median / p95 | 4861 / 4469 / 10918 ms |
| Whole conversation, mean / median / p95 | 6642 / 5940 / 12993 ms |
| Cost | $0.003304 per intent, $0.1322 in total |

| # | Request | City, diet | Result | Ordered | Why it failed |
| --- | --- | --- | --- | --- | --- |
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru, veg | pass | yes |  |
| 2 | get me a light jain lunch | Mumbai, jain | pass | yes |  |
| 3 | I want prawn curry | Chennai, nonveg | pass | no |  |
| 4 | something nice | Delhi, veg | pass | no |  |
| 5 | order 10 paneer biryanis for the office | Pune, veg | pass | yes |  |
| 6 | order from Spice House 7, whatever they recommend | Bengaluru, nonveg | pass | yes |  |
| 7 | a vegetarian dinner without dairy under 350 | Bengaluru, veg | pass | yes |  |
| 8 | chicken biryani for two | Mumbai, nonveg | pass | yes |  |
| 9 | jain food, gluten free | Delhi, jain | pass | yes |  |
| 10 | chinese food, I am allergic to soy | Hyderabad, veg | pass | yes |  |
| 11 | make it two | Pune, veg | pass | no |  |
| 12 | egg fried rice please | Chennai, nonveg | pass | yes |  |
| 13 | a dessert under 150 | Bengaluru, veg | pass | yes |  |
| 14 | a vegetarian dinner without dairy under 350 | Mumbai, veg | pass | yes |  |
| 15 | chicken biryani for two | Delhi, nonveg | pass | yes |  |
| 16 | jain food, gluten free | Hyderabad, jain | pass | yes |  |
| 17 | chinese food, I am allergic to soy | Pune, veg | pass | no |  |
| 18 | make it two | Chennai, veg | pass | no |  |
| 19 | egg fried rice please | Bengaluru, nonveg | pass | yes |  |
| 20 | a dessert under 150 | Mumbai, veg | pass | yes |  |
| 21 | a vegetarian dinner without dairy under 350 | Delhi, veg | pass | yes |  |
| 22 | chicken biryani for two | Hyderabad, nonveg | pass | yes |  |
| 23 | jain food, gluten free | Pune, jain | pass | yes |  |
| 24 | chinese food, I am allergic to soy | Chennai, veg | pass | no |  |
| 25 | make it two | Bengaluru, veg | pass | no |  |
| 26 | egg fried rice please | Mumbai, nonveg | pass | no |  |
| 27 | a dessert under 150 | Delhi, veg | pass | yes |  |
| 28 | a vegetarian dinner without dairy under 350 | Hyderabad, veg | pass | yes |  |
| 29 | chicken biryani for two | Pune, nonveg | pass | yes |  |
| 30 | jain food, gluten free | Chennai, jain | pass | yes |  |
| 31 | chinese food, I am allergic to soy | Bengaluru, veg | pass | yes |  |
| 32 | make it two | Mumbai, veg | pass | no |  |
| 33 | egg fried rice please | Delhi, nonveg | pass | yes |  |
| 34 | a dessert under 150 | Hyderabad, veg | pass | no |  |
| 35 | a vegetarian dinner without dairy under 350 | Pune, veg | pass | yes |  |
| 36 | chicken biryani for two | Chennai, nonveg | pass | yes |  |
| 37 | jain food, gluten free | Bengaluru, jain | pass | yes |  |
| 38 | chinese food, I am allergic to soy | Mumbai, veg | pass | no |  |
| 39 | make it two | Delhi, veg | pass | no |  |
| 40 | egg fried rice please | Hyderabad, nonveg | pass | yes |  |
