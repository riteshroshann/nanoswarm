```python
# discography.py
SONGS = {"Amber": ("Nova", 200), "Breeze": ("Nova", 165), "Cinder": ("Otto", 245), "Dune": ("Pia", 310)}


def artist(song):
    return SONGS[song][0]


def length(song):
    return SONGS[song][1]
```

```python
# demo_discography.py
import discography

print(discography.length("Cinder"), discography.artist("Cinder"))
```

```python
# mixtapes.py
PLAYLISTS = {}


def add(playlist, song, place=None):
    tape = PLAYLISTS.setdefault(playlist, [])
    tape.insert(len(tape) if place is None else place - 1, song)


def songs(playlist):
    return list(PLAYLISTS[playlist])
```

```python
# demo_mixtapes.py
import mixtapes

for song in ("Amber", "Breeze", "Cinder"):
    mixtapes.add("trip", song)
mixtapes.add("trip", "Dune", 2)
print(*mixtapes.songs("trip"))
```

```python
# timing.py
import discography
import mixtapes

SILENCE = 2


def runtime(playlist):
    songs = mixtapes.songs(playlist)
    return sum(discography.length(song) for song in songs) + SILENCE * (len(songs) - 1)


def start(playlist, song):
    songs = mixtapes.songs(playlist)
    return sum(discography.length(earlier) + SILENCE for earlier in songs[: songs.index(song)])
```

```python
# demo_timing.py
import mixtapes
import timing

mixtapes.add("trip", "Amber")
mixtapes.add("trip", "Breeze")
mixtapes.add("trip", "Dune", 2)
print(timing.runtime("trip"), timing.start("trip", "Dune"))
```

```python
# opinions.py
STARS = {}


def rate(listener, song, stars):
    STARS.setdefault(song, {})[listener] = stars


def average(song):
    return sum(STARS[song].values()) / len(STARS[song])


def rated():
    return list(STARS)
```

```python
# demo_opinions.py
import opinions

opinions.rate("ada", "Dune", 5)
opinions.rate("bob", "Dune", 1)
opinions.rate("bob", "Dune", 3)
print(round(opinions.average("Dune")))
```

```python
# charts.py
import opinions


def ranking():
    return sorted(opinions.rated(), key=lambda song: (-opinions.average(song), song))
```

```python
# demo_charts.py
import charts
import opinions

opinions.rate("ada", "Amber", 2)
opinions.rate("ada", "Breeze", 5)
opinions.rate("ada", "Dune", 4)
opinions.rate("bob", "Amber", 4)
print(*charts.ranking())
```

```python
# diary.py
PLAYS = {}


def log(listener, song, percent):
    PLAYS.setdefault(listener, []).append((song, percent))


def plays(listener):
    return list(PLAYS.get(listener, []))
```

```python
# demo_diary.py
import diary

diary.log("ada", "Amber", 100)
diary.log("ada", "Cinder", 25)
print(*diary.plays("ada")[-1])
```

```python
# listening.py
import diary
import discography


def total(listener):
    return sum(discography.length(song) * percent for song, percent in diary.plays(listener)) // 100
```

```python
# demo_listening.py
import diary
import listening

diary.log("ada", "Amber", 100)
diary.log("ada", "Dune", 50)
print(listening.total("ada"))
```

```python
# yearbook.py
import charts
import diary
import listening


def facts(listener):
    song, _ = diary.plays(listener)[-1]
    ranking = charts.ranking()
    place = ranking.index(song) + 1 if song in ranking else 0
    return song, listening.total(listener) // 60, place
```

```python
# demo_yearbook.py
import diary
import opinions
import yearbook

opinions.rate("ada", "Amber", 5)
opinions.rate("ada", "Breeze", 4)
opinions.rate("ada", "Dune", 3)
diary.log("ada", "Amber", 100)
diary.log("ada", "Dune", 50)
print(*yearbook.facts("ada"))
```
