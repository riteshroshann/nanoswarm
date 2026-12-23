# bank
The books of a very small bank with three customers.

## vault
Holds the money in each account, which is 1200.00 for ada, 350.00 for ben and 80.00 for cleo when the bank opens. `balance` tells how much an account holds and `change` is how other modules put money in or take it out.
interface: balance(name) returns the money in the account in cents as an int; change(name, amount) adds amount in cents to it, negative to take money out
demo: put 30.00 into the account of cleo, then print her balance in cents
expect: 11000

## cashbook (uses vault)
Every movement of money goes through here: it puts money into an account or takes money out of it, and writes the movement down. Other modules can ask for all the movements of an account so far. The money an account held when the bank opened is not a movement.
interface: record(name, amount) changes the balance by amount in cents, negative for money out, and writes it down; history(name) returns the list of these amounts, oldest first
demo: put 25.00 into the account of ben and take 10.00 out again, then print how many movements ben has and his balance in cents, separated by a space
expect: 2 36500

## fees
The bank asks a fee from whoever sends money. `fee` works it out: two percent of the amount sent, rounded down to a whole cent, but never less than 1.00.
interface: fee(amount) takes the amount in cents and returns the fee in cents as an int
demo: print the fee in cents for sending 80.00
expect: 160

## transfers (uses vault, cashbook, fees)
`send` moves money from one account to another. The sender also pays the fee, which is written down as a movement of its own, right after the amount. It gives back what the sender paid in total, or 0 when the sender cannot cover both the amount and the fee, and then no money moves.
interface: send(sender, receiver, amount) takes the amount in cents and returns the amount plus the fee in cents as an int, or 0
demo: ada sends 100.00 to ben; print the balances of ada and ben in cents, separated by a space
expect: 109800 45000

## autopay (uses transfers)
Holds the transfers that happen every month: on day 1 ada sends 300.00 to cleo, on day 10 ben sends 45.00 to ada, on day 20 cleo sends 120.00 to ben. It carries out the ones for a given day and gives back what the senders paid in total that day, fees included.
interface: run(day) takes the day of the month, 1 to 30, and returns the total paid in cents as an int, 0 on a day without transfers
demo: carry out the transfers of day 1, then print what was paid in total in cents
expect: 30600

## savings (uses vault, cashbook)
Pays one month of interest into an account: half a percent of what the account holds at that moment, rounded down to a whole cent. The interest is a movement like any other.
interface: pay_interest(name) pays the interest into the account and returns it in cents as an int
demo: pay ben his interest, then print his balance in cents
expect: 35175

## closing (uses vault, autopay, savings)
Runs one whole month: first the monthly transfers of day 1 to day 30 in order, then the interest for all three accounts.
interface: close_month() runs the month and returns nothing
demo: run one month, then print the balances of ada, ben and cleo in cents, separated by spaces
expect: 94369 42612 25888

## statements (uses cashbook, closing)
`statement` runs one month for the whole bank and then gives back the last three movements of one account, with the newest first. Money that left the account is shown with a minus sign.
interface: statement(name) returns a list of three amounts in cents as ints, newest first, negative for money out
demo: print the statement of cleo as three amounts in cents, separated by spaces
expect: 128 -240 -12000
