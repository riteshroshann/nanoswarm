# shop
The till of a small grocery shop.

## catalog
Holds the price list: apple 1.20, bread 2.50, milk 1.80, rice 4.00. Other modules look up the price of a product by its name.
interface: price(product) returns the price in cents as an int
demo: print the price of bread in cents
expect: 250

## inventory
Holds how many of each product are on the shelf: apple 10, bread 4, milk 0, rice 25. Other modules ask how many of a product are left and take a number of them off the shelf.
interface: left(product) returns how many are left; take(product, quantity) takes them off the shelf
demo: take 3 apples off the shelf, then print how many apples are left
expect: 7

## pricing (uses catalog)
Adds up what a basket costs before any discount. A basket is a dict from product name to quantity.
interface: subtotal(basket) returns the cost in cents as an int
demo: print the subtotal in cents of 3 apples and 2 breads
expect: 860

## offers (uses pricing)
Works out how much money to take off a basket: ten percent of its subtotal when the quantities in it add up to five or more, otherwise nothing.
interface: discount(basket) returns the money to take off in cents as an int
demo: print the discount in cents on 3 apples and 2 breads
expect: 86

## taxes (uses pricing, offers)
Works out the tax on a basket: five percent of what is left of the subtotal after the discount, rounded down to a whole cent.
interface: tax(basket) returns the tax in cents as an int
demo: print the tax in cents on 3 apples and 2 breads
expect: 38

## checkout (uses pricing, offers, taxes, inventory)
Sells a basket: takes everything in it off the shelf and gives back the amount to pay, which is the subtotal minus the discount plus the tax. If any product is short, it sells nothing and gives back 0.
interface: checkout(basket) returns the amount to pay in cents as an int
demo: sell 3 apples and 2 breads, then print the amount paid in cents and the number of apples left on the shelf, separated by a space
expect: 812 7

## receipts (uses catalog, checkout)
Sells a basket and writes its receipt as text: one line for each product with its name, quantity and cost, then one line with the amount paid.
interface: receipt(basket) returns the text, its lines joined by newlines
demo: print how many lines the receipt for 3 apples and 2 breads has
expect: 3

## loyalty (uses checkout)
Keeps the points of each customer. When a customer buys a basket, it is sold and the customer earns one point for every full 1.00 paid.
interface: buy(customer, basket) sells the basket and adds the points; points(customer) returns the points so far
demo: ada buys 3 apples and 2 breads; print the points she has
expect: 8
