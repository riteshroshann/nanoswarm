# robot
A robot vacuum that cleans one room, square by square.

## floorplan
The room is a grid of squares, four rows of five. Furniture stands on the fourth square of the top row and on the second square of the third row from the top. `is_free` tells whether the robot can stand on a square, and nothing outside the room is free.
interface: Python module `floorplan.py`; constants `ROWS = 4` and `COLS = 5`; `is_free(row: int, col: int) -> bool`, with row and col counted from 0 at the top left (row grows downward, col grows rightward); any ints are accepted, and furniture and anything outside the room, negatives included, give False.
demo: print how many squares are free in the top row and how many in the whole room, separated by a space
expect: 4 18

## movement (uses floorplan)
Follows the robot through a run. A run is a series of letters, U, D, L and R for one square up, down, left and right, and it always starts on the top left square. A step onto a square that is not free is skipped and the robot stays where it is.
interface: Python module `movement.py`; `path(run: str) -> list[tuple[int, int]]` takes a string of uppercase U, D, L, R (may be empty) and returns the (row, col) squares, counted from 0, that the robot stands on, in order: first the start (0, 0), then one entry per successful step; skipped steps add no entry, revisited squares appear again, and the last entry is where the robot ends.
demo: follow the run RRRDRRD and print the row and then the column of the square where the robot ends, both counted from 1 at the top left, separated by a space
expect: 3 5

## dustiness (uses floorplan)
Holds how much dust lies on the floor before a run: 5 grams on every free square of the rightmost column and 2 grams on every other free square. `dust_on` looks up one square, and there is no dust where the robot cannot stand.
interface: Python module `dustiness.py`; `dust_on(row: int, col: int) -> int` returns the grams of dust on a square before a run, with row and col counted from 0 at the top left; any ints are accepted, and furniture and squares outside the room give 0.
demo: print how many grams of dust lie in the whole room
expect: 48

## cleaning (uses movement, dustiness)
Works out what a run achieves: how many different squares the robot cleans and how much dust it picks up. It cleans every square it stands on, the starting square too, and coming back to a square picks up nothing more. Every run finds the room as dusty as before the first one.
interface: Python module `cleaning.py`; `clean(run: str) -> tuple[int, int]` takes a string of uppercase U, D, L, R (may be empty) and returns `(squares, grams)`: the number of different squares cleaned, start included, and the total grams of dust picked up, not capped by the dustbin's capacity; calls are independent of each other.
demo: print the number of different squares cleaned and the grams of dust picked up in the run RRRDRRD, separated by a space
expect: 7 20

## batteries (uses cleaning)
Every run starts with a full battery, and each different square cleaned uses up eight percent of a full battery. `battery_left` tells how much is left at the end of a run, never less than nothing.
interface: Python module `batteries.py`; `battery_left(run: str) -> int` takes a string of uppercase U, D, L, R (may be empty) and returns the battery left at the end of the run as a whole percent from 0 to 100 (not a fraction), starting from a full battery on every call.
demo: print how much battery is left after the run RRRDRRD, as a whole number of percent
expect: 44

## dustbins (uses cleaning)
Every run starts with an empty dustbin, which has room for 20 grams of dust. Other modules ask how full it is at the end of a run, and it is never more than full.
interface: Python module `dustbins.py`; `bin_fullness(run: str) -> int` takes a string of uppercase U, D, L, R (may be empty) and returns how full the dustbin is at the end of the run as a whole percent from 0 to 100 (not grams or a fraction), capped at 100, starting from an empty dustbin on every call.
demo: print how full the dustbin is after the run RRDRR, as a whole number of percent
expect: 75

## reports (uses batteries, dustbins)
Tells what the robot needs after a run. `verdict` is one word: charge when less than half of the battery is left, empty when the dustbin is at least three quarters full, both when both are true, and fine when neither is.
interface: Python module `reports.py`; `verdict(run: str) -> str` takes a string of uppercase U, D, L, R (may be empty) and returns exactly one of the lowercase strings `"charge"`, `"empty"`, `"both"` or `"fine"`, where `"fine"` means the robot needs nothing.
demo: print the verdicts on the runs RD, DDDRRR, RRDRR and RRRDRRD, in that order, separated by spaces
expect: fine charge empty both

## caretaker (uses reports)
Goes through several runs in the order given and stops at the first one after which the robot needs something. It counts the runs before that one, or all of them if the robot never needs anything.
interface: Python module `caretaker.py`; `count_fine_runs(runs: list[str]) -> int` takes run strings of uppercase U, D, L, R in order and returns how many come before the first one whose verdict is not `"fine"` (that run is not counted), or `len(runs)` if there is none.
demo: go through the runs RD, DD, RRDRR and DR in that order, then print the count as one number
expect: 2
