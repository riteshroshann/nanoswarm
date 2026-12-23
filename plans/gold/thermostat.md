```python
# timetable.py
CHANGES = [(0, 15), (390, 20), (510, 17), (1020, 21), (1350, 15)]


def target(minute):
    return [degrees for start, degrees in CHANGES if start <= minute][-1]
```

```python
# demo_timetable.py
import timetable

print(timetable.target(7 * 60 + 15))
```

```python
# thermometers.py
LAST = {"kitchen": 19, "bedroom": 16, "bath": 22}


def measure(room, degrees):
    LAST[room] = degrees


def temperature(room):
    return LAST[room]
```

```python
# demo_thermometers.py
import thermometers

thermometers.measure("bedroom", 18)
print(thermometers.temperature("bedroom"))
```

```python
# decisions.py
import thermometers
import timetable


def heating(room, minute):
    return timetable.target(minute) - thermometers.temperature(room) >= 2
```

```python
# demo_decisions.py
import decisions

print(*("on" if decisions.heating(room, 7 * 60 + 15) else "off" for room in ("kitchen", "bedroom")))
```

```python
# displays.py
import decisions
import thermometers
import timetable


def line(room, minute):
    switch = "on" if decisions.heating(room, minute) else "off"
    return f"{room} {thermometers.temperature(room)} {timetable.target(minute)} {switch}"
```

```python
# demo_displays.py
import displays

print(displays.line("bedroom", 7 * 60 + 15))
```

```python
# countdowns.py
import timetable


def remaining(minute):
    later = minute
    while later < 24 * 60 and timetable.target(later) == timetable.target(minute):
        later += 1
    return later - minute
```

```python
# demo_countdowns.py
import countdowns

print(countdowns.remaining(7 * 60 + 15))
```

```python
# burners.py
import timetable


def burned(hour):
    return (timetable.target(hour * 60) - 13) * 500
```

```python
# demo_burners.py
import burners

print(burners.burned(17))
```

```python
# tariffs.py
def rate(hour):
    return 30 if 7 <= hour < 21 else 20
```

```python
# demo_tariffs.py
import tariffs

print(tariffs.rate(12))
```

```python
# bills.py
import burners
import tariffs


def bill(start, end):
    return 50 + sum(burners.burned(hour) * tariffs.rate(hour) // 1000 for hour in range(start, end))
```

```python
# demo_bills.py
import bills

print(bills.bill(6, 9))
```
