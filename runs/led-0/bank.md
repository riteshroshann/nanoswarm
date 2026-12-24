# bank
The books of a very small bank with three customers.

## vault
Holds the money in each account, which is 1200.00 for ada, 350.00 for ben and 80.00 for cleo when the bank opens. `balance` tells how much an account holds and `change` is how other modules put money in or take it out.
interface: Python `vault.py`, account names are the lowercase strings "ada", "ben", "cleo" and all money everywhere is int cents; `balance(account: str) -> int` returns the current holding; `change(account: str, amount: int) -> None` adds a signed amount (positive puts in, negative takes out) with no overdraft check and without writing down a movement, so only cashbook should call it; balances are module-level state starting at 120000, 35000, 8000
demo: put 30.00 into the account of cleo, then print her balance in cents
expect: 11000

## cashbook (uses vault)
Every movement of money goes through here: it puts money into an account or takes money out of it, and writes the movement down. Other modules can ask for all the movements of an account so far. The money an account held when the bank opened is not a movement.
interface: Python `cashbook.py`; `record(account: str, amount: int) -> None` takes signed cents (positive in, negative out), itself calls `vault.change` and writes down one movement, so callers must not also call `vault.change`, and it does no overdraft check; `movements(account: str) -> list[int]` returns a copy of all signed amounts in cents for that account, oldest first, without the opening balance, `[]` if none
demo: put 25.00 into the account of ben and take 10.00 out again, then print how many movements ben has and his balance in cents, separated by a space
expect: 2 36500

## fees
The bank asks a fee from whoever sends money. `fee` works it out: two percent of the amount sent, rounded down to a whole cent, but never less than 1.00.
interface: Python `fees.py`; `fee(amount: int) -> int` takes the positive amount sent in cents and returns the fee as positive cents, `max(100, amount * 2 // 100)`; it only calculates and moves no money
demo: print the fee in cents for sending 80.00
expect: 160

## transfers (uses vault, cashbook, fees)
`send` moves money from one account to another. The sender also pays the fee, which is written down as a movement of its own, right after the amount. It gives back what the sender paid in total, or 0 when the sender cannot cover both the amount and the fee, and then no money moves.
interface: Python `transfers.py`; `send(sender: str, receiver: str, amount: int) -> int` takes positive cents and returns amount + fee in cents, or 0 with nothing moved or recorded if the sender's balance is below amount + fee (exactly equal is enough); it does all the recording itself through `cashbook.record`, in the order sender -amount, sender -fee, receiver +amount, and the fee is credited to no account
demo: ada sends 100.00 to ben; print the balances of ada and ben in cents, separated by a space
expect: 109800 45000

## autopay (uses transfers)
Holds the transfers that happen every month: on day 1 ada sends 300.00 to cleo, on day 10 ben sends 45.00 to ada, on day 20 cleo sends 120.00 to ben. It carries out the ones for a given day and gives back what the senders paid in total that day, fees included.
interface: Python `autopay.py`; `run_day(day: int) -> int` carries out the monthly transfers of that day (1 to 30) through `transfers.send` and returns the total cents senders paid including fees, 0 if nothing is scheduled or the sender cannot cover it; it keeps no memory of days already run, so each call carries them out again
demo: carry out the transfers of day 1, then print what was paid in total in cents
expect: 30600

## savings (uses vault, cashbook)
Pays one month of interest into an account: half a percent of what the account holds at that moment, rounded down to a whole cent. The interest is a movement like any other.
interface: Python `savings.py`; `pay_interest(account: str) -> int` pays one month of interest, `vault.balance(account) * 5 // 1000` cents, into that one account, records it itself as one positive movement through `cashbook.record`, and returns the interest in cents; callers must not record it again
demo: pay ben his interest, then print his balance in cents
expect: 35175

## closing (uses vault, autopay, savings)
Runs one whole month: first the monthly transfers of day 1 to day 30 in order, then the interest for all three accounts.
interface: Python `closing.py`; `run_month() -> None` runs `autopay.run_day` for days 1 to 30 in order, then `savings.pay_interest` for ada, ben, cleo in that order; each call runs one further month, and importing the module runs nothing (every module keeps its demo under `if __name__ == "__main__":`)
demo: run one month, then print the balances of ada, ben and cleo in cents, separated by spaces
expect: 94369 42612 25888

## statements (uses cashbook, closing)
`statement` runs one month for the whole bank and then gives back the last three movements of one account, with the newest first. Money that left the account is shown with a minus sign.
interface: Python `statements.py`; `statement(account: str) -> list[int]` itself calls `closing.run_month()` once on every call, so callers must not run the month first, then returns the last three movements of the account as signed cents, newest first (negative means money left), or fewer if there are not three
demo: print the statement of cleo as three amounts in cents, separated by spaces
expect: 128 -240 -12000
