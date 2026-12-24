# dungeon
A tiny text adventure in which a hero walks through nine rooms, picks things up and fights.

## floorplan
The dungeon is a square of nine rooms. From left to right, the top row is library, hall, gate, the middle row is kitchen, well, crypt and the bottom row is cellar, chapel, tower. `room` tells which room is at a given spot, or that the spot lies outside the square.
interface: room(row, column) returns the name of the room, with both counted from 0 at the top left, or None outside the square
demo: print the name of the room in the middle row on the right
expect: crypt

## armory
Describes the things a hero can find. A sword adds 5 points to a blow and is worth 30 coins, a dagger adds 2 and is worth 12, a ring adds nothing and is worth 50, a candle adds nothing and is worth 3. `power` tells what a thing adds to a blow and `value` tells what it is worth.
interface: power(thing) returns the points it adds as an int; value(thing) returns its worth in coins as an int
demo: print what a sword adds to a blow and what a ring is worth in coins, separated by a space
expect: 5 50

## bestiary
Describes the monsters. A rat with 6 health and 2 strength lives in the kitchen, an ogre with 18 health and 4 strength in the crypt, a ghost with 10 health and 3 strength in the tower. Other modules ask which monster lives in a room, if any, and what it is like.
interface: monster(room) takes the name of a room and returns a tuple (name, health, strength), or None if no monster lives there
demo: print the hit points and the strength of the monster in the crypt, separated by a space
expect: 18 4

## explorer
Keeps track of the hero: the spot where he stands, his health and the things in his bag. He starts in the top right corner with 20 health and an empty bag, and his health never drops below 0. Other modules read all three and change them as the game goes on.
interface: spot() returns (row, column), both counted from 0 at the top left; move_to(row, column) puts him there; health() returns an int; hurt(points) takes points off his health; bag() returns the list of names of his things; add(thing) puts one in the bag
demo: the hero loses 3 health and gets a sword; print his health and how many things are in his bag, separated by a space
expect: 17 1

## walking (uses floorplan, explorer)
`walk` moves the hero one room to the north, south, east or west, where north is the top of the square and east is the right. If there is no room on that side he stays where he is. It tells which room he is in afterwards.
interface: walk(direction) takes "north", "south", "east" or "west" and returns the name of the room he is in afterwards
demo: the hero walks east, south, south and west; print the name of the room he is in
expect: chapel

## looting (uses explorer, walking)
Lets the hero walk one room in a direction and puts everything that lies in the room he is in afterwards into his bag. At the start a dagger lies in the hall, a sword in the crypt, and a ring and a candle in the tower. Once picked up, a thing no longer lies there.
interface: explore(direction) takes "north", "south", "east" or "west", walks and picks up, and returns nothing
demo: the hero goes south, south and north and picks up what he finds on the way; print how many things are in his bag
expect: 3

## combat (uses floorplan, armory, bestiary, explorer)
`fight` lets the hero fight the monster in the room he is in. They take turns, the hero first, until one of them has no health left: a blow of the hero takes 2 points, plus what the strongest single thing in his bag adds, and a blow of the monster takes as many points as its strength. In a room without a monster nothing happens, and a monster is back at full health for every new fight.
interface: fight() plays the whole fight, takes the points off the health of the hero and returns True if he is still alive
demo: give the hero a sword and put him in the crypt, let him fight, then print his health
expect: 12

## scoring (uses armory, explorer, looting, combat)
Plays a whole game from a list of directions. At each step the hero goes one room in that direction, picks up what lies there and then fights. The final score is the worth in coins of everything in his bag plus 10 for every point of health he has left, but if he dies, the game stops at once and the score is 0.
interface: play(directions) takes a list of "north", "south", "east" and "west" and returns the score as an int
demo: play a game with the directions south, south and west, then print the score
expect: 173
