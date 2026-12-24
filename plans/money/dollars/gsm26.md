# gsm26

Mishka bought 3 pairs of shorts, 3 pairs of pants, and 3 pairs of shoes. One pair of shorts costs $16.50. One pair of pants costs $22.50 and one pair of shoes costs $42. How many dollars did Mishka spend on all the clothing items?

## prices
Holds the amounts of money that the problem states, in this order: $16.50, $22.50, $42. Its only function for other modules is `amounts()`, which returns them as a list.
demo: print the first amount in dollars
expect: 16.5

## answer (uses prices)
Works out the answer to the problem from the amounts in `prices`. Its only function is `answer()`, which returns it.
demo: print the answer in dollars
expect: 243
