# robot
A robot vacuum that cleans one room, square by square.

## floorplan
The room is a grid of squares, four rows of five. Furniture stands on the fourth square of the top row and on the second square of the third row from the top. `is_free` tells whether the robot can stand on a square, and nothing outside the room is free.
interface: is_free(row, column) returns a bool; both are counted from 0, row 0 is the top row and column 0 the leftmost
demo: print how many squares are free in the top row and how many in the whole room, separated by a space
expect: 4 18

## movement (uses floorplan)
Follows the robot through a run. A run is a series of letters, U, D, L and R for one square up, down, left and right, and it always starts on the top left square. A step onto a square that is not free is skipped and the robot stays where it is.
interface: path(run) takes the run as a string and returns the list of squares the robot stands on, in order and with the starting square first, each as (row, column) counted from 0 at the top left
demo: follow the run RRRDRRD and print the row and then the column of the square where the robot ends, both counted from 1 at the top left, separated by a space
expect: 3 5

## dustiness (uses floorplan)
Holds how much dust lies on the floor before a run: 5 grams on every free square of the rightmost column and 2 grams on every other free square. `dust_on` looks up one square, and there is no dust where the robot cannot stand.
interface: dust_on(row, column) returns the dust in grams as an int, 0 where the square is not free; both are counted from 0 at the top left
demo: print how many milligrams of dust lie in the whole room
expect: 48000

## cleaning (uses movement, dustiness)
Works out what a run achieves: how many different squares the robot cleans and how much dust it picks up. It cleans every square it stands on, the starting square too, and coming back to a square picks up nothing more. Every run finds the room as dusty as before the first one.
interface: clean(run) takes the run as a string and returns (squares, grams), two ints
demo: print the number of different squares cleaned and the grams of dust picked up in the run RRRDRRD, separated by a space
expect: 7 20

## batteries (uses cleaning)
Every run starts with a full battery, and each different square cleaned uses up eight percent of a full battery. `battery_left` tells how much is left at the end of a run, never less than nothing.
interface: battery_left(run) takes the run as a string and returns what is left as an int from 0 to 100, in percent
demo: print how much battery is left after the run RRRDRRD, as a whole number of percent
expect: 44

## dustbins (uses cleaning)
Every run starts with an empty dustbin, which has room for 20 grams of dust. Other modules ask how full it is at the end of a run, and it is never more than full.
interface: fullness(run) takes the run as a string and returns how full the dustbin is as an int from 0 to 100, in percent
demo: print how full the dustbin is after the run RRDRR, as a whole number of percent
expect: 75

## reports (uses batteries, dustbins)
Tells what the robot needs after a run. `verdict` is one word: charge when less than half of the battery is left, empty when the dustbin is at least three quarters full, both when both are true, and fine when neither is.
interface: verdict(run) takes the run as a string and returns "charge", "empty", "both" or "fine"
demo: print the verdicts on the runs RD, DDDRRR, RRDRR and RRRDRRD, in that order, separated by spaces
expect: fine charge empty both

## caretaker (uses reports)
Goes through several runs in the order given and stops at the first one after which the robot needs something. It counts the runs before that one, or all of them if the robot never needs anything.
interface: runs_before_help(runs) takes a list of runs, each a string, and returns the count as an int
demo: go through the runs RD, DD, RRDRR and DR in that order, then print the count as one number
expect: 2
