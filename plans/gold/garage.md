```python
# clocks.py
def minutes(time):
    hour, minute = time.split(":")
    return int(hour) * 60 + int(minute)


def span(start, end):
    return minutes(end) - minutes(start)


def before(first, second):
    return minutes(first) < minutes(second)
```

```python
# demo_clocks.py
import clocks

print(clocks.span("9:40", "11:05"))
```

```python
# building.py
FREE = [2, 5, 8]


def free(level):
    return FREE[level]


def take(level):
    FREE[level] -= 1


def give_back(level):
    FREE[level] += 1
```

```python
# demo_building.py
import building

building.take(1)
building.take(1)
building.give_back(1)
print(building.free(1))
```

```python
# entrance.py
import building
import clocks

TICKETS = {}


def enter(plate, time):
    if clocks.before(time, "6:00") or not clocks.before(time, "22:00"):
        return None
    for level in range(3):
        if building.free(level):
            building.take(level)
            TICKETS[len(TICKETS) + 1] = (plate, time, level)
            return len(TICKETS)


def lookup(ticket):
    return TICKETS[ticket]
```

```python
# demo_entrance.py
import building
import entrance

for plate, time in [("AA1", "5:30"), ("BB2", "9:00"), ("CC3", "9:10"), ("DD4", "9:20")]:
    entrance.enter(plate, time)
print(building.free(0), building.free(1))
```

```python
# tariffs.py
def price(minutes):
    hours = (minutes + 59) // 60
    return min(hours * 300, 2000)
```

```python
# demo_tariffs.py
import tariffs

print(tariffs.price(130))
```

```python
# membership.py
REDUCTIONS = {"KA10": 25, "MB77": 50}


def reduction(plate):
    return REDUCTIONS.get(plate, 0)
```

```python
# demo_membership.py
import membership

print(membership.reduction("KA10"))
```

```python
# charges.py
import clocks
import entrance
import membership
import tariffs


def charge(ticket, time):
    plate, arrival, _ = entrance.lookup(ticket)
    price = tariffs.price(clocks.span(arrival, time))
    return price * (100 - membership.reduction(plate)) // 100
```

```python
# demo_charges.py
import charges
import entrance

ticket = entrance.enter("KA10", "9:40")
print(charges.charge(ticket, "11:55"))
```

```python
# cashier.py
import building
import charges
import entrance

PAID = {}


def leave(ticket, time):
    PAID[ticket] = charges.charge(ticket, time)
    _, _, level = entrance.lookup(ticket)
    building.give_back(level)
    return PAID[ticket]


def payments():
    return PAID
```

```python
# demo_cashier.py
import building
import cashier
import entrance

ticket = entrance.enter("KA10", "9:40")
entrance.enter("ZZ99", "10:00")
print(cashier.leave(ticket, "11:55"), building.free(0))
```

```python
# bookkeeping.py
import cashier
import clocks
import entrance


def takings():
    early = late = 0
    for ticket, paid in cashier.payments().items():
        _, arrival, _ = entrance.lookup(ticket)
        if clocks.before(arrival, "12:00"):
            early += paid
        else:
            late += paid
    return early, late
```

```python
# demo_bookkeeping.py
import bookkeeping
import cashier
import entrance

for plate, start, end in [("KA10", "9:40", "11:55"), ("ZZ99", "10:00", "13:30"), ("MB77", "12:00", "20:00")]:
    cashier.leave(entrance.enter(plate, start), end)
print(*bookkeeping.takings())
```
