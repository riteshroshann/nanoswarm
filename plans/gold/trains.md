```python
# walkways.py
WALK = {"Arden": 3, "Brook": 8, "Corby": 5, "Dale": 4}


def walk(station):
    return WALK[station]
```

```python
# demo_walkways.py
import walkways

print(walkways.walk("Brook"))
```

```python
# noticeboard.py
TRAINS = {
    1: ("Arden", 8 * 60 + 5, "Brook", 8 * 60 + 50),
    2: ("Brook", 8 * 60 + 55, "Corby", 9 * 60 + 25),
    3: ("Brook", 9 * 60, "Corby", 9 * 60 + 40),
    4: ("Arden", 8 * 60 + 20, "Corby", 10 * 60 + 5),
    5: ("Corby", 10 * 60 + 20, "Dale", 10 * 60 + 50),
}


def numbers():
    return list(TRAINS)


def train(number):
    return TRAINS[number]
```

```python
# demo_noticeboard.py
import noticeboard

print(sum(noticeboard.train(number)[0] == "Brook" for number in noticeboard.numbers()))
```

```python
# stopwatch.py
import noticeboard


def duration(number):
    _, departure, _, arrival = noticeboard.train(number)
    return arrival - departure
```

```python
# demo_stopwatch.py
import stopwatch

print(stopwatch.duration(4))
```

```python
# transfers.py
import noticeboard
import walkways


def wait(first, second):
    _, _, station, arrival = noticeboard.train(first)
    origin, departure, _, _ = noticeboard.train(second)
    if origin != station or departure - arrival < walkways.walk(station):
        return None
    return departure - arrival
```

```python
# demo_transfers.py
import transfers

print(transfers.wait(1, 3))
```

```python
# planner.py
import noticeboard
import stopwatch
import transfers


def quickest(origin, destination):
    starts = [n for n in noticeboard.numbers() if noticeboard.train(n)[0] == origin]
    ends = [n for n in noticeboard.numbers() if noticeboard.train(n)[2] == destination]
    trips = [(stopwatch.duration(n), [n]) for n in starts if n in ends]
    for first in starts:
        for second in ends:
            wait = transfers.wait(first, second)
            if wait is not None:
                trips.append((stopwatch.duration(first) + wait + stopwatch.duration(second), [first, second]))
    minutes, trains = min(trips)
    return trains, minutes
```

```python
# demo_planner.py
import planner

trains, minutes = planner.quickest("Arden", "Corby")
print(*trains, minutes)
```

```python
# tariffs.py
import planner


def fare(origin, destination):
    trains, minutes = planner.quickest(origin, destination)
    return 150 * len(trains) + 4 * minutes
```

```python
# demo_tariffs.py
import tariffs

print(tariffs.fare("Arden", "Corby"))
```

```python
# railcards.py
DISCOUNTS = {None: 0, "student": 25, "senior": 40}


def discount(card):
    return DISCOUNTS[card]
```

```python
# demo_railcards.py
import railcards

print(railcards.discount("senior"))
```

```python
# ticketing.py
import railcards
import tariffs

SOLD = []


def sell(origin, destination, card=None):
    price = tariffs.fare(origin, destination) * (100 - railcards.discount(card)) // 100
    SOLD.append(price)
    return price


def takings():
    return sum(SOLD)
```

```python
# demo_ticketing.py
import ticketing

ticketing.sell("Arden", "Corby")
ticketing.sell("Brook", "Dale", "student")
print(ticketing.takings())
```
