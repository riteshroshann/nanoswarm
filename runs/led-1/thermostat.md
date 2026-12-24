# thermostat
The heating control of a small house, over a single day.

## timetable
Holds how warm the house should be. It is 15 degrees from midnight, 20 from half past six in the morning, 17 from half past eight, 21 from five in the afternoon and 15 again from half past ten in the evening. `target` gives the wanted temperature at a time of the day.
interface: Python file `timetable.py`; `target(minute: int) -> int` returns the wanted temperature in whole degrees, where `minute` is minutes since midnight, 0..1439 (7:15 is 435), and a new temperature applies from its exact start minute; also `CHANGES: tuple[tuple[int, int], ...]`, the ascending (start minute, degrees) pairs `((0, 15), (390, 20), (510, 17), (1020, 21), (1350, 15))`; importing has no side effects and prints nothing (demo only under `if __name__ == "__main__":`).
demo: print the wanted temperature in whole degrees at a quarter past seven in the morning
expect: 20

## thermometers
Holds the last temperature measured in each room, in whole degrees: kitchen 19, bedroom 16, bath 22. A new measurement takes the place of the old one. `measure` puts in a new one and `temperature` reads the last one.
interface: Python file `thermometers.py`; `temperature(room: str) -> int` returns the last measured whole degrees and `measure(room: str, degrees: int) -> None` replaces it; rooms are the lowercase strings `"kitchen"`, `"bedroom"`, `"bath"`, and an unknown room raises `KeyError` in both; state is held in module memory, starting on import at kitchen 19, bedroom 16, bath 22; importing prints nothing and does not run the demo's measurement (demo only under `if __name__ == "__main__":`).
demo: the bedroom is measured again, now at 18 degrees; print the temperature of the bedroom in whole degrees
expect: 18

## decisions (uses timetable, thermometers)
Decides whether the heating of a room should be on at a time of the day. It should be on when the room is at least two degrees colder than the house should be at that time. `heating` gives the decision.
interface: Python file `decisions.py`; `heating(room: str, minute: int) -> bool` returns `True` for on and `False` for off (callers turn it into the words `on`/`off` themselves), on when `target(minute) - temperature(room) >= 2`; `room` is a lowercase name as in thermometers (unknown raises `KeyError`), `minute` is minutes since midnight, 0..1439; importing prints nothing (demo only under `if __name__ == "__main__":`).
demo: print on or off for the kitchen and then for the bedroom at a quarter past seven in the morning, separated by a space
expect: off on

## displays (uses timetable, thermometers, decisions)
Writes the line that the display in a room shows at a time of the day: the name of the room, its temperature, the wanted temperature, and the word on or off for its heating, with a space between them.
interface: Python file `displays.py`; `line(room: str, minute: int) -> str` returns room, measured temperature, wanted temperature and `on` or `off`, separated by single spaces, with no units and no trailing newline, e.g. `"bedroom 16 20 on"`, and does not print it; `room` is a lowercase name as in thermometers (unknown raises `KeyError`), `minute` is minutes since midnight, 0..1439; importing prints nothing (demo only under `if __name__ == "__main__":`).
demo: print the line for the bedroom at a quarter past seven in the morning
expect: bedroom 16 20 on

## countdowns (uses timetable)
Works out how long it takes from a time of the day until the wanted temperature changes next. If it does not change again before midnight, it is the time left until midnight.
interface: Python file `countdowns.py`; `remaining(minute: int) -> int` returns the minutes from `minute` (minutes since midnight, 0..1439) to the first change strictly later than it, so at an exact change minute it counts to the following change, or to midnight (1440) if no change is left that day; importing prints nothing (demo only under `if __name__ == "__main__":`).
demo: print how many minutes after a quarter past seven in the morning the wanted temperature changes next
expect: 75

## burners (uses timetable)
Works out how much energy the boiler burns in one full hour of the day. It burns half a kilowatt hour for every degree that the wanted temperature at the start of that hour lies above 13. `burned` gives the energy.
interface: Python file `burners.py`; `burned(hour: int) -> int` returns the energy in whole watt hours (not kilowatt hours) burned in the full hour starting at `hour`, where `hour` is an hour of the day 0..23, not minutes (17 is five in the afternoon), computed as 500 times the degrees of `target(hour * 60)` above 13; importing prints nothing (demo only under `if __name__ == "__main__":`).
demo: print the energy in watt hours burned in the hour that starts at five in the afternoon
expect: 4000

## tariffs
Holds the price of energy. A kilowatt hour costs 0.30 from seven in the morning and 0.20 from nine in the evening until seven the next morning. Other modules ask for the price at a time of the day.
interface: Python file `tariffs.py`; `price(minute: int) -> int` returns the price of one kilowatt hour in whole cents, 30 from minute 420 up to but not including 1260 and 20 otherwise, where `minute` is minutes since midnight, 0..1439 (not an hour number; noon is 720); importing prints nothing (demo only under `if __name__ == "__main__":`).
demo: print the price in cents of a kilowatt hour at noon
expect: 30

## bills (uses burners, tariffs)
Works out what the heating costs over a part of the day that is made of full hours. Each hour costs the energy burned in it times the price at its start, and a fixed charge of 0.50 is added once.
interface: Python file `bills.py`; `bill(start_hour: int, end_hour: int) -> int` returns the cost in whole cents, including the fixed charge of 50 cents once, for the full hours from `start_hour` up to but not including `end_hour`, with `0 <= start_hour < end_hour <= 24` (six to nine is `bill(6, 9)`), summing `burned(hour) * price(hour * 60) // 1000` per hour, which is always exact; importing prints nothing (demo only under `if __name__ == "__main__":`).
demo: print the bill in cents for the heating from six to nine in the morning
expect: 280
