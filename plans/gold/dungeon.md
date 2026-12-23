```python
# floorplan.py
ROOMS = [["library", "hall", "gate"], ["kitchen", "well", "crypt"], ["cellar", "chapel", "tower"]]


def room(row, column):
    return ROOMS[row][column] if row in range(3) and column in range(3) else None
```

```python
# demo_floorplan.py
import floorplan

print(floorplan.room(1, 2))
```

```python
# armory.py
THINGS = {"sword": (5, 30), "dagger": (2, 12), "ring": (0, 50), "candle": (0, 3)}


def power(thing):
    return THINGS[thing][0]


def value(thing):
    return THINGS[thing][1]
```

```python
# demo_armory.py
import armory

print(armory.power("sword"), armory.value("ring"))
```

```python
# bestiary.py
MONSTERS = {"kitchen": ("rat", 6, 2), "crypt": ("ogre", 18, 4), "tower": ("ghost", 10, 3)}


def monster(room):
    return MONSTERS.get(room)
```

```python
# demo_bestiary.py
import bestiary

name, health, strength = bestiary.monster("crypt")
print(health, strength)
```

```python
# explorer.py
HERO = {"spot": (0, 2), "health": 20, "bag": []}


def spot():
    return HERO["spot"]


def move_to(row, column):
    HERO["spot"] = (row, column)


def health():
    return HERO["health"]


def hurt(points):
    HERO["health"] = max(HERO["health"] - points, 0)


def bag():
    return HERO["bag"]


def add(thing):
    HERO["bag"].append(thing)
```

```python
# demo_explorer.py
import explorer

explorer.hurt(3)
explorer.add("sword")
print(explorer.health(), len(explorer.bag()))
```

```python
# walking.py
import explorer
import floorplan

STEPS = {"north": (-1, 0), "south": (1, 0), "east": (0, 1), "west": (0, -1)}


def walk(direction):
    row, column = explorer.spot()
    down, right = STEPS[direction]
    if floorplan.room(row + down, column + right):
        explorer.move_to(row + down, column + right)
    return floorplan.room(*explorer.spot())
```

```python
# demo_walking.py
import walking

for direction in ["east", "south", "south", "west"]:
    room = walking.walk(direction)
print(room)
```

```python
# looting.py
import explorer
import walking

LYING = {"hall": ["dagger"], "crypt": ["sword"], "tower": ["ring", "candle"]}


def explore(direction):
    for thing in LYING.pop(walking.walk(direction), []):
        explorer.add(thing)
```

```python
# demo_looting.py
import explorer
import looting

for direction in ["south", "south", "north"]:
    looting.explore(direction)
print(len(explorer.bag()))
```

```python
# combat.py
import armory
import bestiary
import explorer
import floorplan


def fight():
    monster = bestiary.monster(floorplan.room(*explorer.spot()))
    if monster:
        _, health, strength = monster
        blow = 2 + max([armory.power(thing) for thing in explorer.bag()], default=0)
        while explorer.health() > 0:
            health -= blow
            if health <= 0:
                break
            explorer.hurt(strength)
    return explorer.health() > 0
```

```python
# demo_combat.py
import combat
import explorer

explorer.add("sword")
explorer.move_to(1, 2)
combat.fight()
print(explorer.health())
```

```python
# scoring.py
import armory
import combat
import explorer
import looting


def play(directions):
    for direction in directions:
        looting.explore(direction)
        if not combat.fight():
            return 0
    return sum(armory.value(thing) for thing in explorer.bag()) + 10 * explorer.health()
```

```python
# demo_scoring.py
import scoring

print(scoring.play(["south", "south", "west"]))
```
