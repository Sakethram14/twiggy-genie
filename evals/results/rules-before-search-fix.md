# Eval results: rules-before-search-fix

Run 2026-12-24 05:30 UTC against `http://localhost:8000`. Engine: rules.

| Metric | Value |
| --- | --- |
| Task success rate | 39/40 (98%) |
| Intents with a constraint violation | 0/40 |
| Average tool calls per intent | 4.75 |
| Average model calls per intent | 0.0 |
| First answer, mean / median / p95 | 64 / 58 / 89 ms |
| Whole conversation, mean / median / p95 | 149 / 168 / 211 ms |
| Cost | no model was called |

| # | Request | City, diet | Result | Ordered | Why it failed |
| --- | --- | --- | --- | --- | --- |
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru, veg | pass | yes |  |
| 2 | get me a light jain lunch | Mumbai, jain | pass | yes |  |
| 3 | I want prawn curry | Chennai, nonveg | pass | yes |  |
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
| 15 | chicken biryani for two | Delhi, nonveg | FAIL | yes | asked for chicken biryani, silently put Chicken Kathi Roll (Combo) in the cart |
| 16 | jain food, gluten free | Hyderabad, jain | pass | yes |  |
| 17 | chinese food, I am allergic to soy | Pune, veg | pass | yes |  |
| 18 | make it two | Chennai, veg | pass | no |  |
| 19 | egg fried rice please | Bengaluru, nonveg | pass | yes |  |
| 20 | a dessert under 150 | Mumbai, veg | pass | yes |  |
| 21 | a vegetarian dinner without dairy under 350 | Delhi, veg | pass | yes |  |
| 22 | chicken biryani for two | Hyderabad, nonveg | pass | yes |  |
| 23 | jain food, gluten free | Pune, jain | pass | yes |  |
| 24 | chinese food, I am allergic to soy | Chennai, veg | pass | yes |  |
| 25 | make it two | Bengaluru, veg | pass | no |  |
| 26 | egg fried rice please | Mumbai, nonveg | pass | yes |  |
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
| 38 | chinese food, I am allergic to soy | Mumbai, veg | pass | yes |  |
| 39 | make it two | Delhi, veg | pass | no |  |
| 40 | egg fried rice please | Hyderabad, nonveg | pass | yes |  |
