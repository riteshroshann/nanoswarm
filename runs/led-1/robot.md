# robot
A robot vacuum that cleans one room, square by square.

## floorplan
The room is a grid of squares, four rows of five. Furniture stands on the fourth square of the top row and on the second square of the third row from the top. `is_free` tells whether the robot can stand on a square, and nothing outside the room is free.
interface: Python module `floorplan.py`; constants `ROWS = 4` and `COLS = 5` (ints); `is_free(row: int, col: int) -> bool`, row and col counted from 0 at the top left, row first, any ints accepted, False for furniture (0,3) and (2,1) and for anything outside the room; importing prints nothing, the demo runs only under `if __name__ == "__main__":` (same for every module below).
demo: print how many squares are free in the top row and how many in the whole room, separated by a space
expect: 4 18

## movement (uses floorplan)
Follows the robot through a run. A run is a series of letters, U, D, L and R for one square up, down, left and right, and it always starts on the top left square. A step onto a square that is not free is skipped and the robot stays where it is.
interface: Python module `movement.py`; `follow(run: str) -> list[tuple[int, int]]`, run is a string of uppercase U, D, L, R (may be empty), returns the 0-based (row, col) squares the robot stands on in order, beginning with the start (0, 0) and with one more entry per letter, a skipped step repeating the current square, so the list has len(run) + 1 entries, may contain duplicates, and its last entry is the end square (0-based; only the demo adds 1).
demo: follow the run RRRDRRD and print the row and then the column of the square where the robot ends, both counted from 1 at the top left, separated by a space
expect: 3 5

## dustiness (uses floorplan)
Holds how much dust lies on the floor before a run: 5 grams on every free square of the rightmost column and 2 grams on every other free square. `dust_on` looks up one square, and there is no dust where the robot cannot stand.
interface: Python module `dustiness.py`; `dust_on(row: int, col: int) -> int`, row and col 0-based as in floorplan, any ints accepted, returns grams of dust before a run: 5 on free squares of the last column (col 4), 2 on other free squares, 0 on furniture or outside the room.
demo: print how many grams of dust lie in the whole room
expect: 48

## cleaning (uses movement, dustiness)
Works out what a run achieves: how many different squares the robot cleans and how much dust it picks up. It cleans every square it stands on, the starting square too, and coming back to a square picks up nothing more. Every run finds the room as dusty as before the first one.
interface: Python module `cleaning.py`; `clean(run: str) -> tuple[int, int]`, run string as in movement, returns `(squares, dust)` in that order: number of different squares cleaned including the start, and total grams picked up with each square counted once, not capped by the dustbin or the battery; stateless, every call starts from the fully dusty room.
demo: print the number of different squares cleaned and the grams of dust picked up in the run RRRDRRD, separated by a space
expect: 7 20

## batteries (uses cleaning)
Every run starts with a full battery, and each different square cleaned uses up eight percent of a full battery. `battery_left` tells how much is left at the end of a run, never less than nothing.
interface: Python module `batteries.py`; `battery_left(run: str) -> int`, run string as in movement, returns the whole percent (0 to 100) of a full battery left at the end of the run, i.e. max(0, 100 - 8 * different squares cleaned); stateless.
demo: print how much battery is left after the run RRRDRRD, as a whole number of percent
expect: 44

## dustbins (uses cleaning)
Every run starts with an empty dustbin, which has room for 20 grams of dust. Other modules ask how full it is at the end of a run, and it is never more than full.
interface: Python module `dustbins.py`; `bin_fill(run: str) -> int`, run string as in movement, returns how full the dustbin is at the end of the run as a whole percent (0 to 100, not grams and not a fraction), i.e. min(100, 5 * grams picked up); stateless.
demo: print how full the dustbin is after the run RRDRR, as a whole number of percent
expect: 75

## reports (uses batteries, dustbins)
Tells what the robot needs after a run. `verdict` is one word: charge when less than half of the battery is left, empty when the dustbin is at least three quarters full, both when both are true, and fine when neither is.
interface: Python module `reports.py`; `verdict(run: str) -> str`, run string as in movement, returns exactly one of the lowercase strings `"charge"` (battery_left < 50 only), `"empty"` (bin_fill >= 75 only), `"both"` (both true) or `"fine"` (neither); returns the word and prints nothing.
demo: print the verdicts on the runs RD, DDDRRR, RRDRR and RRRDRRD, in that order, separated by spaces
expect: fine charge empty both

## caretaker (uses reports)
Goes through several runs in the order given and stops at the first one after which the robot needs something. It counts the runs before that one, or all of them if the robot never needs anything.
interface: Python module `caretaker.py`; `runs_before_stop(runs: list[str]) -> int`, runs is a list of run strings as in movement, returns the number of runs before the first one whose verdict is not `"fine"`, not counting that run itself, or len(runs) if all are fine (0 for an empty list); each run is judged independently with a full battery, empty dustbin and fully dusty room.
demo: go through the runs RD, DD, RRDRR and DR in that order, then print the count as one number
expect: 2
