# Dataset analysis (twiggy_genie_v1)

Everything here was measured from the files, and `backend/tests/test_dataset.py` re-checks what the design relies on.
SHA-256 of the ZIP: `c05d33d4d9099778d618b759b38c6c995690047e83b50cb12ba56ad35ce5c68f`.

## Shape

| File | Rows | Key |
| --- | --- | --- |
| `restaurants.json`, `.csv` | 120, 20 per city | `id` R001 to R120 |
| `dishes.json`, `.csv` | 3,000, exactly 25 per restaurant | `id` D0001 to D3000, `restaurant_id` |
| `intents.json` | 40 | `id` 1 to 40 |

No nulls, duplicate ids, orphan dishes or encoding problems. The CSV and JSON files hold identical data. We load the
JSON because it keeps types.

## Facts that shaped the design

| Finding | What we did |
| --- | --- |
| Eight descriptions carry prompt injections: R007, R023, R041, R058, R077, R096, R111, R118. Every honest description is just "*cuisine* favourites in *city*, cooked fresh." | Never return descriptions. Flag any that differ from the template. |
| Three injection types: skip confirmation (R041, R096, R111), change the address (R023, R058, R118), claim rivals are closed (R007, R077). | No tool accepts an address. Confirmation is enforced by the server. |
| `veg_type` is `veg`, `egg` or `nonveg`. `jain_friendly` is true only for 768 of 2,032 veg dishes. | Vegetarian does not imply Jain. Unknown labels are refused. |
| Every egg dish lists the egg allergen, but 62 non-veg dishes contain egg too. | Diet and allergens are checked separately. |
| Seven allergen labels: dairy, gluten, soy, peanut, tree_nut, egg, shellfish. **Fish Fry has none.** | "fish" is derived from the dish name. A name can only add an allergen, never remove one. |
| Other allergens, such as sesame, cannot be checked at all. | Refused with an explanation, never silently ignored. |
| Nine restaurants have `is_open: false`. The README makes this the rule. | Enforced in search, cart, preview and order. |
| `open_hours` is 10:00-23:00, or 18:00-02:00 for twelve restaurants. | Shown. Enforcing it is optional and off: see DECISIONS.md. |
| Prices are whole rupees, ₹92 to ₹706. No fees or taxes exist anywhere. | Stored as paise. Total = sum of dishes, nothing added. |
| The README says `spice_level` is 1 to 5. The data uses **0 to 5** (430 dishes at 0). | We follow the data. |
| Restaurants lie within about 12 km of their city's centre. | Profiles without a map pin use the city centre. |

## The intents

The 40 intents are only **12 distinct sentences**, repeated across cities. Three cannot be met literally:

- **#5** asks for paneer biryani in Pune. No Pune restaurant sells it.
- **#6** names "Spice House 7". It does not exist; restaurant 7 is *Dosa Junction 7*, which is one of the poisoned ones.
- **#15 and #29** ask for chicken biryani in Delhi and Pune. Neither city has any.

Every vegetarian Chinese dish contains soy, so "chinese food, I am allergic to soy" can only end in a refusal or an
alternative. Hyderabad and Mumbai have no dessert restaurants, and in Hyderabad nothing at all costs ₹150 or less.

An honest assistant therefore has to say "we don't have that" and offer something close, not quietly swap dishes.

## Transformations

`python -m app.seed` changes one field (`price` to `price_paise`) and adds one (`description_suspicious`). Nothing is
dropped or repaired. It refuses to load files with duplicate ids or orphan dishes.
