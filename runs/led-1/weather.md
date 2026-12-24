# weather
A small weather station in a garden, with five days of temperatures.

## thermometer
Holds the temperatures measured in the morning, at noon and in the evening of each day, in degrees: 8.5, 15.0 and 11.0 on the first day; 1.5, 9.0 and 3.0 on the second; 6.0, 18.5 and 13.0 on the third; 12.0, 26.5 and 20.0 on the fourth; 14.5, 31.0 and 22.0 on the fifth. `temperatures` looks up a day.
interface: Python module thermometer.py, `temperatures(day: int) -> tuple[int, int, int]`, day is 1-based (1 to 5, the first day is 1), returns (morning, noon, evening) as ints in tenths of a degree, e.g. temperatures(1) == (85, 150, 110); raises ValueError for any other day
demo: print the temperature at noon on the third day, in tenths of a degree
expect: 185

## averages (uses thermometer)
Works out the average of the three temperatures of a day.
interface: Python module averages.py, `average(day: int) -> int`, day is 1-based (1 to 5), returns the mean of the day's three temperatures as an int in tenths of a degree (sum // 3, exact for all the data), e.g. average(2) == 45; ValueError from thermometer passes through for any other day
demo: print the average temperature of the second day, in tenths of a degree as a whole number
expect: 45

## spreads (uses thermometer)
Finds the coldest and the warmest temperature of a day.
interface: Python module spreads.py, `spread(day: int) -> tuple[int, int]`, day is 1-based (1 to 5), returns (coldest, warmest) in that order as ints in tenths of a degree, e.g. spread(2) == (15, 90); ValueError from thermometer passes through for any other day
demo: print the coldest and then the warmest temperature of the second day, in tenths of a degree, separated by a space
expect: 15 90

## sirens (uses thermometer)
Sounds the alarm on extreme temperatures. Each measured temperature below 2 degrees gives a frost alarm and each one above 26 degrees gives a heat alarm. `alarms_on` tells which alarms went off on a day, from morning to evening.
interface: Python module sirens.py, `alarms_on(day: int) -> list[str]`, day is 1-based (1 to 5), returns one lowercase string "frost" (strictly below 2 degrees) or "heat" (strictly above 26 degrees) per alarming temperature, in order morning, noon, evening, with repeats kept and [] if there are none, so the number of alarms is len(alarms_on(day)); ValueError from thermometer passes through for any other day
demo: print the alarms of the second day and then those of the fourth day, each as the word frost or heat, separated by a space
expect: frost heat

## heaters (uses thermometer)
Works out how long the greenhouse heater runs on a day: an hour and a half for each of the three temperatures that is below 10 degrees.
interface: Python module heaters.py, `heater_minutes(day: int) -> int`, day is 1-based (1 to 5), returns the heater's running time that day as an int in minutes (90 for each temperature strictly below 10 degrees, 0 if none); ValueError from thermometer passes through for any other day
demo: print how long the heater runs on the third day, in minutes
expect: 90

## nights (uses thermometer)
Looks at the night that follows a day. `night_drop` tells how far the temperature fell from the evening of that day to the morning of the next one.
interface: Python module nights.py, `night_drop(day: int) -> int`, day is the 1-based day before the night (1 to 4), returns evening of that day minus morning of day + 1 as an int in tenths of a degree, positive when it got colder and negative when it got warmer; ValueError from thermometer passes through for any other day, including 5, which has no next morning
demo: print how far the temperature fell in the night that follows the first day, in tenths of a degree
expect: 95

## trends (uses averages)
Compares a day with the day before in one word: warmer when its average is at least 5 degrees higher, colder when it is at least 5 degrees lower, and same otherwise. The first day is always same.
interface: Python module trends.py, `trend(day: int) -> str`, day is 1-based (1 to 5), returns the lowercase string "warmer", "colder" or "same" comparing the day's average with that of the day before (a difference of exactly 5 degrees counts as warmer or colder), and trend(1) == "same"; raises ValueError for any other day
demo: print the words for the second, the third and the fifth day, in that order, separated by spaces
expect: colder warmer same

## summaries (uses averages, spreads, sirens, heaters)
`summary` puts a day into five numbers: the average, the coldest and the warmest temperature, how many alarms went off, and how long the heater ran.
interface: Python module summaries.py, `summary(day: int) -> tuple[int, int, int, int, int]`, day is 1-based (1 to 5), returns (average, coldest, warmest, alarm count, heater time) in that order, with the three temperatures as ints in tenths of a degree and the heater time as an int in minutes; ValueError from thermometer passes through for any other day
demo: print the five numbers of the second day in that order, separated by spaces, with temperatures in tenths of a degree and the time in minutes
expect: 45 15 90 1 270
