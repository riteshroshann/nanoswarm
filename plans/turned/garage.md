# garage
A parking garage that hands out tickets, charges for the time a car stays and counts the money at the end of the day.

## clocks
Times of day are written like 9:40 or 17:05, and every car comes and goes on the same day. `span` tells how much time passes from one time to a later one, and `before` tells whether one time is earlier than another.
interface: span(start, end) takes two strings like "9:40" and returns the minutes between them as an int; before(first, second) takes two such strings and returns True if first is earlier
demo: print how many minutes pass from 9:40 to 11:05
expect: 85

## building
Knows the parking places on the three levels: 2 on the lowest level, 5 on the middle one and 8 on the top one, all free in the morning. Other modules ask how many places are free on a level, take one there and give one back.
interface: free(level) returns how many places are free; take(level) takes one; give_back(level) gives one back; levels are 0, 1 and 2 from the lowest up
demo: take two places on the middle level and give one of them back, then print how many places are free there
expect: 4

## entrance (uses clocks, building)
Lets cars in from 6:00 on and before 22:00. A car that arrives gets a place on the lowest level that has one free, and a ticket that remembers its plate, its time of arrival and its level, which other modules look up later. A car that comes outside these hours, or when every level is full, gets no ticket and no place.
interface: enter(plate, time) takes a time like "9:40" and returns the ticket number as an int, or None if the car is not let in; lookup(ticket) returns a tuple (plate, time of arrival, level), with levels 0, 1 and 2 from the lowest up
demo: four cars arrive, at 5:30, 9:00, 9:10 and 9:20; print how many places are then free on the lowest and on the middle level, separated by a space
expect: 0 4

## tariffs
`price` tells what a stay of a given length costs: 3.00 for every hour, where a started hour counts as a whole one, but never more than 20.00.
interface: price(minutes) takes the length of the stay in minutes and returns the price in cents as an int
demo: print the price in cents of a stay of 2 hours and 10 minutes
expect: 900

## membership
Some cars belong to members, who pay less: 25 percent less for the car with plate KA10 and 50 percent less for the car with plate MB77. All other cars pay the full price. `reduction` tells how much less a car pays.
interface: reduction(plate) returns the percentage as an int, such as 25, and 0 for a car that pays the full price
demo: print the reduction for KA10 as a number between 0 and 1
expect: 0.25

## charges (uses clocks, entrance, tariffs, membership)
`charge` works out what the driver has to pay for a ticket when the car leaves at a given time: the price of the whole stay, made smaller by the reduction for that car.
interface: charge(ticket, time) takes the ticket number and the time of leaving like "11:55" and returns the money to pay in cents as an int
demo: KA10 arrives at 9:40; print what it has to pay in cents when it leaves at 11:55
expect: 675

## cashier (uses building, entrance, charges)
A car leaves through here: the driver pays what the ticket costs at that time, the payment is written down and the place of the car is free again. Each ticket is paid once. Other modules can ask which tickets were paid and how much was paid for each.
interface: leave(ticket, time) takes a time like "11:55" and returns the money paid in cents as an int; payments() returns a dict from ticket number to money paid in cents
demo: KA10 arrives at 9:40 and ZZ99 at 10:00, then KA10 leaves at 11:55; print what KA10 paid in cents and how many places are then free on the lowest level, separated by a space
expect: 675 1

## bookkeeping (uses clocks, entrance, cashier)
Splits the money paid so far today in two: the money from cars that arrived before 12:00, and the money from all the others.
interface: takings() returns a tuple of two ints in cents, first the money from cars that arrived before 12:00, then the rest
demo: KA10 stays from 9:40 to 11:55, ZZ99 from 10:00 to 13:30 and MB77 from 12:00 to 20:00, and all of them pay; print the money from cars that arrived before 12:00 and the money from the others in cents, separated by a space
expect: 1875 1000
