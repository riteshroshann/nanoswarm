# courier
The office of a small courier firm that sends one van around town.

## depot
Holds the parcels that wait at the depot, each with its weight and with how many blocks east and north of the depot it must go: book 0.8 kg, 2 east and 1 north; lamp 2.5 kg, 3 east and 1 north; chair 6.0 kg, 5 east and 2 north; kite 1.2 kg, 2 east and 6 north. Other modules look up the weight and the address of a parcel by its name.
interface: Python module `depot.py`; `weight(name: str) -> int` returns the parcel's weight in whole grams (lamp -> 2500), `address(name: str) -> tuple[int, int]` returns `(east, north)` in blocks from the depot (lamp -> (3, 1)); names are lowercase strings `"book"`, `"lamp"`, `"chair"`, `"kite"`, and an unknown name raises `KeyError`
demo: print the weight of lamp in grams and how many blocks north it must go, separated by a space
expect: 2500 1

## zoning (uses depot)
Here `zone` tells which of the three zones of the town a parcel goes to. The near zone reaches 3 blocks east and 2 blocks north, the middle zone reaches 6 blocks east and 5 blocks north, and everything beyond that is the far zone. An address on the edge of a zone still belongs to it.
interface: Python module `zoning.py`; `zone(name: str) -> str` takes a parcel name and returns exactly `"near"`, `"middle"` or `"far"` (lowercase; not sortable by delivery order, so callers must rank near, middle, far themselves)
demo: print the zones of lamp and kite as the words near, middle or far, separated by a space
expect: near far

## porter (uses depot)
Works out how long it takes to hand over a parcel at the door: two minutes, and one more minute for every full kilogram it weighs.
interface: Python module `porter.py`; `handover(name: str) -> int` takes a parcel name and returns the whole minutes needed to hand it over at the door (lamp -> 4)
demo: print how many minutes it takes to hand over lamp
expect: 4

## routes (uses zoning, porter)
The van takes a group of parcels on one trip, and `order` decides in which order it delivers them. It serves the near zone first, then the middle zone, then the far zone. Within a zone the parcel that is quickest to hand over goes first, and equally quick ones go in order of name.
interface: Python module `routes.py`; `order(parcels: list[str]) -> list[str]` takes the names of all parcels on the trip in any sequence and returns a new list of the same names in delivery order, first delivered first, last delivered at index -1; the input is not modified
demo: print the order in which the van delivers kite, chair, lamp and book, separated by spaces
expect: book lamp chair kite

## timetable (uses porter, routes)
Here `arrival` tells when the van reaches the door of one parcel on a trip. The van leaves the depot at 9:00, drives ten minutes to the first door, hands over the parcel, drives ten minutes to the next door, and so on.
interface: Python module `timetable.py`; `arrival(name: str, parcels: list[str]) -> int` takes one parcel name and the names of all parcels on the trip (in any sequence, including `name`; it calls `routes.order` itself) and returns the whole minutes after 9:00 at which the van reaches that parcel's door, before its handover (first door -> 10)
demo: the van takes kite, chair, lamp and book; print how many minutes after 9:00 it reaches the door for kite
expect: 54

## tariffs (uses zoning, routes)
Works out what a customer pays for a parcel on a trip: 4.00 in the near zone, 6.00 in the middle zone and 9.00 in the far zone. The parcel that is delivered last on the trip gets twenty percent off.
interface: Python module `tariffs.py`; `price(name: str, parcels: list[str]) -> int` takes one parcel name and the names of all parcels on the trip (in any sequence, including `name`; it calls `routes.order` itself) and returns what the customer pays in whole cents, with the twenty percent discount for the last delivered parcel already taken off
demo: the van takes kite, chair, lamp and book; print the prices of kite and lamp in cents, separated by a space
expect: 720 400

## complaints (uses timetable, tariffs)
A parcel is late when the van reaches its door after 9:30. For a late parcel `refund` gives the customer half of what they paid, and for any other parcel nothing.
interface: Python module `complaints.py`; `refund(name: str, parcels: list[str]) -> int` takes one parcel name and the names of all parcels on the trip (in any sequence, including `name`) and returns the refund in whole cents as a non-negative number, half of `tariffs.price(name, parcels)` if the parcel is late (arrival more than 30 minutes after 9:00, exactly 30 is not late), otherwise 0
demo: the van takes kite, chair, lamp and book; print the refunds for kite and lamp in cents, separated by a space
expect: 360 0

## ledger (uses tariffs, complaints)
Works out what the firm earns with a whole trip: what the customers pay for all its parcels, minus all the refunds.
interface: Python module `ledger.py`; `earnings(parcels: list[str]) -> int` takes the names of all parcels on the trip in any sequence and returns in whole cents the sum of all their prices minus the sum of all their refunds
demo: the van takes kite, chair, lamp and book; print what the firm earns with the trip in cents
expect: 1460
