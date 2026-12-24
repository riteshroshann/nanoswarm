# trains
The information desk of a small railway.

## walkways
Holds how many minutes it takes to walk from one platform to another at each station: Arden 3, Brook 8, Corby 5, Dale 4. Other modules look up the walk by the name of the station.
interface: walk(station) returns the walk in minutes as an int
demo: print the walk at Brook in seconds
expect: 480

## noticeboard
Holds the trains of the day. Train 1 leaves Arden at 8:05 and reaches Brook at 8:50, train 2 leaves Brook at 8:55 and reaches Corby at 9:25, train 3 leaves Brook at 9:00 and reaches Corby at 9:40, train 4 leaves Arden at 8:20 and reaches Corby at 10:05, train 5 leaves Corby at 10:20 and reaches Dale at 10:50. Other modules go through all the trains and look up where and when each one leaves and arrives.
interface: numbers() returns the train numbers as a list of ints; train(number) returns a tuple (origin, departure, destination, arrival), both times in minutes since midnight as ints
demo: print how many trains leave from Brook
expect: 2

## stopwatch (uses noticeboard)
Works out how long a train is on its way, from leaving to arriving. The function is `duration`.
interface: duration(number) takes a train number and returns minutes as an int
demo: print in minutes how long train 4 is on its way
expect: 105

## transfers (uses walkways, noticeboard)
Works out with `wait` how long a passenger waits between two trains, from the arrival of the first to the departure of the second. The change is only possible if the second train leaves from the station that the first one reaches, and if the time between them is at least as long as the walk between platforms there.
interface: wait(first, second) takes two train numbers and returns the minutes between them as an int, or None if the change is not possible
demo: print the wait in minutes when changing from train 1 to train 3
expect: 10

## planner (uses noticeboard, stopwatch, transfers)
Finds the quickest trip from one station to another: which trains to take and how long the whole trip lasts from leaving to arriving, with the wait between trains included. A trip is either one train or two trains with a possible change between them, and the quickest one is the one that lasts the shortest.
interface: quickest(origin, destination) returns a tuple (trains, minutes): the train numbers as a list in the order they are taken, and the length of the trip in minutes as an int
demo: for the quickest trip from Arden to Corby, print the numbers of the trains in the order they are taken and then the length of the trip in minutes, all separated by spaces
expect: 1 3 95

## tariffs (uses planner)
Sets the price of going from one station to another by the quickest trip: 1.50 for each train taken plus 0.04 for each minute the trip lasts. The function is `fare`.
interface: fare(origin, destination) returns the price in cents as an int
demo: print the fare from Arden to Corby in cents
expect: 680

## railcards
Holds the cards that make travel cheaper: a student card takes 25 percent off the fare and a senior card takes 40 percent off. Other modules ask for the `discount` of a card.
interface: discount(card) takes "student", "senior" or None for no card, and returns the percentage as a whole number, such as 25, or 0 for None
demo: print the discount of a senior card as a number between 0 and 1
expect: 0.4

## ticketing (uses tariffs, railcards)
Sells tickets and keeps count of the money taken so far. A ticket costs the fare minus the discount of the passenger's card, rounded down to a whole cent, and a passenger without a card pays the full fare.
interface: sell(origin, destination, card=None) sells one ticket and returns its price in cents as an int; takings() returns the money taken so far in cents as an int
demo: sell a ticket from Arden to Corby without a card and one from Brook to Dale with a student card, then print the money taken in cents
expect: 1235
