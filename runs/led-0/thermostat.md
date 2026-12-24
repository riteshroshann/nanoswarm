# thermostat
The heating control of a small house, over a single day.

## timetable
Holds how warm the house should be. It is 15 degrees from midnight, 20 from half past six in the morning, 17 from half past eight, 21 from five in the afternoon and 15 again from half past ten in the evening. `target` gives the wanted temperature at a time of the day.
interface: Python file `timetable.py`; `target(minute: int) -> int` takes the time of day as minutes since midnight (0..1439, e.g. 7:15 is 435) and returns the wanted temperature in whole degrees, a new value applying from exactly its start minute; also the constant `CHANGES: list[tuple[int, int]]`, ascending `(start_minute, degrees)` pairs, exactly `[(0, 15), (390, 20), (510, 17), (1020, 21), (1350, 15)]`; the demo runs only under `if __name__ == "__main__":`, so importing prints nothing and changes nothing.
demo: print the wanted temperature in whole degrees at a quarter past seven in the morning
expect: 20

## thermometers
Holds the last temperature measured in each room, in whole degrees: kitchen 19, bedroom 16, bath 22. A new measurement takes the place of the old one. `measure` puts in a new one and `temperature` reads the last one.
interface: Python file `thermometers.py`; `temperature(room: str) -> int` returns the last measured whole degrees and `measure(room: str, degrees: int) -> None` replaces it; rooms are the lowercase strings `"kitchen"`, `"bedroom"`, `"bath"`, starting on import at 19, 16, 22; state is module-level, in memory and shared by all importers; the demo (which measures the bedroom at 18) runs only under `if __name__ == "__main__":`, so importers still see bedroom 16.
demo: the bedroom is measured again, now at 18 degrees; print the temperature of the bedroom in whole degrees
expect: 18

## decisions (uses timetable, thermometers)
Decides whether the heating of a room should be on at a time of the day. It should be on when the room is at least two degrees colder than the house should be at that time. `heating` gives the decision.
interface: Python file `decisions.py`; `heating(room: str, minute: int) -> bool` takes a lowercase room name as in thermometers and minutes since midnight (0..1439), and returns `True` (on) when `thermometers.temperature(room) <= timetable.target(minute) - 2`, otherwise `False` (off); it returns a bool, so callers turn it into the word `on` or `off` themselves; the demo runs only under `if __name__ == "__main__":`.
demo: print on or off for the kitchen and then for the bedroom at a quarter past seven in the morning, separated by a space
expect: off on

## displays (uses timetable, thermometers, decisions)
Writes the line that the display in a room shows at a time of the day: the name of the room, its temperature, the wanted temperature, and the word on or off for its heating, with a space between them.
interface: Python file `displays.py`; `line(room: str, minute: int) -> str` takes a lowercase room name as in thermometers and minutes since midnight (0..1439), and returns `"<room> <temperature> <wanted> <on|off>"` with single spaces, no units and no trailing newline, e.g. `"bedroom 16 20 on"`; it returns the text and does not print it; the demo runs only under `if __name__ == "__main__":`.
demo: print the line for the bedroom at a quarter past seven in the morning
expect: bedroom 16 20 on

## countdowns (uses timetable)
Works out how long it takes from a time of the day until the wanted temperature changes next. If it does not change again before midnight, it is the time left until midnight.
interface: Python file `countdowns.py`; `until_change(minute: int) -> int` takes minutes since midnight (0..1439) and returns the whole minutes until the next start minute in `timetable.CHANGES` strictly later than `minute`, or `1440 - minute` if there is none, so the result is always at least 1; the demo runs only under `if __name__ == "__main__":`.
demo: print how many minutes after a quarter past seven in the morning the wanted temperature changes next
expect: 75

## burners (uses timetable)
Works out how much energy the boiler burns in one full hour of the day. It burns half a kilowatt hour for every degree that the wanted temperature at the start of that hour lies above 13. `burned` gives the energy.
interface: Python file `burners.py`; `burned(hour: int) -> int` takes the hour of the day at which the full hour starts (0..23, not minutes, e.g. 17 for five in the afternoon) and returns the energy burned in that hour in watt hours (not kilowatt hours), which is 500 for each degree that `timetable.target(hour * 60)` lies above 13; the demo runs only under `if __name__ == "__main__":`.
demo: print the energy in watt hours burned in the hour that starts at five in the afternoon
expect: 4000

## tariffs
Holds the price of energy. A kilowatt hour costs 0.30 from seven in the morning and 0.20 from nine in the evening until seven the next morning. Other modules ask for the price at a time of the day.
interface: Python file `tariffs.py`; `price(minute: int) -> int` takes minutes since midnight (0..1439, so callers holding an hour pass `hour * 60`) and returns the price of one kilowatt hour in whole cents, 30 from minute 420 up to and including 1259 and 20 at all other times; the demo runs only under `if __name__ == "__main__":`.
demo: print the price in cents of a kilowatt hour at noon
expect: 30

## bills (uses burners, tariffs)
Works out what the heating costs over a part of the day that is made of full hours. Each hour costs the energy burned in it times the price at its start, and a fixed charge of 0.50 is added once.
interface: Python file `bills.py`; `bill(start_hour: int, end_hour: int) -> int` takes full hours of the day with `0 <= start_hour < end_hour <= 24`, end excluded (six to nine is `bill(6, 9)`, covering hours 6, 7 and 8), and returns the total in whole cents, the sum of `burners.burned(h) * tariffs.price(h * 60) // 1000` over those hours (always an exact division) plus the fixed charge of 50 cents added once; the demo runs only under `if __name__ == "__main__":`.
demo: print the bill in cents for the heating from six to nine in the morning
expect: 280
