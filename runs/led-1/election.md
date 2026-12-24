# election
The count of a village election.

## roster
Holds the candidates and the party each one stands for: Ada for Red, Ben for Blue, Cleo for Green, Dan for Red. Other modules need to know who the candidates are and which party each belongs to.
interface: Python module `roster.py`; `CANDIDATES: dict[str, str]` maps candidate name to party name, exactly `{"Ada": "Red", "Ben": "Blue", "Cleo": "Green", "Dan": "Red"}` in this order; read-only for callers; importing prints nothing (the demo runs only under `if __name__ == "__main__"`).
demo: print the party of Cleo
expect: Green

## ballotbox
Holds the nine ballots, each with a first, a second and a third choice. Four ballots say Ada, Ben, Cleo in that order, three say Ben, Cleo, Dan and two say Dan, Cleo, Ben. `count` tells how many ballots have a certain candidate at a certain choice.
interface: Python module `ballotbox.py`; `count(candidate: str, choice: int) -> int` returns how many ballots have the candidate (name as in "Ada") at that choice, where choice is 1 for first, 2 for second, 3 for third; returns 0 if there are none; importing prints nothing (demo only under `__main__`).
demo: print how many ballots have Cleo as their second choice
expect: 5

## tellers (uses ballotbox)
Works out the score of a candidate: three points for every ballot that has them as first choice, two for every second choice and one for every third choice.
interface: Python module `tellers.py`; `score(candidate: str) -> int` returns the total points of the candidate (name as in "Ada"), 0 for a name on no ballot; importing prints nothing (demo only under `__main__`).
demo: print the score of Ben
expect: 19

## scoreboard (uses roster, tellers)
Adds up the scores of the candidates of each party. `share` tells which part of all the points a party has.
interface: Python module `scoreboard.py`; `share(party: str) -> fractions.Fraction` returns the party's exact part of all points as a fraction from 0 to 1 (not a percentage, not rounded), with party as in "Red"; callers multiply first and then round down with `int()`; importing prints nothing (demo only under `__main__`).
demo: print the part of all the points that Red has in percent, rounded down to a whole number
expect: 38

## chamber (uses roster, scoreboard)
Shares out the 10 places in the village council with `seats`. Each party gets the same part of the 10 places as it has of all points, rounded down to a whole number, and the places left over all go to the party with the most points.
interface: Python module `chamber.py`; `seats() -> dict[str, int]` takes no arguments and returns a new dict from every party name ("Red", "Blue", "Green", in this order) to its final number of places, leftovers included, summing to 10; importing prints nothing (demo only under `__main__`).
demo: print the places of Red, Blue and Green in this order, separated by spaces
expect: 5 3 2

## townhall
Holds the people who may vote. They are known by their voter numbers, 101 up to and including 112. Other modules ask whether a voter number is on the list and how many people are on it.
interface: Python module `townhall.py`; `is_voter(number: int) -> bool` tells whether the voter number is on the list, and `voter_count() -> int` returns how many people are on the list; importing prints nothing (demo only under `__main__`).
demo: print how many people are on the list, then how many of the numbers 100, 101 and 112 are on it, separated by a space
expect: 12 2

## polling (uses townhall)
Keeps track of who has come to vote. `arrive` notes that a voter has come, and `turnout` tells which part of the people on the list have come so far. Someone who comes twice counts once, and someone who is not on the list does not count.
interface: Python module `polling.py`; `arrive(number: int) -> None` records one voter in state shared across the module, starting empty in each process, and silently ignores repeats and numbers not on the list (never raises for them); `turnout() -> fractions.Fraction` returns the exact part of the listed people who have come so far, from 0 to 1 (not a percentage, not rounded); importing prints nothing and records no arrivals (demo only under `__main__`).
demo: voters 101, 102, 103, 102 and 200 come in this order; print the turnout in percent, as a whole number
expect: 25

## bulletin (uses chamber, polling)
Announces the winner, which is the party with the most places in the council, together with its number of places. If less than half of the people who may vote have come, the winner is nobody, with 0 places.
interface: Python module `bulletin.py`; `winner() -> tuple[str, int]` takes no arguments and returns (party name, its number of places) based on the arrivals recorded through `polling.arrive` at the moment of the call, or `("nobody", 0)` if turnout is less than one half (exactly one half is enough for a winner); nothing is cached, so call it again after more arrivals; importing prints nothing and records no arrivals (demo only under `__main__`).
demo: voters 101 up to and including 105 come; print the winner, as a party or the word nobody, and its number of places; then voters 106 up to and including 109 come too; print both again, all separated by spaces
expect: nobody 0 Red 5
