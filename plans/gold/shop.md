```python
# catalog.py
PRICES = {"apple": 120, "bread": 250, "milk": 180, "rice": 400}


def price(product):
    return PRICES[product]
```

```python
# demo_catalog.py
import catalog

print(catalog.price("bread"))
```

```python
# inventory.py
SHELF = {"apple": 10, "bread": 4, "milk": 0, "rice": 25}


def left(product):
    return SHELF[product]


def take(product, quantity):
    SHELF[product] -= quantity
```

```python
# demo_inventory.py
import inventory

inventory.take("apple", 3)
print(inventory.left("apple"))
```

```python
# pricing.py
import catalog


def subtotal(basket):
    return sum(catalog.price(product) * quantity for product, quantity in basket.items())
```

```python
# demo_pricing.py
import pricing

print(pricing.subtotal({"apple": 3, "bread": 2}))
```

```python
# offers.py
import pricing


def discount(basket):
    return pricing.subtotal(basket) // 10 if sum(basket.values()) >= 5 else 0
```

```python
# demo_offers.py
import offers

print(offers.discount({"apple": 3, "bread": 2}))
```

```python
# taxes.py
import offers
import pricing


def tax(basket):
    return (pricing.subtotal(basket) - offers.discount(basket)) * 5 // 100
```

```python
# demo_taxes.py
import taxes

print(taxes.tax({"apple": 3, "bread": 2}))
```

```python
# checkout.py
import offers
import inventory
import pricing
import taxes


def checkout(basket):
    if any(inventory.left(product) < quantity for product, quantity in basket.items()):
        return 0
    for product, quantity in basket.items():
        inventory.take(product, quantity)
    return pricing.subtotal(basket) - offers.discount(basket) + taxes.tax(basket)
```

```python
# demo_checkout.py
import checkout
import inventory

print(checkout.checkout({"apple": 3, "bread": 2}), inventory.left("apple"))
```

```python
# receipts.py
import catalog
import checkout


def receipt(basket):
    lines = [f"{product} x{quantity} {catalog.price(product) * quantity}" for product, quantity in basket.items()]
    return "\n".join([*lines, f"paid {checkout.checkout(basket)}"])
```

```python
# demo_receipts.py
import receipts

print(len(receipts.receipt({"apple": 3, "bread": 2}).splitlines()))
```

```python
# loyalty.py
from collections import Counter

import checkout

POINTS = Counter()


def buy(customer, basket):
    POINTS[customer] += checkout.checkout(basket) // 100


def points(customer):
    return POINTS[customer]
```

```python
# demo_loyalty.py
import loyalty

loyalty.buy("ada", {"apple": 3, "bread": 2})
print(loyalty.points("ada"))
```
