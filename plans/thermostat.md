# thermostat
The heating control of a small house, over a single day.

## timetable
Holds how warm the house should be. It is 15 degrees from midnight, 20 from half past six in the morning, 17 from half past eight, 21 from five in the afternoon and 15 again from half past ten in the evening. `target` gives the wanted temperature at a time of the day.
interface: target(minute) takes the time as minutes since midnight, an int, and returns whole degrees as an int
demo: print the wanted temperature in whole degrees at a quarter past seven in the morning
expect: 20

## thermometers
Holds the last temperature measured in each room, in whole degrees: kitchen 19, bedroom 16, bath 22. A new measurement takes the place of the old one. `measure` puts in a new one and `temperature` reads the last one.
interface: measure(room, degrees) stores a new measurement; temperature(room) returns the last one in whole degrees as an int
demo: the bedroom is measured again, now at 18 degrees; print the temperature of the bedroom in whole degrees
expect: 18

## decisions (uses timetable, thermometers)
Decides whether the heating of a room should be on at a time of the day. It should be on when the room is at least two degrees colder than the house should be at that time. `heating` gives the decision.
interface: heating(room, minute) takes the time as minutes since midnight, an int, and returns True for on and False for off
demo: print on or off for the kitchen and then for the bedroom at a quarter past seven in the morning, separated by a space
expect: off on

## displays (uses timetable, thermometers, decisions)
Writes the line that the display in a room shows at a time of the day: the name of the room, its temperature, the wanted temperature, and the word on or off for its heating, with a space between them.
interface: line(room, minute) takes the time as minutes since midnight, an int, and returns the line as text
demo: print the line for the bedroom at a quarter past seven in the morning
expect: bedroom 16 20 on

## countdowns (uses timetable)
Works out how long it takes from a time of the day until the wanted temperature changes next. If it does not change again before midnight, it is the time left until midnight.
interface: remaining(minute) takes the time as minutes since midnight, an int, and returns the wait in minutes as an int
demo: print how many minutes after a quarter past seven in the morning the wanted temperature changes next
expect: 75

## burners (uses timetable)
Works out how much energy the boiler burns in one full hour of the day. It burns half a kilowatt hour for every degree that the wanted temperature at the start of that hour lies above 13. `burned` gives the energy.
interface: burned(hour) takes the hour of the day at which it starts, an int from 0 to 23, and returns watt hours as an int
demo: print the energy in watt hours burned in the hour that starts at five in the afternoon
expect: 4000

## tariffs
Holds the price of energy. A kilowatt hour costs 0.30 from seven in the morning and 0.20 from nine in the evening until seven the next morning. Other modules ask for the price at a time of the day.
interface: rate(hour) takes the hour of the day, an int from 0 to 23, and returns the price of a kilowatt hour in cents as an int
demo: print the price in cents of a kilowatt hour at noon
expect: 30

## bills (uses burners, tariffs)
Works out what the heating costs over a part of the day that is made of full hours. Each hour costs the energy burned in it times the price at its start, and a fixed charge of 0.50 is added once.
interface: bill(start, end) takes two hours of the day as ints, the end hour not included, and returns the cost in cents as an int
demo: print the bill in cents for the heating from six to nine in the morning
expect: 280
