"""Word lists for understand.py. Plain data, no logic."""


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


NUMBERS = {
    "one": 1,
    "two": 2,
    "couple": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "dozen": 12,
    # Hindi. "do" (2) is left out because it is also an English verb.
    "ek": 1,
    "teen": 3,
    "char": 4,
    "chaar": 4,
    "paanch": 5,
    "das": 10,
}

ORDINALS = {
    "first": 1,
    "1st": 1,
    "pehla": 1,
    "second": 2,
    "2nd": 2,
    "doosra": 2,
    "third": 3,
    "3rd": 3,
    "teesra": 3,
}

# A message is a yes only if every word is in YES or YES_FILLER and at least one is in YES.
# "Yes but make it two" contains other words, so it is not a yes.
YES = _words("yes yeah yep yup ok okay sure confirm confirmed proceed place ahead do haan han haa")
YES_FILLER = _words("""
    go and the my it this that order please pls now for me i ji kar karo kardo again sounds good great perfect
    thanks thank you fine theek hai with add
""")

CUISINES = {
    "south indian": "South Indian",
    "north indian": "North Indian",
    "punjabi": "North Indian",
    "chinese": "Chinese",
    "seafood": "Seafood",
    "street food": "Street Food",
    "dessert": "Desserts",
    "desserts": "Desserts",
    "sweet": "Desserts",
    "sweets": "Desserts",
    "meetha": "Desserts",
    "mithai": "Desserts",
    "healthy": "Healthy",
}

# Every word used in a dataset v1 dish name, singular (a test keeps this in step with the data).
# Size words such as "combo" are left out: they are not what makes a dish.
DISHES = _words("""
    aloo bhaji bhature bhel biryani bowl brownie butter chaat chettinad chicken chikki chilli chocolate chole
    coastal crab curry custard dabeli dal dosa dum egg fish fried fruit fry grilled gulab hakka hyderabadi idli
    jamun jeera josh kadai kathi khichdi kung lemon makhani manchurian masala medu millet mutton mysore noodle
    pani paneer pao paratha pav peanut prawn puri quinoa rasmalai rava rice rogan roll salad sambar schezwan
    sprout thali tikka upma vada veg
""")

# Words that say nothing about which dish is wanted.
NOISE = _words("""
    a about accha acha actually add allergic allergies allergy also am an and andar any anyone anything are
    around arrive arrives arriving as at aur badlo bas batao be below best bhi bhook book breakfast bring brunch
    budget but buy by can cancel cart chahiye cheap cheaper cheapest checkout come coming could crave craving de
    delete delicious deliver delivered delivery dena did different dikha dikhao dinner dish dishes do does down
    drop each eat eating else everyone family fancy fast faster fastest find first food foods for friend
    friendly friends from get gimme give go going good got grab great guests guys had hai hain has hatao have
    heavy hello her hey hi him home hoon hot house how hungry i if im in inr instead is it its jain jaldi just
    ka kam kar karo ke keep khana khane khao ki kind ko kuch lagi less let lets light like long love lunch main
    make manga mangao mangwao max may maybe me meal meals mein mild min mins minute minutes more mujhe my need
    new nice no not now of off office ok okay on one only option options or order ordered ordering other our out
    over party people perhaps person persons piece pieces place plate plates please pls popular portion portions
    price pure put quick quickly rated ready really recommend recommended remove replace restaurant restaurants
    right rs rupees se second see serving servings show snack snacks so some someone something spicier spicy
    starving status suggest surprise swap switch switched tak take tasty team teekha than thank thanks that the
    then there these they thing things third this those to today tonight too top track type under up us
    vegetarian very wala wali want wants was we what whatever where which who will with within would x yes you
    your yummy zyada
""")
