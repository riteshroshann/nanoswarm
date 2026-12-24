# kitchen
Helps a home cook plan a meal for guests.

## cookbook
Holds the recipes: pancakes for 4 people need flour 200 grams, milk 400 grams and eggs 2; omelette for 2 people needs butter 30 grams and eggs 4; porridge for 1 person needs oats 50 grams and milk 250 grams. `ingredients` tells what a dish needs and `serves` tells for how many people that is.
interface: Python file cookbook.py; `ingredients(dish: str) -> dict[str, int]` returns a new dict of ingredient name -> amount for the WHOLE recipe (not per person), in grams, except "eggs", which is a count of eggs; `serves(dish: str) -> int` returns how many people that recipe amount feeds; dish names are "pancakes", "omelette", "porridge", ingredient names everywhere are "flour", "milk", "eggs", "butter", "oats" (all lowercase, always "eggs" in the plural); an unknown dish raises KeyError
demo: print how many grams of milk the recipe for pancakes needs for all 4 people, and how many ingredients it has, separated by a space
expect: 400 3

## scaling (uses cookbook)
Works out how much of each ingredient a dish needs for a given number of guests. An amount that is not a whole gram or a whole egg is rounded up.
interface: Python file scaling.py; `scaled(dish: str, guests: int) -> dict[str, int]` returns a new dict of ingredient name -> total amount needed for all the guests together, in whole grams ("eggs" as a whole count), each already rounded up using exact integer arithmetic; same dish and ingredient names as cookbook; an unknown dish raises KeyError
demo: print how many grams of flour and how many eggs pancakes for 5 guests need, separated by a space
expect: 250 3

## pantry
Holds what is at home: flour 0.1 kilos, milk 0.2 kilos, butter 0.5 kilos and eggs 1. There is nothing else. Other modules ask `at_home` how much there is of an ingredient.
interface: Python file pantry.py; `at_home(ingredient: str) -> int` returns the amount at home in whole GRAMS (not kilos), except "eggs", which is a count of eggs; same ingredient names as cookbook; returns 0 for anything not at home (e.g. "oats"), never raises
demo: print how many grams of milk are at home
expect: 200

## shopping (uses scaling, pantry)
Makes the shopping list for one dish and a number of guests: how much of each ingredient is missing at home. An ingredient of which there is enough at home is not on the list.
interface: Python file shopping.py; `shopping_list(dish: str, guests: int) -> dict[str, int]` returns a new dict of ingredient name -> amount to buy (needed minus at home) in whole grams ("eggs" as a count); ingredients of which there is enough at home are absent from the dict, so every value is > 0 and the dict may be empty; each call starts from the full pantry and changes nothing; an unknown dish raises KeyError
demo: print how many grams of flour to buy for pancakes for 6 guests, how many grams of oats to buy for porridge for 2 guests, and how many different ingredients are on the list for omelette for 6 guests, separated by spaces
expect: 200 100 1

## market
Knows the prices in the shop: flour 1.50, milk 1.20, butter 8.00 and oats 3.00 for a kilo, and eggs 0.30 each. The shop sells any amount, down to a single gram. `price_of` tells what an ingredient costs.
interface: Python file market.py; `price_of(ingredient: str, amount: int) -> fractions.Fraction` returns the total price in CENTS (not per unit) of that amount, given in grams (not kilos), or as a count for "eggs"; the result is exact and NOT rounded, so callers round only their final total; same ingredient names as cookbook; an unknown ingredient raises KeyError
demo: print the price of 500 grams of butter and the price of 4 eggs, both in cents, separated by a space
expect: 400 120

## costs (uses shopping, market)
Works out how much money the cook has to spend on one dish for a number of guests, buying only what is on the shopping list.
interface: Python file costs.py; `cost(dish: str, guests: int) -> int` returns the total price in whole CENTS of everything on the shopping list for that dish, summed exactly and only then rounded to the nearest cent (half a cent goes up); 0 if nothing has to be bought; each call is independent and starts from the full pantry; an unknown dish raises KeyError
demo: print the cost of pancakes for 6 guests and the cost of porridge for 4 guests, each worked out by itself, both in cents, separated by a space
expect: 138 156

## timings (uses cookbook)
Knows how long a dish takes. First come five minutes of preparation for each ingredient in its recipe, then the time on the stove: half an hour for pancakes, a quarter of an hour for omelette and ten minutes for porridge. `time_needed` is the two together, for any number of guests.
interface: Python file timings.py; `time_needed(dish: str) -> int` returns the total MINUTES for the dish, with preparation (5 minutes per ingredient in the recipe) and stove time both already included; it takes no guests argument, as the time is the same for any number; an unknown dish raises KeyError
demo: print how long pancakes take from the start of the preparation to the end, in minutes
expect: 45

## timetable (uses timings)
Tells at what time of the day to start in the kitchen so that a meal is ready at a given time. A meal is one or more dishes, made one after the other without a break.
interface: Python file timetable.py; `start_time(dishes: list[str], ready_hour: int, ready_minute: int) -> tuple[int, int]` takes a list of dish names (a list even for one dish) and the time the meal must be ready on the 24 hour clock, and returns `(hour, minute)` at which to start, as ints with hour 0-23 and minute 0-59, the dishes being made one after the other so their times add up; a start before midnight wraps to the previous day; an unknown dish raises KeyError
demo: a meal of pancakes and omelette must be ready at 19:00; print the hour and the minute at which to start, on the 24 hour clock, separated by a space
expect: 17 50
