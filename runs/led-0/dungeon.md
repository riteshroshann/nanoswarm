# dungeon
A tiny text adventure in which a hero walks through nine rooms, picks things up and fights.

## floorplan
The dungeon is a square of nine rooms. From left to right, the top row is library, hall, gate, the middle row is kitchen, well, crypt and the bottom row is cellar, chapel, tower. `room` tells which room is at a given spot, or that the spot lies outside the square.
interface: Python module floorplan.py; `room(row: int, col: int) -> str | None` returns the lowercase room name at that spot, with row 0 = top, row 2 = bottom, col 0 = left, col 2 = right (e.g. `room(0, 2) == "gate"`), or None if the spot lies outside the square (negative numbers included); never raises.
demo: print the name of the room in the middle row on the right
expect: crypt

## armory
Describes the things a hero can find. A sword adds 5 points to a blow and is worth 30 coins, a dagger adds 2 and is worth 12, a ring adds nothing and is worth 50, a candle adds nothing and is worth 3. `power` tells what a thing adds to a blow and `value` tells what it is worth.
interface: Python module armory.py; things are plain lowercase strings "sword", "dagger", "ring", "candle"; `power(thing: str) -> int` returns the points that thing adds to a blow (0 for ring and candle), `value(thing: str) -> int` returns its worth in coins.
demo: print what a sword adds to a blow and what a ring is worth in coins, separated by a space
expect: 5 50

## bestiary
Describes the monsters. A rat with 6 health and 2 strength lives in the kitchen, an ogre with 18 health and 4 strength in the crypt, a ghost with 10 health and 3 strength in the tower. Other modules ask which monster lives in a room, if any, and what it is like.
interface: Python module bestiary.py; `monster_in(room_name: str) -> tuple[str, int, int] | None` returns `(name, health, strength)` of the monster living in the room with that lowercase name, e.g. `("ogre", 18, 4)` for "crypt", or None if no monster lives there; the tuple always holds full health, so callers track damage in their own local variable.
demo: print the health and the strength of the monster in the crypt, separated by a space
expect: 18 4

## explorer
Keeps track of the hero: the spot where he stands, his health and the things in his bag. He starts in the top right corner with 20 health and an empty bag, and his health never drops below 0. Other modules read all three and change them as the game goes on.
interface: Python module explorer.py; class `Hero()` (no arguments, each call gives a fresh independent hero, there is no global hero) with plain attributes `row: int` and `col: int` (start 0 and 2, same coordinates as floorplan.room, assign to them to move him), `health: int` (starts at 20) and `bag: list[str]` (starts empty, holds lowercase thing names, add with `hero.bag.append(thing)`), and method `lose_health(points: int) -> None`, which lowers health but never below 0; always use it to take health away.
demo: the hero loses 3 health and gets a sword; print his health and how many things are in his bag, separated by a space
expect: 17 1

## walking (uses floorplan, explorer)
`walk` moves the hero one room to the north, south, east or west, where north is the top of the square and east is the right. If there is no room on that side he stays where he is. It tells which room he is in afterwards.
interface: Python module walking.py; `walk(hero: explorer.Hero, direction: str) -> str` takes direction "north", "south", "east" or "west" (lowercase), changes hero.row/hero.col by one room or leaves them unchanged if there is no room on that side, and returns the lowercase name of the room he is in afterwards; it does not loot or fight.
demo: the hero walks east, south, south and west; print the name of the room he is in
expect: chapel

## looting (uses explorer, walking)
Lets the hero walk one room in a direction and puts everything that lies in the room he is in afterwards into his bag. At the start a dagger lies in the hall, a sword in the crypt, and a ring and a candle in the tower. Once picked up, a thing no longer lies there.
interface: Python module looting.py; `new_floor() -> dict[str, list[str]]` returns a fresh dict from room name to the things lying there at the start of a game (create one per game and pass the same one to every call), and `loot(hero: explorer.Hero, direction: str, floor: dict[str, list[str]]) -> str` itself calls walking.walk once with direction "north", "south", "east" or "west" (so callers must not also walk), moves everything lying in the resulting room from floor into hero.bag, also if he stayed in place, and returns that room's name; it does not fight.
demo: the hero goes south, south and north and picks up what he finds on the way; print how many things are in his bag
expect: 3

## combat (uses floorplan, armory, bestiary, explorer)
`fight` lets the hero fight the monster in the room he is in. They take turns, the hero first, until one of them has no health left: a blow of the hero takes 2 points, plus what the strongest single thing in his bag adds, and a blow of the monster takes as many points as its strength. In a room without a monster nothing happens, and a monster is back at full health for every new fight.
interface: Python module combat.py; `fight(hero: explorer.Hero) -> None` fights the monster in the room at hero.row/hero.col to the end, hero striking first, a monster that has no health left not striking back, and lowers hero.health in place, so the hero has died exactly if `hero.health == 0` afterwards; does nothing if the room has no monster; monsters are at full health on every call, even if beaten before; hero.bag and position are unchanged.
demo: give the hero a sword and put him in the crypt, let him fight, then print his health
expect: 12

## scoring (uses armory, explorer, looting, combat)
Plays a whole game from a list of directions. At each step the hero goes one room in that direction, picks up what lies there and then fights. The final score is the worth in coins of everything in his bag plus 10 for every point of health he has left, but if he dies, the game stops at once and the score is 0.
interface: Python module scoring.py; `play(directions: list[str]) -> int` plays a whole new game with its own fresh Hero and floor, where each direction is "north", "south", "east" or "west" and each step is one looting.loot followed by one combat.fight (also if the hero stayed in place), and returns the final score: the sum of armory.value over the bag plus 10 * health, or 0 as soon as the hero dies; it prints nothing.
demo: play a game with the directions south, south and west, then print the score
expect: 173
