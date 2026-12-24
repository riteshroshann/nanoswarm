# garage
A parking garage that hands out tickets, charges for the time a car stays and counts the money at the end of the day.

## clocks
Times of day are written like 9:40 or 17:05, and every car comes and goes on the same day. `span` tells how much time passes from one time to a later one, and `before` tells whether one time is earlier than another.
interface: Python module `clocks.py`; every time of day in the project is a plain str in 24-hour form "H:MM" or "HH:MM" (e.g. "9:40", "17:05"), never compared directly as strings; `span(start: str, end: str) -> int` returns the whole minutes from start to end (0 if equal, ValueError if end is earlier than start); `before(a: str, b: str) -> bool` is True only if a is strictly earlier than b
demo: print how many minutes pass from 9:40 to 11:05
expect: 85

## building
Knows the parking places on the three levels: 2 on the lowest level, 5 on the middle one and 8 on the top one, all free in the morning. Other modules ask how many places are free on a level, take one there and give one back.
interface: Python module `building.py`, state kept in the module, all places free on import; levels are the ints 0 (lowest, 2 places), 1 (middle, 5 places), 2 (top, 8 places); `free(level: int) -> int` returns the number of free places; `take(level: int) -> None` occupies one place, ValueError if none is free; `give_back(level: int) -> None` frees one place, ValueError if all are already free
demo: take two places on the middle level and give one of them back, then print how many places are free there
expect: 4

## entrance (uses clocks, building)
Lets cars in from 6:00 on and before 22:00. A car that arrives gets a place on the lowest level that has one free, and a ticket that remembers its plate, its time of arrival and its level, which other modules look up later. A car that comes outside these hours, or when every level is full, gets no ticket and no place.
interface: Python module `entrance.py`; `arrive(plate: str, time: str) -> Ticket | None` takes the place in `building` itself (callers must not call `building.take`) and returns the ticket, or returns None and takes no place if time is before "6:00", is "22:00" or later, or every level is full; `Ticket` is a frozen, hashable dataclass with the attributes `number: int` (unique, counting from 1), `plate: str`, `arrival: str` (time as in `clocks`), `level: int` (0, 1 or 2 as in `building`)
demo: four cars arrive, at 5:30, 9:00, 9:10 and 9:20; print how many places are then free on the lowest and on the middle level, separated by a space
expect: 0 4

## tariffs
`price` tells what a stay of a given length costs: 3.00 for every hour, where a started hour counts as a whole one, but never more than 20.00.
interface: Python module `tariffs.py`; `price(minutes: int) -> int` takes the length of the stay in whole minutes (as returned by `clocks.span`) and returns the full price in integer cents before any member reduction, 300 per started hour, at most 2000, and 0 for 0 minutes
demo: print the price in cents of a stay of 2 hours and 10 minutes
expect: 900

## membership
Some cars belong to members, who pay less: 25 percent less for the car with plate KA10 and 50 percent less for the car with plate MB77. All other cars pay the full price. `reduction` tells how much less a car pays.
interface: Python module `membership.py`; `reduction(plate: str) -> int` returns how much less the car pays as a whole number of percent: 25 for "KA10", 50 for "MB77", 0 for every other plate (exact match); it is the part taken off, not the part left to pay
demo: print the reduction for KA10 as a whole number of percent
expect: 25

## charges (uses clocks, entrance, tariffs, membership)
`charge` works out what the driver has to pay for a ticket when the car leaves at a given time: the price of the whole stay, made smaller by the reduction for that car.
interface: Python module `charges.py`; `charge(ticket: entrance.Ticket, leaving: str) -> int` returns the final amount to pay in integer cents, with the 2000 cap applied first and the member reduction already taken off after it; leaving is a time as in `clocks`, ValueError if it is earlier than `ticket.arrival`; it only calculates, records nothing and frees no place
demo: KA10 arrives at 9:40; print what it has to pay in cents when it leaves at 11:55
expect: 675

## cashier (uses building, entrance, charges)
A car leaves through here: the driver pays what the ticket costs at that time, the payment is written down and the place of the car is free again. Each ticket is paid once. Other modules can ask which tickets were paid and how much was paid for each.
interface: Python module `cashier.py`, state kept in the module, no payments on import; `leave(ticket: entrance.Ticket, time: str) -> int` works out the charge, records the payment, gives the place back in `building` itself (callers must not call `building.give_back`) and returns the cents paid; ValueError with nothing changed if the ticket is already paid or time is earlier than its arrival; `payments() -> list[tuple[entrance.Ticket, int]]` returns a new list of (ticket, cents paid) for all paid tickets in order of payment
demo: KA10 arrives at 9:40 and ZZ99 at 10:00, then KA10 leaves at 11:55; print what KA10 paid in cents and how many places are then free on the lowest level, separated by a space
expect: 675 1

## bookkeeping (uses clocks, entrance, cashier)
Splits the money paid so far today in two: the money from cars that arrived before 12:00, and the money from all the others.
interface: Python module `bookkeeping.py`; `split() -> tuple[int, int]` returns (cents paid so far by cars that arrived strictly before "12:00", cents paid so far by all other cars, including arrivals at exactly "12:00"), computed afresh from `cashier.payments()` on each call, (0, 0) if nothing is paid yet
demo: KA10 stays from 9:40 to 11:55, ZZ99 from 10:00 to 13:30 and MB77 from 12:00 to 20:00, and all of them pay; print the money from cars that arrived before 12:00 and the money from the others in cents, separated by a space
expect: 1875 1000
