```python
# floorplan.py
FURNITURE = {(0, 3), (2, 1)}


def is_free(row, column):
    return 0 <= row < 4 and 0 <= column < 5 and (row, column) not in FURNITURE
```

```python
# demo_floorplan.py
import floorplan

free = [[floorplan.is_free(row, column) for column in range(5)] for row in range(4)]
print(sum(free[0]), sum(map(sum, free)))
```

```python
# movement.py
import floorplan

STEPS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


def path(run):
    row, column = 0, 0
    squares = [(row, column)]
    for letter in run:
        down, right = STEPS[letter]
        if floorplan.is_free(row + down, column + right):
            row, column = row + down, column + right
            squares.append((row, column))
    return squares
```

```python
# demo_movement.py
import movement

row, column = movement.path("RRRDRRD")[-1]
print(row + 1, column + 1)
```

```python
# dustiness.py
import floorplan


def dust_on(row, column):
    if not floorplan.is_free(row, column):
        return 0
    return 5 if column == 4 else 2
```

```python
# demo_dustiness.py
import dustiness

print(sum(dustiness.dust_on(row, column) for row in range(4) for column in range(5)))
```

```python
# cleaning.py
import dustiness
import movement


def clean(run):
    squares = set(movement.path(run))
    return len(squares), sum(dustiness.dust_on(row, column) for row, column in squares)
```

```python
# demo_cleaning.py
import cleaning

print(*cleaning.clean("RRRDRRD"))
```

```python
# batteries.py
import cleaning


def battery_left(run):
    squares, _ = cleaning.clean(run)
    return max(0, 100 - 8 * squares)
```

```python
# demo_batteries.py
import batteries

print(batteries.battery_left("RRRDRRD"))
```

```python
# dustbins.py
import cleaning


def fullness(run):
    _, grams = cleaning.clean(run)
    return min(100, grams * 100 // 20)
```

```python
# demo_dustbins.py
import dustbins

print(dustbins.fullness("RRDRR"))
```

```python
# reports.py
import batteries
import dustbins


def verdict(run):
    low = batteries.battery_left(run) < 50
    full = dustbins.fullness(run) >= 75
    if low and full:
        return "both"
    if low:
        return "charge"
    return "empty" if full else "fine"
```

```python
# demo_reports.py
import reports

print(*[reports.verdict(run) for run in ["RD", "DDDRRR", "RRDRR", "RRRDRRD"]])
```

```python
# caretaker.py
import reports


def runs_before_help(runs):
    count = 0
    for run in runs:
        if reports.verdict(run) != "fine":
            break
        count += 1
    return count
```

```python
# demo_caretaker.py
import caretaker

print(caretaker.runs_before_help(["RD", "DD", "RRDRR", "DR"]))
```
