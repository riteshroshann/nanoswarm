# dungeon
A tiny text adventure in which a hero walks through nine rooms, picks things up and fights.

## floorplan
The dungeon is a square of nine rooms. From left to right, the top row is library, hall, gate, the middle row is kitchen, well, crypt and the bottom row is cellar, chapel, tower. `room` tells which room is at a given spot, or that the spot lies outside the square.
interface: Python module floorplan.py; `room(row: int, col: int) -> str | None` returns the lowercase room name at a spot, or None if it lies outside the square; row 0 is the top (north) and row 2 the bottom, col 0 is the left (west) and col 2 the right (east), so `room(0, 2) == "gate"`; any ints are allowed, negative ones are outside.
demo: print the name of the room in the middle row on the right
expect: crypt

## armory
Describes the things a hero can find. A sword adds 5 points to a blow and is worth 30 coins, a dagger adds 2 and is worth 12, a ring adds nothing and is worth 50, a candle adds nothing and is worth 3. `power` tells what a thing adds to a blow and `value` tells what it is worth.
interface: Python module armory.py; things are the lowercase strings "sword", "dagger", "ring", "candle"; `power(thing: str) -> int` returns the points it adds to a blow (without the hero's base 2) and `value(thing: str) -> int` its worth in coins; any other string raises KeyError.
demo: print what a sword adds to a blow and what a ring is worth in coins, separated by a space
expect: 5 50

## bestiary
Describes the monsters. A rat with 6 health and 2 strength lives in the kitchen, an ogre with 18 health and 4 strength in the crypt, a ghost with 10 health and 3 strength in the tower. Other modules ask which monster lives in a room, if any, and what it is like.
interface: Python module bestiary.py; `monster(room: str) -> tuple[str, int, int] | None` takes a lowercase room name and returns `(name, health, strength)` with full health, e.g. `("ogre", 18, 4)` for "crypt", or None if no monster lives there; it keeps no state, so callers track the damage in a fight themselves.
demo: print the health and the strength of the monster in the crypt, separated by a space
expect: 18 4

## explorer
Keeps track of the hero: the spot where he stands, his health and the things in his bag. He starts in the top right corner with 20 health and an empty bag, and his health never drops below 0. Other modules read all three and change them as the game goes on.
interface: Python module explorer.py holding the one hero as module state; `position() -> tuple[int, int]` returns (row, col) as in floorplan, starting at (0, 2); `move_to(row: int, col: int) -> None` sets the spot without checking it; `health() -> int` starts at 20; `lose_health(points: int) -> None` subtracts points, stopping at 0; `bag() -> list[str]` returns a copy of the bag's lowercase thing names, starting empty; `add_to_bag(thing: str) -> None` adds one thing; `reset() -> None` restores the starting spot, health and empty bag; call these as `explorer.f()` after `import explorer`.
demo: the hero loses 3 health and gets a sword; print his health and how many things are in his bag, separated by a space
expect: 17 1

## walking (uses floorplan, explorer)
`walk` moves the hero one room to the north, south, east or west, where north is the top of the square and east is the right. If there is no room on that side he stays where he is. It tells which room he is in afterwards.
interface: Python module walking.py; `walk(direction: str) -> str` takes "north", "south", "east" or "west" (lowercase, else ValueError), moves the hero in explorer one room that way or leaves him in place if there is no room there, and returns the lowercase name of the room he is in afterwards; it neither loots nor fights.
demo: the hero walks east, south, south and west; print the name of the room he is in
expect: chapel

## looting (uses explorer, walking)
Lets the hero walk one room in a direction and puts everything that lies in the room he is in afterwards into his bag. At the start a dagger lies in the hall, a sword in the crypt, and a ring and a candle in the tower. Once picked up, a thing no longer lies there.
interface: Python module looting.py, holding what still lies in the rooms as module state; `loot(direction: str) -> list[str]` calls `walking.walk(direction)` itself (so callers must not walk too), moves everything lying in the room the hero is in afterwards into explorer's bag, even if he could not move, and returns the things just picked up (possibly []); `reset() -> None` puts all things back in their starting rooms but does not touch explorer; it never fights.
demo: the hero goes south, south and north and picks up what he finds on the way; print how many things are in his bag
expect: 3

## combat (uses floorplan, armory, bestiary, explorer)
`fight` lets the hero fight the monster in the room he is in. They take turns, the hero first, until one of them has no health left: a blow of the hero takes 2 points, plus what the strongest single thing in his bag adds, and a blow of the monster takes as many points as its strength. In a room without a monster nothing happens, and a monster is back at full health for every new fight.
interface: Python module combat.py; `fight() -> None` fights the monster in the hero's current room to the end, hero striking first, and takes the damage from the hero through explorer, so afterwards `explorer.health()` is 0 if he died and above 0 if he won; it does nothing if the room has no monster or the hero's health is already 0; monsters are never removed, so each call is a new fight against full health.
demo: give the hero a sword and put him in the crypt, let him fight, then print his health
expect: 12

## scoring (uses armory, explorer, looting, combat)
Plays a whole game from a list of directions. At each step the hero goes one room in that direction, picks up what lies there and then fights. The final score is the worth in coins of everything in his bag plus 10 for every point of health he has left, but if he dies, the game stops at once and the score is 0.
interface: Python module scoring.py; `play(directions: list[str]) -> int` first calls `explorer.reset()` and `looting.reset()` so every game starts fresh, then for each lowercase direction ("north", "south", "east", "west") calls `looting.loot(direction)` and then `combat.fight()`, and returns the final score, or 0 as soon as the hero's health is 0; it does not fight or loot in the starting room before the first step, returns 200 for an empty list, and prints nothing.
demo: play a game with the directions south, south and west, then print the score
expect: 173
