# weather
A small weather station in a garden, with five days of temperatures.

## thermometer
Holds the temperatures measured in the morning, at noon and in the evening of each day, in degrees: 8.5, 15.0 and 11.0 on the first day; 1.5, 9.0 and 3.0 on the second; 6.0, 18.5 and 13.0 on the third; 12.0, 26.5 and 20.0 on the fourth; 14.5, 31.0 and 22.0 on the fifth. `temperatures` looks up a day.
interface: temperatures(day) returns the list of the three temperatures in tenths of a degree as ints, morning first; days are counted from 1
demo: print the temperature at noon on the third day, in tenths of a degree
expect: 185

## averages (uses thermometer)
Works out the average of the three temperatures of a day.
interface: average(day) returns the average in tenths of a degree as an int; days are counted from 1
demo: print the average temperature of the second day, in tenths of a degree as a whole number
expect: 45

## spreads (uses thermometer)
Finds the coldest and the warmest temperature of a day.
interface: spread(day) returns (coldest, warmest) in tenths of a degree as ints; days are counted from 1
demo: print the coldest and then the warmest temperature of the second day, in tenths of a degree, separated by a space
expect: 15 90

## sirens (uses thermometer)
Sounds the alarm on extreme temperatures. Each measured temperature below 2 degrees gives a frost alarm and each one above 26 degrees gives a heat alarm. `alarms_on` tells which alarms went off on a day, from morning to evening.
interface: alarms_on(day) returns a list of the words "frost" and "heat", one for each alarm, empty if there was none; days are counted from 1
demo: print the alarms of the second day and then those of the fourth day, each as the word frost or heat, separated by a space
expect: frost heat

## heaters (uses thermometer)
Works out how long the greenhouse heater runs on a day: an hour and a half for each of the three temperatures that is below 10 degrees.
interface: running_time(day) returns the time in minutes as an int; days are counted from 1
demo: print how long the heater runs on the third day, in minutes
expect: 90

## nights (uses thermometer)
Looks at the night that follows a day. `night_drop` tells how far the temperature fell from the evening of that day to the morning of the next one.
interface: night_drop(day) returns the drop in tenths of a degree as an int, negative if it got warmer; days are counted from 1 and the last day that works is 4
demo: print how far the temperature fell in the night that follows the first day, in tenths of a degree
expect: 95

## trends (uses averages)
Compares a day with the day before in one word: warmer when its average is at least 5 degrees higher, colder when it is at least 5 degrees lower, and same otherwise. The first day is always same.
interface: trend(day) returns "warmer", "colder" or "same"; days are counted from 1
demo: print the words for the second, the third and the fifth day, in that order, separated by spaces
expect: colder warmer same

## summaries (uses averages, spreads, sirens, heaters)
`summary` puts a day into five numbers: the average, the coldest and the warmest temperature, how many alarms went off, and how long the heater ran.
interface: summary(day) returns the five numbers as a tuple of ints in that order, temperatures in tenths of a degree and time in minutes; days are counted from 1
demo: print the five numbers of the second day in that order, separated by spaces, with temperatures in tenths of a degree and the time in minutes
expect: 45 15 90 1 270
