```python
# cookbook.py
RECIPES = {
    "pancakes": (4, {"flour": 200, "milk": 400, "eggs": 2}),
    "omelette": (2, {"butter": 30, "eggs": 4}),
    "porridge": (1, {"oats": 50, "milk": 250}),
}


def ingredients(dish):
    return RECIPES[dish][1]


def serves(dish):
    return RECIPES[dish][0]
```

```python
# demo_cookbook.py
import cookbook

needed = cookbook.ingredients("pancakes")
print(needed["milk"], len(needed))
```

```python
# scaling.py
import math

import cookbook


def scale(dish, guests):
    people = cookbook.serves(dish)
    return {name: math.ceil(amount * guests / people) for name, amount in cookbook.ingredients(dish).items()}
```

```python
# demo_scaling.py
import scaling

needed = scaling.scale("pancakes", 5)
print(needed["flour"], needed["eggs"])
```

```python
# pantry.py
SHELVES = {"flour": 100, "milk": 200, "butter": 500, "eggs": 1}


def at_home(ingredient):
    return SHELVES.get(ingredient, 0)
```

```python
# demo_pantry.py
import pantry

print(pantry.at_home("milk"))
```

```python
# shopping.py
import pantry
import scaling


def missing(dish, guests):
    to_buy = {}
    for name, amount in scaling.scale(dish, guests).items():
        if amount > pantry.at_home(name):
            to_buy[name] = amount - pantry.at_home(name)
    return to_buy
```

```python
# demo_shopping.py
import shopping

flour = shopping.missing("pancakes", 6)["flour"]
oats = shopping.missing("porridge", 2)["oats"]
print(flour, oats, len(shopping.missing("omelette", 6)))
```

```python
# market.py
PER_KILO = {"flour": 150, "milk": 120, "butter": 800, "oats": 300}
PER_EGG = 30


def price_of(ingredient, amount):
    if ingredient == "eggs":
        return PER_EGG * amount
    return PER_KILO[ingredient] * amount // 1000
```

```python
# demo_market.py
import market

print(market.price_of("butter", 500), market.price_of("eggs", 4))
```

```python
# costs.py
import market
import shopping


def cost(dish, guests):
    return sum(market.price_of(name, amount) for name, amount in shopping.missing(dish, guests).items())
```

```python
# demo_costs.py
import costs

print(costs.cost("pancakes", 6), costs.cost("porridge", 4))
```

```python
# timings.py
import cookbook

STOVE = {"pancakes": 30, "omelette": 15, "porridge": 10}


def time_needed(dish):
    return 5 * len(cookbook.ingredients(dish)) + STOVE[dish]
```

```python
# demo_timings.py
import timings

print(timings.time_needed("pancakes"))
```

```python
# timetable.py
import timings


def start(dishes, hour, minute):
    return divmod(hour * 60 + minute - sum(timings.time_needed(dish) for dish in dishes), 60)
```

```python
# demo_timetable.py
import timetable

print(*timetable.start(["pancakes", "omelette"], 19, 0))
```
