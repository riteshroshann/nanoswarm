```python
# roster.py
RATINGS = {"ada": 1850, "ben": 1720, "cleo": 1990, "dan": 1640}


def names():
    return list(RATINGS)


def rating(player):
    return RATINGS[player]
```

```python
# demo_roster.py
import roster

third = roster.names()[2]
print(third, roster.rating(third))
```

```python
# pairings.py
import roster


def games(number):
    first, second, third, fourth = roster.names()
    return {
        1: [(first, fourth), (second, third)],
        2: [(third, first), (fourth, second)],
        3: [(first, second), (third, fourth)],
    }[number]
```

```python
# demo_pairings.py
import pairings

print(*pairings.games(2)[1])
```

```python
# scoresheets.py
import pairings

ENDINGS = {1: ["white", "draw"], 2: ["black", "white"], 3: ["black", "white"]}


def winner(number, game):
    white, black = pairings.games(number)[game - 1]
    return {"white": white, "black": black, "draw": None}[ENDINGS[number][game - 1]]
```

```python
# demo_scoresheets.py
import scoresheets

print(scoresheets.winner(2, 1))
```

```python
# scoring.py
import pairings
import scoresheets


def score(player):
    total = 0
    for number in (1, 2, 3):
        for game, pair in enumerate(pairings.games(number), 1):
            if player in pair:
                total += {player: 2, None: 1}.get(scoresheets.winner(number, game), 0)
    return total
```

```python
# demo_scoring.py
import scoring

print(scoring.score("ben"))
```

```python
# placings.py
import roster
import scoring


def ranking():
    return sorted(roster.names(), key=lambda player: (scoring.score(player), roster.rating(player)), reverse=True)
```

```python
# demo_placings.py
import placings

print(*placings.ranking())
```

```python
# cashbox.py
import roster


def total():
    return sum(1000 if roster.rating(player) < 1700 else 2000 for player in roster.names())
```

```python
# demo_cashbox.py
import cashbox

print(cashbox.total())
```

```python
# awards.py
import cashbox
import placings

PERCENT = [50, 30, 20, 0]


def prize(player):
    return cashbox.total() * PERCENT[placings.ranking().index(player)] // 100
```

```python
# demo_awards.py
import awards

print(awards.prize("cleo"))
```

```python
# bulletins.py
import awards
import placings
import scoring


def table():
    return "\n".join(
        f"{place} {player} {scoring.score(player) / 2:.1f} {awards.prize(player) // 100}"
        for place, player in enumerate(placings.ranking(), 1)
    )
```

```python
# demo_bulletins.py
import bulletins

print(next(line for line in bulletins.table().splitlines() if "cleo" in line))
```
