# trains
The information desk of a small railway.

## walkways
Holds how many minutes it takes to walk from one platform to another at each station: Arden 3, Brook 8, Corby 5, Dale 4. Other modules look up the walk by the name of the station.
interface: Python module `walkways.py`; `WALKS: dict[str, int]` maps the capitalised station name to the walk between platforms in whole minutes, with exactly the keys "Arden", "Brook", "Corby", "Dale", e.g. `WALKS["Brook"] == 8`; read it directly, there is no function.
demo: print the walk at Brook in minutes
expect: 8

## noticeboard
Holds the trains of the day. Train 1 leaves Arden at 8:05 and reaches Brook at 8:50, train 2 leaves Brook at 8:55 and reaches Corby at 9:25, train 3 leaves Brook at 9:00 and reaches Corby at 9:40, train 4 leaves Arden at 8:20 and reaches Corby at 10:05, train 5 leaves Corby at 10:20 and reaches Dale at 10:50. Other modules go through all the trains and look up where and when each one leaves and arrives.
interface: Python module `noticeboard.py`; `TRAINS: dict[int, dict]` maps the train number (int 1 to 5, in ascending order) to a dict with exactly the keys "origin" (str), "departure" (int), "destination" (str), "arrival" (int), with stations capitalised as in "Arden" and times in whole minutes since midnight, e.g. `TRAINS[1] == {"origin": "Arden", "departure": 485, "destination": "Brook", "arrival": 530}`; go through all trains with `TRAINS.items()`, and do not modify it.
demo: print how many trains leave from Brook
expect: 2

## stopwatch (uses noticeboard)
Works out how long a train is on its way, from leaving to arriving. The function is `duration`.
interface: Python module `stopwatch.py`; `duration(number: int) -> int` takes a train number (a key of `noticeboard.TRAINS`, not the train dict) and returns the whole minutes from its departure to its arrival, e.g. `duration(4) == 105`; an unknown number raises KeyError.
demo: print in minutes how long train 4 is on its way
expect: 105

## transfers (uses walkways, noticeboard)
Works out with `wait` how long a passenger waits between two trains, from the arrival of the first to the departure of the second. The change is only possible if the second train leaves from the station that the first one reaches, and if the time between them is at least as long as the walk between platforms there.
interface: Python module `transfers.py`; `wait(first: int, second: int) -> int | None` takes two train numbers (not train dicts) and returns the whole minutes from the arrival of the first to the departure of the second, or None if the change is not possible (different station, or less time than the walk there; time equal to the walk is possible), e.g. `wait(1, 3) == 10` and `wait(1, 2) is None`; test the result with `is None`, since None is the only sign of an impossible change; an unknown number raises KeyError.
demo: print the wait in minutes when changing from train 1 to train 3
expect: 10

## planner (uses noticeboard, stopwatch, transfers)
Finds the quickest trip from one station to another: which trains to take and how long the whole trip lasts from leaving to arriving, with the wait between trains included. A trip is either one train or two trains with a possible change between them, and the quickest one is the one that lasts the shortest.
interface: Python module `planner.py`; `quickest(origin: str, destination: str) -> tuple[list[int], int] | None` takes capitalised station names and returns `(train_numbers, minutes)`, the one or two train numbers in the order taken and the whole minutes of the entire trip including the wait, e.g. `quickest("Arden", "Corby") == ([1, 3], 95)`; it returns None if there is no trip.
demo: for the quickest trip from Arden to Corby, print the numbers of the trains in the order they are taken and then the length of the trip in minutes, all separated by spaces
expect: 1 3 95

## tariffs (uses planner)
Sets the price of going from one station to another by the quickest trip: 1.50 for each train taken plus 0.04 for each minute the trip lasts. The function is `fare`.
interface: Python module `tariffs.py`; `fare(origin: str, destination: str) -> int` takes capitalised station names and returns the full price without any card in whole cents as an int (150 per train plus 4 per minute), e.g. `fare("Arden", "Corby") == 680`; it raises ValueError if there is no trip.
demo: print the fare from Arden to Corby in cents
expect: 680

## railcards
Holds the cards that make travel cheaper: a student card takes 25 percent off the fare and a senior card takes 40 percent off. Other modules ask for the `discount` of a card.
interface: Python module `railcards.py`; `discount(card: str) -> int` takes the lowercase card name "student" or "senior" and returns the percentage taken off as a whole number, not a fraction, i.e. `discount("student") == 25` and `discount("senior") == 40`; any other value, including None, raises KeyError, so callers must handle a passenger without a card themselves and not call it.
demo: print the discount of a senior card in percent, as a whole number
expect: 40

## ticketing (uses tariffs, railcards)
Sells tickets and keeps count of the money taken so far. A ticket costs the fare minus the discount of the passenger's card, rounded down to a whole cent, and a passenger without a card pays the full fare.
interface: Python module `ticketing.py`; `sell(origin: str, destination: str, card: str | None = None) -> int` takes capitalised station names and "student", "senior" or None for no card, adds the ticket price to the money taken and returns that price in whole cents (rounded down), e.g. `sell("Brook", "Dale", "student") == 555`; `money_taken() -> int` returns the total in cents of all tickets sold so far in this process, starting at 0; ValueError from `fare` (no trip) and KeyError from `discount` (unknown card) pass through and leave the total unchanged.
demo: sell a ticket from Arden to Corby without a card and one from Brook to Dale with a student card, then print the money taken in cents
expect: 1235
