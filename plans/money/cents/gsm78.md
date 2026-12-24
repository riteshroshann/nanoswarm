# gsm78

Vincent can buy flowers in packages of 3 for $2.50 or in packages of 2 for $1. How much money does he save by buying 18 flowers at the better price?

## prices
Holds the amounts of money that the problem states, in this order: $2.50, $1. Its only function for other modules is `amounts()`, which returns them as a list.
demo: print the first amount in cents
expect: 250

## answer (uses prices)
Works out the answer to the problem from the amounts in `prices`. Its only function is `answer()`, which returns it.
demo: print the answer in cents
expect: 600
