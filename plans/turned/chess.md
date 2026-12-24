# chess
The yearly tournament of a chess club, in which each of the four players meets every other player once.

## roster
Holds the players in the order in which they signed up, each with a rating: ada 1850, ben 1720, cleo 1990, dan 1640. `names` gives the players and `rating` gives the rating of one of them.
interface: names() returns the names as a list in the order of signing up; rating(player) returns the rating as an int
demo: print the name of the player who signed up third and the rating of that player, separated by a space
expect: cleo 1990

## pairings (uses roster)
Says who plays whom in each of the three rounds, going by the order of signing up. In round one the first player meets the fourth and the second meets the third, in round two the third meets the first and the fourth meets the second, and in round three the first meets the second and the third meets the fourth. The player named first in each game has the white pieces, and `games` gives the games of a round.
interface: games(number) takes the round as 1, 2 or 3 and returns a list of (white, black) pairs of names, in the order of the plan
demo: print who has white and who has black in the second game of round two, separated by a space
expect: dan ben

## scoresheets (uses pairings)
Holds how the games ended, in the order of the pairings. In round one white won the first game and the second was a draw, in round two black won the first game and white the second, and in round three black won the first game and white the second. `winner` tells who won a game.
interface: winner(number, game) takes the round as 1, 2 or 3 and the game as 1 or 2, and returns the name of the winner, or None for a draw
demo: print the name of the winner of the first game of round two
expect: ada

## scoring (uses pairings, scoresheets)
Adds up the score of a player over all three rounds. A win is worth one point, a draw half a point and a loss nothing. `score` gives the total.
interface: score(player) returns the total in half points as an int, so 2 for a win and 1 for a draw
demo: print the score of ben, counted in half points
expect: 3

## placings (uses roster, scoring)
Puts the players in their final order. The one with the most points wins, and of two players with the same points the one with the higher rating is ahead.
interface: ranking() returns the names as a list, the winner first
demo: print the names of all players from the winner to the last, separated by spaces
expect: ada cleo ben dan

## cashbox (uses roster)
Works out the money that the entry fees bring in. Every player pays 20.00, but those with a rating below 1700 pay half.
interface: total() returns the money from all players together in cents as an int
demo: print the money from all players together in cents
expect: 7000

## awards (uses placings, cashbox)
Shares out all the money from the entry fees. The winner gets 50 percent of it, second place 30 percent, third place 20 percent and last place nothing. Other modules ask how much a player gets.
interface: prize(player) returns the money for that player in cents as an int
demo: print the payout of cleo in cents
expect: 2100

## bulletins (uses placings, scoring, awards)
Writes the final table for the notice board, with one line for each player from the winner to the last. A line has the place, the name, the points with one digit after the decimal point, and the prize in whole dollars without a sign, with a space between them.
interface: table() returns the text, its lines joined by newlines
demo: print the line of cleo
expect: 2 cleo 1.5 21
