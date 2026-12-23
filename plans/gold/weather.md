```python
# thermometer.py
DAYS = [[85, 150, 110], [15, 90, 30], [60, 185, 130], [120, 265, 200], [145, 310, 220]]


def temperatures(day):
    return DAYS[day - 1]
```

```python
# demo_thermometer.py
import thermometer

print(thermometer.temperatures(3)[1])
```

```python
# averages.py
import thermometer


def average(day):
    return sum(thermometer.temperatures(day)) // 3
```

```python
# demo_averages.py
import averages

print(averages.average(2))
```

```python
# spreads.py
import thermometer


def spread(day):
    measured = thermometer.temperatures(day)
    return min(measured), max(measured)
```

```python
# demo_spreads.py
import spreads

print(*spreads.spread(2))
```

```python
# sirens.py
import thermometer


def alarms_on(day):
    alarms = []
    for temperature in thermometer.temperatures(day):
        if temperature < 20:
            alarms.append("frost")
        elif temperature > 260:
            alarms.append("heat")
    return alarms
```

```python
# demo_sirens.py
import sirens

print(*sirens.alarms_on(2), *sirens.alarms_on(4))
```

```python
# heaters.py
import thermometer


def running_time(day):
    return 90 * sum(temperature < 100 for temperature in thermometer.temperatures(day))
```

```python
# demo_heaters.py
import heaters

print(heaters.running_time(3))
```

```python
# nights.py
import thermometer


def night_drop(day):
    return thermometer.temperatures(day)[-1] - thermometer.temperatures(day + 1)[0]
```

```python
# demo_nights.py
import nights

print(nights.night_drop(1))
```

```python
# trends.py
import averages


def trend(day):
    if day == 1:
        return "same"
    change = averages.average(day) - averages.average(day - 1)
    if change >= 50:
        return "warmer"
    return "colder" if change <= -50 else "same"
```

```python
# demo_trends.py
import trends

print(trends.trend(2), trends.trend(3), trends.trend(5))
```

```python
# summaries.py
import averages
import heaters
import sirens
import spreads


def summary(day):
    coldest, warmest = spreads.spread(day)
    return averages.average(day), coldest, warmest, len(sirens.alarms_on(day)), heaters.running_time(day)
```

```python
# demo_summaries.py
import summaries

print(*summaries.summary(2))
```
