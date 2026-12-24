# shop
The till of a small grocery shop.

## catalog
Holds the price list: apple 1.20, bread 2.50, milk 1.80, rice 4.00. Other modules look up the price of a product by its name.
interface: `catalog.py` has `price(name: str) -> int`, the unit price in whole cents (apple 120, bread 250, milk 180, rice 400); raises `KeyError` for an unknown name; import with `from catalog import price`.
demo: print the price of bread in cents
expect: 250

## inventory
Holds how many of each product are on the shelf: apple 10, bread 4, milk 0, rice 25. Other modules ask how many of a product are left and take a number of them off the shelf.
interface: `inventory.py` has `stock(name: str) -> int`, the units left on the shelf (0 for an unknown name), and `take(name: str, quantity: int) -> None`, which removes that many units from the shared module-level stock and raises `ValueError`, changing nothing, if fewer are left; starts at apple 10, bread 4, milk 0, rice 25; import with `from inventory import stock, take`.
demo: take 3 apples off the shelf, then print how many apples are left
expect: 7

## pricing (uses catalog)
Adds up what a basket costs before any discount. A basket is a dict from product name to quantity.
interface: `pricing.py` has `subtotal(basket: dict[str, int]) -> int`, the cost in whole cents before discount and tax, where basket maps product name to quantity; 0 for an empty basket; raises `KeyError` for an unknown name; does not change the basket; import with `from pricing import subtotal`.
demo: print the subtotal in cents of 3 apples and 2 breads
expect: 860

## offers (uses pricing)
Works out how much money to take off a basket: ten percent of its subtotal when the quantities in it add up to five or more, otherwise nothing.
interface: `offers.py` has `discount(basket: dict[str, int]) -> int`, the amount to take off as a non-negative number of whole cents: `subtotal(basket) * 10 // 100` (rounded down) if the quantities sum to 5 or more, else 0; import with `from offers import discount`.
demo: print the discount in cents on 3 apples and 2 breads
expect: 86

## taxes (uses pricing, offers)
Works out the tax on a basket: five percent of what is left of the subtotal after the discount, rounded down to a whole cent.
interface: `taxes.py` has `tax(basket: dict[str, int]) -> int`, the tax in whole cents: `(subtotal(basket) - discount(basket)) * 5 // 100` (rounded down); the result is to be added to the discounted subtotal; import with `from taxes import tax`.
demo: print the tax in cents on 3 apples and 2 breads
expect: 38

## checkout (uses pricing, offers, taxes, inventory)
Sells a basket: takes everything in it off the shelf and gives back the amount to pay, which is the subtotal minus the discount plus the tax. If any product is short, it sells nothing and gives back 0.
interface: `checkout.py` has `checkout(basket: dict[str, int]) -> int`, which takes every product in the basket off the inventory shelf and returns the amount paid in whole cents (subtotal - discount + tax); if any product is short it takes nothing and returns 0; each call is a real sale, so call it exactly once per sale and do not call `take` yourself; import with `from checkout import checkout`.
demo: sell 3 apples and 2 breads, then print the amount paid in cents and the number of apples left on the shelf, separated by a space
expect: 812 7

## receipts (uses catalog, checkout)
Sells a basket and writes its receipt as text: one line for each product with its name, quantity and cost, then one line with the amount paid.
interface: `receipts.py` has `receipt(basket: dict[str, int]) -> str`, which itself sells the basket by calling `checkout` once (so callers must not also call it) and returns lines joined by `"\n"` with no trailing newline: one `"{name} {quantity} {cost}"` line per product in basket order, cost being unit price times quantity in whole cents, then a last line `"total {paid}"` in whole cents; if the sale fails the product lines are still written and the last line is `"total 0"`; import with `from receipts import receipt`.
demo: print how many lines the receipt for 3 apples and 2 breads has
expect: 3

## loyalty (uses checkout)
Keeps the points of each customer. When a customer buys a basket, it is sold and the customer earns one point for every full 1.00 paid.
interface: `loyalty.py` has `buy(customer: str, basket: dict[str, int]) -> int`, which itself sells the basket by calling `checkout` once (so callers must not also call it), adds `paid // 100` points to the customer and returns the amount paid in whole cents (0 and no points if the sale fails), and `points(customer: str) -> int`, the customer's total points (0 for an unknown customer), kept in module-level memory; import with `from loyalty import buy, points`.
demo: ada buys 3 apples and 2 breads; print the points she has
expect: 8
