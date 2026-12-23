```python
# roster.py
PARTIES = {"Ada": "Red", "Ben": "Blue", "Cleo": "Green", "Dan": "Red"}


def candidates():
    return list(PARTIES)


def party(candidate):
    return PARTIES[candidate]
```

```python
# demo_roster.py
import roster

print(roster.party("Cleo"))
```

```python
# ballotbox.py
BALLOTS = [("Ada", "Ben", "Cleo")] * 4 + [("Ben", "Cleo", "Dan")] * 3 + [("Dan", "Cleo", "Ben")] * 2


def count(candidate, choice):
    return sum(ballot[choice - 1] == candidate for ballot in BALLOTS)
```

```python
# demo_ballotbox.py
import ballotbox

print(ballotbox.count("Cleo", 2))
```

```python
# tellers.py
import ballotbox


def score(candidate):
    return sum((4 - choice) * ballotbox.count(candidate, choice) for choice in (1, 2, 3))
```

```python
# demo_tellers.py
import tellers

print(tellers.score("Ben"))
```

```python
# scoreboard.py
import roster
import tellers


def share(party):
    scores = {candidate: tellers.score(candidate) for candidate in roster.candidates()}
    mine = sum(score for candidate, score in scores.items() if roster.party(candidate) == party)
    return 100 * mine // sum(scores.values())
```

```python
# demo_scoreboard.py
import scoreboard

print(scoreboard.share("Red"))
```

```python
# chamber.py
import roster
import scoreboard

PLACES = 10


def seats():
    shares = {party: scoreboard.share(party) for party in map(roster.party, roster.candidates())}
    places = {party: PLACES * share // 100 for party, share in shares.items()}
    places[max(shares, key=shares.get)] += PLACES - sum(places.values())
    return places
```

```python
# demo_chamber.py
import chamber

seats = chamber.seats()
print(seats["Red"], seats["Blue"], seats["Green"])
```

```python
# townhall.py
VOTERS = range(101, 113)


def listed(voter):
    return voter in VOTERS


def size():
    return len(VOTERS)
```

```python
# demo_townhall.py
import townhall

print(townhall.size(), sum(townhall.listed(voter) for voter in (100, 101, 112)))
```

```python
# polling.py
import townhall

CAME = set()


def arrive(voter):
    if townhall.listed(voter):
        CAME.add(voter)


def turnout():
    return 100 * len(CAME) / townhall.size()
```

```python
# demo_polling.py
import polling

for voter in (101, 102, 103, 102, 200):
    polling.arrive(voter)
print(round(polling.turnout()))
```

```python
# bulletin.py
import chamber
import polling


def winner():
    if polling.turnout() < 50:
        return "nobody", 0
    seats = chamber.seats()
    party = max(seats, key=seats.get)
    return party, seats[party]
```

```python
# demo_bulletin.py
import bulletin
import polling

for voter in range(101, 106):
    polling.arrive(voter)
early = bulletin.winner()
for voter in range(106, 110):
    polling.arrive(voter)
print(*early, *bulletin.winner())
```
