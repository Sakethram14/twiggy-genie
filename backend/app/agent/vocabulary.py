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
    # Hindi. "do" (2) is also an English verb, so numbers_to_digits() decides from the next word.
    "ek": 1,
    "teen": 3,
    "char": 4,
    "chaar": 4,
    "paanch": 5,
    "das": 10,
}

# For amounts said aloud: "two fifty", "three hundred", "dhai sau".
TENS = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "pachaas": 50,
}
HUNDREDS = {"dedh": 1.5, "dhai": 2.5}  # one and a half, two and a half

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
# "do" is in neither list: in Hinglish it means two, and "do kar do" is "make it two".
YES = _words("yes yeah yep yup ok okay sure confirm confirmed proceed place ahead haan han haa")
YES_FILLER = _words("""
    go and the my it this that order please pls now for me i ji karo again sounds good great perfect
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
    a about accha acha actually add again all allergic allergies allergy also am an and andar any anyone
    anything are around arrive arrives arriving as at aur awesome badlo bahut bas batao be below best better
    bhej bhejo bhi bhook book breakfast bring brunch budget but buy by can cancel cart chahiye change cheap
    cheaper cheapest checkout clear come coming cool cost could crave craving de delete delicious deliver
    delivered delivery dena did different dikha dikhao dinner dish dishes do does down drop each eat eating else
    everyone family fancy fast faster fastest find first food foods for friend friendly friends from get gimme
    give go going good got grab great guests guys haan had hai hain has hatao have heavy hello her hey hi him
    home hoon hot house how hungry i idea ideas if im in inr instead is it its jain jaldi just ka kahan kaise
    kam kar kardo karo ke keep khana khane khao khau khaun khaye ki kind ko kuch lagi less let lets light like
    long look looks love lovely lunch main make manga mangao mangwao many max may maybe me meal meals mein menu
    mera mere meri mild min mins minute minutes more much mujhe my need new nice no not now of off office ok
    okay on one only option options or order ordered ordering other our out over party people perfect perhaps
    person persons piece pieces place plate plates please pls popular portion portions price pure put quick
    quickly rated ready really recommend recommendation recommendations recommended regular remove replace
    restaurant restaurants right rs rupaye rupees same se second see serving servings should show snack snacks
    so some someone something sound sounds spicier spicy start starving status suggest suggestion suggestions
    surprise swap switch switched tak take tasty team teekha tell than thank thanks that the then there these
    they thing things third this those to today tonight too top total track type under up us usual vegetarian
    very wala wali want wants was we what whatever where which who will with within would x yes you your yummy
    zyada
""")
