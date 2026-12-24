# shop
The till of a small grocery shop.

## catalog
Holds the price list: apple 1.20, bread 2.50, milk 1.80, rice 4.00. Other modules look up the price of a product by its name.
interface: `price_cents(name: str) -> int` in catalog.py returns the unit price in whole cents (apple 120, bread 250, milk 180, rice 400); raises KeyError for an unknown product; e.g. `from catalog import price_cents; price_cents("bread") == 250`
demo: print the price of bread in cents
expect: 250

## inventory
Holds how many of each product are on the shelf: apple 10, bread 4, milk 0, rice 25. Other modules ask how many of a product are left and take a number of them off the shelf.
interface: `stock_left(name: str) -> int` in inventory.py returns how many are on the shelf now (0 for an unknown product); `take(name: str, quantity: int) -> None` removes that many from the shelf, raising ValueError and changing nothing if fewer are left; the stock is module-level state shared by all importers, starting at apple 10, bread 4, milk 0, rice 25
demo: take 3 apples off the shelf, then print how many apples are left
expect: 7

## pricing (uses catalog)
Adds up what a basket costs before any discount. A basket is a dict from product name to quantity.
interface: `subtotal_cents(basket: dict[str, int]) -> int` in pricing.py takes a dict from product name to quantity and returns the cost before discount and tax in whole cents (0 for an empty basket); raises KeyError for an unknown product; does not change the basket
demo: print the subtotal in cents of 3 apples and 2 breads
expect: 860

## offers (uses pricing)
Works out how much money to take off a basket: ten percent of its subtotal when the quantities in it add up to five or more, otherwise nothing.
interface: `discount_cents(basket: dict[str, int]) -> int` in offers.py returns the amount to take off as a non-negative number of whole cents: `subtotal_cents(basket) * 10 // 100` (rounded down) when the quantities sum to 5 or more, otherwise 0; callers subtract it themselves
demo: print the discount in cents on 3 apples and 2 breads
expect: 86

## taxes (uses pricing, offers)
Works out the tax on a basket: five percent of what is left of the subtotal after the discount, rounded down to a whole cent.
interface: `tax_cents(basket: dict[str, int]) -> int` in taxes.py returns the tax in whole cents: `(subtotal - discount) * 5 // 100` (rounded down); it works out the subtotal and discount itself, so callers pass only the basket and add the result themselves
demo: print the tax in cents on 3 apples and 2 breads
expect: 38

## checkout (uses pricing, offers, taxes, inventory)
Sells a basket: takes everything in it off the shelf and gives back the amount to pay, which is the subtotal minus the discount plus the tax. If any product is short, it sells nothing and gives back 0.
interface: `sell(basket: dict[str, int]) -> int` in checkout.py takes every item off the inventory shelf and returns the amount paid in whole cents (subtotal - discount + tax); if any product is short it takes nothing and returns 0; each call is a real sale, so call it exactly once per purchase and do not call `inventory.take` yourself; does not change the basket
demo: sell 3 apples and 2 breads, then print the amount paid in cents and the number of apples left on the shelf, separated by a space
expect: 812 7

## receipts (uses catalog, checkout)
Sells a basket and writes its receipt as text: one line for each product with its name, quantity and cost, then one line with the amount paid.
interface: `sell_with_receipt(basket: dict[str, int]) -> str` in receipts.py calls `checkout.sell` once itself (so callers must not also sell the basket) and returns lines joined by "\n" with no trailing newline: one `"{name} {quantity} {cost}"` per product in basket order, where cost is unit price times quantity before discount, then `"total {paid}"`, with money formatted as units with two decimals such as `3.60`; if the sale fails it still returns all the lines, with `total 0.00`
demo: print how many lines the receipt for 3 apples and 2 breads has
expect: 3

## loyalty (uses checkout)
Keeps the points of each customer. When a customer buys a basket, it is sold and the customer earns one point for every full 1.00 paid.
interface: `buy(customer: str, basket: dict[str, int]) -> int` in loyalty.py calls `checkout.sell` once itself (so callers must not also sell the basket), adds `paid_cents // 100` points to the customer and returns the amount paid in whole cents (0 and no points if the sale fails); `points(customer: str) -> int` returns the customer's total points so far (0 for an unknown customer); points are module-level state
demo: ada buys 3 apples and 2 breads; print the points she has
expect: 8
