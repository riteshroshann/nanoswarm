# chess
The yearly tournament of a chess club, in which each of the four players meets every other player once.

## roster
Holds the players in the order in which they signed up, each with a rating: ada 1850, ben 1720, cleo 1990, dan 1640. `names` gives the players and `rating` gives the rating of one of them.
interface: Python module `roster.py`; `names() -> list[str]` returns a new list of the lowercase names in sign-up order `["ada", "ben", "cleo", "dan"]`; `rating(name: str) -> int` returns that player's rating, e.g. `rating("ada") == 1850`
demo: print the name of the player who signed up third and the rating of that player, separated by a space
expect: cleo 1990

## pairings (uses roster)
Says who plays whom in each of the three rounds, going by the order of signing up. In round one the first player meets the fourth and the second meets the third, in round two the third meets the first and the fourth meets the second, and in round three the first meets the second and the third meets the fourth. The player named first in each game has the white pieces, and `games` gives the games of a round.
interface: Python module `pairings.py`; `games(round_no: int) -> list[tuple[str, str]]` takes the round counted from 1 (1, 2 or 3) and returns its two games in pairing order as `(white_name, black_name)`, e.g. `games(1) == [("ada", "dan"), ("ben", "cleo")]`
demo: print who has white and who has black in the second game of round two, separated by a space
expect: dan ben

## scoresheets (uses pairings)
Holds how the games ended, in the order of the pairings. In round one white won the first game and the second was a draw, in round two black won the first game and white the second, and in round three black won the first game and white the second. `winner` tells who won a game.
interface: Python module `scoresheets.py`; `winner(round_no: int, game_no: int) -> str | None` takes the round counted from 1 (1 to 3) and the game within that round counted from 1 (1 or 2, so game_no is the index in `pairings.games(round_no)` plus 1) and returns the winner's lowercase name (not a colour), or `None` for a draw
demo: print the name of the winner of the first game of round two
expect: ada

## scoring (uses pairings, scoresheets)
Adds up the score of a player over all three rounds. A win is worth one point, a draw half a point and a loss nothing. `score` gives the total.
interface: Python module `scoring.py`; `score(name: str) -> int` returns the player's total over all three rounds as an int in HALF POINTS (win = 2, draw = 1, loss = 0), so callers divide by 2 to get points
demo: print the score of ben, counted in half points
expect: 3

## placings (uses roster, scoring)
Puts the players in their final order. The one with the most points wins, and of two players with the same points the one with the higher rating is ahead.
interface: Python module `placings.py`; `placings() -> list[str]` returns a new list of all four lowercase names from the winner to the last, ties already broken by higher rating, so a player's place is the list index plus 1
demo: print the names of all players from the winner to the last, separated by spaces
expect: ada cleo ben dan

## cashbox (uses roster)
Works out the money that the entry fees bring in. Every player pays 20.00, but those with a rating below 1700 pay half.
interface: Python module `cashbox.py`; `total() -> int` returns the entry fees of all players together as an int in CENTS (a 20.00 fee counts as 2000)
demo: print the money from all players together in cents
expect: 7000

## awards (uses placings, cashbox)
Shares out all the money from the entry fees. The winner gets 50 percent of it, second place 30 percent, third place 20 percent and last place nothing. Other modules ask how much a player gets.
interface: Python module `awards.py`; `prize(name: str) -> int` takes a lowercase player name (not a place) and returns that player's prize as an int in CENTS, 0 for last place, so callers use `// 100` to get whole dollars
demo: print the prize of cleo in cents
expect: 2100

## bulletins (uses placings, scoring, awards)
Writes the final table for the notice board, with one line for each player from the winner to the last. A line has the place, the name, the points with one digit after the decimal point, and the prize in whole dollars without a sign, with a space between them.
interface: Python module `bulletins.py`; `lines() -> list[str]` returns the four table lines from the winner to the last, without newlines, each `"<place> <name> <points> <prize>"` with place counted from 1, lowercase name, points with one decimal digit and prize in whole dollars without a sign, separated by single spaces (format example, not a real result: `"1 eve 2.5 40"`); it prints nothing on import or call
demo: print the line of cleo
expect: 2 cleo 1.5 21
