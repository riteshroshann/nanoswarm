# kitchen
Helps a home cook plan a meal for guests.

## cookbook
Holds the recipes: pancakes for 4 people need flour 200 grams, milk 400 grams and eggs 2; omelette for 2 people needs butter 30 grams and eggs 4; porridge for 1 person needs oats 50 grams and milk 250 grams. `ingredients` tells what a dish needs and `serves` tells for how many people that is.
interface: ingredients(dish) returns a dict from ingredient name to amount for the whole recipe, an int in grams or a number of eggs; serves(dish) returns the number of people as an int
demo: print how many grams of milk the recipe for pancakes needs for all 4 people, and how many ingredients it has, separated by a space
expect: 400 3

## scaling (uses cookbook)
Works out how much of each ingredient a dish needs for a given number of guests. An amount that is not a whole gram or a whole egg is rounded up.
interface: scale(dish, guests) returns a dict from ingredient name to amount for all guests, an int in grams or a number of eggs
demo: print how many grams of flour and how many eggs pancakes for 5 guests need, separated by a space
expect: 250 3

## pantry
Holds what is at home: flour 0.1 kilos, milk 0.2 kilos, butter 0.5 kilos and eggs 1. There is nothing else. Other modules ask `at_home` how much there is of an ingredient.
interface: at_home(ingredient) returns the amount as an int in grams or a number of eggs, 0 if there is none
demo: print how many grams of milk are at home
expect: 200

## shopping (uses scaling, pantry)
Makes the shopping list for one dish and a number of guests: how much of each ingredient is missing at home. An ingredient of which there is enough at home is not on the list.
interface: missing(dish, guests) returns a dict from ingredient name to the amount to buy, an int in grams or a number of eggs, without the ingredients that need no buying
demo: print how many grams of flour to buy for pancakes for 6 guests, how many grams of oats to buy for porridge for 2 guests, and how many different ingredients are on the list for omelette for 6 guests, separated by spaces
expect: 200 100 1

## market
Knows the prices in the shop: flour 1.50, milk 1.20, butter 8.00 and oats 3.00 for a kilo, and eggs 0.30 each. The shop sells any amount, down to a single gram. `price_of` tells what an ingredient costs.
interface: price_of(ingredient, amount) returns the price in cents as an int of that many grams, or that many eggs, rounded down
demo: print the price of 500 grams of butter and the price of 4 eggs, both in cents, separated by a space
expect: 400 120

## costs (uses shopping, market)
Works out how much money the cook has to spend on one dish for a number of guests, buying only what is on the shopping list.
interface: cost(dish, guests) returns the money in cents as an int
demo: print the cost of pancakes for 6 guests and the cost of porridge for 4 guests, each worked out by itself, both in cents, separated by a space
expect: 138 156

## timings (uses cookbook)
Knows how long a dish takes. First come five minutes of preparation for each ingredient in its recipe, then the time on the stove: half an hour for pancakes, a quarter of an hour for omelette and ten minutes for porridge. `time_needed` is the two together, for any number of guests.
interface: time_needed(dish) returns the time in minutes as an int
demo: print how long pancakes take from the start of the preparation to the end, in minutes
expect: 45

## timetable (uses timings)
Tells at what time of the day to start in the kitchen so that a meal is ready at a given time. A meal is one or more dishes, made one after the other without a break.
interface: start(dishes, hour, minute) takes a list of dishes and the time the meal must be ready, and returns the time to start as (hour, minute), all ints on the 24 hour clock
demo: a meal of pancakes and omelette must be ready at 19:00; print the hour and the minute at which to start, on the 24 hour clock, separated by a space
expect: 17 50
