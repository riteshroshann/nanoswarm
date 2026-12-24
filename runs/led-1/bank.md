# bank
The books of a very small bank with three customers.

## vault
Holds the money in each account, which is 1200.00 for ada, 350.00 for ben and 80.00 for cleo when the bank opens. `balance` tells how much an account holds and `change` is how other modules put money in or take it out.
interface: Python module vault.py, state at module level, all amounts everywhere are int cents and accounts are the lowercase strings 'ada', 'ben', 'cleo'; `balance(account: str) -> int` returns the cents held; `change(account: str, amount: int) -> None` adds the signed amount (positive puts in, negative takes out), does no overdraft check and writes no movement down, so only cashbook should call it
demo: put 30.00 into the account of cleo, then print her balance in cents
expect: 11000

## cashbook (uses vault)
Every movement of money goes through here: it puts money into an account or takes money out of it, and writes the movement down. Other modules can ask for all the movements of an account so far. The money an account held when the bank opened is not a movement.
interface: Python module cashbook.py; `move(account: str, amount: int) -> None` changes the vault balance by the signed cents (positive in, negative out) and records it as one movement, with no overdraft check, so callers check `vault.balance` first and must not also call `vault.change`; `movements(account: str) -> list[int]` returns a new list of all signed amounts in cents, oldest first, without the opening balance, [] if none
demo: put 25.00 into the account of ben and take 10.00 out again, then print how many movements ben has and his balance in cents, separated by a space
expect: 2 36500

## fees
The bank asks a fee from whoever sends money. `fee` works it out: two percent of the amount sent, rounded down to a whole cent, but never less than 1.00.
interface: Python module fees.py; `fee(amount: int) -> int` takes the positive cents sent and returns only the fee in cents, max(100, amount * 2 // 100), without moving any money
demo: print the fee in cents for sending 80.00
expect: 160

## transfers (uses vault, cashbook, fees)
`send` moves money from one account to another. The sender also pays the fee, which is written down as a movement of its own, right after the amount. It gives back what the sender paid in total, or 0 when the sender cannot cover both the amount and the fee, and then no money moves.
interface: Python module transfers.py; `send(sender: str, receiver: str, amount: int) -> int` takes positive cents, checks that the sender's balance covers amount + fee (exactly equal is enough), then records through cashbook, in this order, sender -amount, sender -fee, receiver +amount (the fee goes to no account), and returns amount + fee in cents, or returns 0 with nothing moved or recorded if not covered
demo: ada sends 100.00 to ben; print the balances of ada and ben in cents, separated by a space
expect: 109800 45000

## autopay (uses transfers)
Holds the transfers that happen every month: on day 1 ada sends 300.00 to cleo, on day 10 ben sends 45.00 to ada, on day 20 cleo sends 120.00 to ben. It carries out the ones for a given day and gives back what the senders paid in total that day, fees included.
interface: Python module autopay.py; `run_day(day: int) -> int` carries out the monthly transfers of that day of the month (1 to 30) via `transfers.send` and returns the total cents paid by senders including fees, 0 if none are due or the sender cannot cover it; it keeps no memory of days already run, so each call sends again
demo: carry out the transfers of day 1, then print what was paid in total in cents
expect: 30600

## savings (uses vault, cashbook)
Pays one month of interest into an account: half a percent of what the account holds at that moment, rounded down to a whole cent. The interest is a movement like any other.
interface: Python module savings.py; `pay_interest(account: str) -> int` works out balance * 5 // 1000 on the current balance, records it as one positive movement through `cashbook.move` (even if it is 0) and returns the interest in cents; callers must not record it again
demo: pay ben his interest, then print his balance in cents
expect: 35175

## closing (uses vault, autopay, savings)
Runs one whole month: first the monthly transfers of day 1 to day 30 in order, then the interest for all three accounts.
interface: Python module closing.py; `run_month() -> None` calls `autopay.run_day` for days 1 to 30 in order, then `savings.pay_interest` for 'ada', 'ben', 'cleo' in that order; every call runs another whole month, and nothing runs on import
demo: run one month, then print the balances of ada, ben and cleo in cents, separated by spaces
expect: 94369 42612 25888

## statements (uses cashbook, closing)
`statement` runs one month for the whole bank and then gives back the last three movements of one account, with the newest first. Money that left the account is shown with a minus sign.
interface: Python module statements.py; `statement(account: str) -> list[int]` itself calls `closing.run_month()` once on every call (callers must not run the month first), then returns the last three movements of the account as signed cents, newest first, negative for money that left, fewer than three if there are not that many
demo: print the statement of cleo as three amounts in cents, separated by spaces
expect: 128 -240 -12000
