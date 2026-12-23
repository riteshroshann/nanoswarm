```python
# depot.py
PARCELS = {"book": (800, (2, 1)), "lamp": (2500, (3, 1)), "chair": (6000, (5, 2)), "kite": (1200, (2, 6))}


def weight(parcel):
    return PARCELS[parcel][0]


def address(parcel):
    return PARCELS[parcel][1]
```

```python
# demo_depot.py
import depot

print(depot.weight("lamp"), depot.address("lamp")[1])
```

```python
# zoning.py
import depot


def zone(parcel):
    east, north = depot.address(parcel)
    if east <= 3 and north <= 2:
        return 1
    if east <= 6 and north <= 5:
        return 2
    return 3
```

```python
# demo_zoning.py
import zoning

WORDS = {1: "near", 2: "middle", 3: "far"}
print(WORDS[zoning.zone("lamp")], WORDS[zoning.zone("kite")])
```

```python
# porter.py
import depot


def duration(parcel):
    return 2 + depot.weight(parcel) // 1000
```

```python
# demo_porter.py
import porter

print(porter.duration("lamp"))
```

```python
# routes.py
import porter
import zoning


def order(group):
    return sorted(group, key=lambda parcel: (zoning.zone(parcel), porter.duration(parcel), parcel))
```

```python
# demo_routes.py
import routes

print(*routes.order(["kite", "chair", "lamp", "book"]))
```

```python
# timetable.py
import porter
import routes


def arrival(group, parcel):
    stops = routes.order(group)
    earlier = stops[: stops.index(parcel)]
    return 9 * 60 + 10 + sum(porter.duration(stop) + 10 for stop in earlier)
```

```python
# demo_timetable.py
import timetable

print(timetable.arrival(["kite", "chair", "lamp", "book"], "kite") - 9 * 60)
```

```python
# tariffs.py
import routes
import zoning

PRICES = {1: 400, 2: 600, 3: 900}


def price(group, parcel):
    full = PRICES[zoning.zone(parcel)]
    return full * 80 // 100 if parcel == routes.order(group)[-1] else full
```

```python
# demo_tariffs.py
import tariffs

group = ["kite", "chair", "lamp", "book"]
print(tariffs.price(group, "kite"), tariffs.price(group, "lamp"))
```

```python
# complaints.py
import tariffs
import timetable


def refund(group, parcel):
    late = timetable.arrival(group, parcel) > 9 * 60 + 30
    return tariffs.price(group, parcel) // 2 if late else 0
```

```python
# demo_complaints.py
import complaints

group = ["kite", "chair", "lamp", "book"]
print(complaints.refund(group, "kite"), complaints.refund(group, "lamp"))
```

```python
# ledger.py
import complaints
import tariffs


def earnings(group):
    return sum(tariffs.price(group, parcel) - complaints.refund(group, parcel) for parcel in group)
```

```python
# demo_ledger.py
import ledger

print(ledger.earnings(["kite", "chair", "lamp", "book"]))
```
