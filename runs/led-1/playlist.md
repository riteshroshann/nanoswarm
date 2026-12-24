# playlist
The part of a music player that knows the songs, the playlists and what people listen to.

## discography
Holds the songs: Amber by Nova, 3:20 long; Breeze by Nova, 2:45; Cinder by Otto, 4:05; Dune by Pia, 5:10. Other modules look up the artist and the length of a song by its title.
interface: Python file discography.py, stateless; `artist(title: str) -> str` gives the artist name, e.g. "Otto"; `length(title: str) -> int` gives the length in whole seconds, e.g. 245 for "Cinder"; titles are capitalised exactly as in "Amber", "Breeze", "Cinder", "Dune" (all modules pass songs around as these title strings); an unknown title raises KeyError
demo: print the length of Cinder in seconds and its artist, separated by a space
expect: 245 Otto

## mixtapes
Keeps the playlists, each under its own name, and a playlist starts to exist with its first song. `add` puts a song at the end of a playlist or, when asked, at a chosen place in it, and the songs from that place on move back by one. `songs` gives the songs of a playlist in playing order.
interface: Python file mixtapes.py, state kept in the module and shared by all callers; `add(playlist: str, title: str, place: int | None = None) -> None` appends when place is None, otherwise inserts so that the song ends up at that place, counted from 1 (place=2 means second), moving the songs from there on back by one, and creates the playlist on its first song; `songs(playlist: str) -> list[str]` gives a new list of titles in playing order, and raises KeyError if the playlist does not exist; titles are not checked against discography
demo: put Amber, Breeze and Cinder at the end of the playlist trip, then put Dune in second place; print the songs of trip in playing order, separated by spaces
expect: Amber Dune Breeze Cinder

## timing (uses discography, mixtapes)
Works out how long a playlist lasts with `runtime`, and how far into the playlist one of its songs starts with `start`. There are two seconds of silence between one song and the next, and none before the first or after the last.
interface: Python file timing.py, stateless, reads playlists filled through `mixtapes.add`; `runtime(playlist: str) -> int` gives the total length in whole seconds including the 2 seconds of silence between neighbouring songs; `start(playlist: str, title: str) -> int` gives the seconds from the beginning of the playlist to the start of the first occurrence of that song, all earlier songs and silences included, so 0 for the first song; an unknown playlist raises KeyError, a title not in the playlist raises ValueError
demo: put Amber and Breeze at the end of the playlist trip, then put Dune in second place; print how long trip lasts and how far into it Dune starts, both in seconds, separated by a space
expect: 679 202

## opinions
Remembers how many stars, from one to five, each listener gives to a song. When a listener rates a song again, the new stars replace the old ones. Other modules ask for the average of a song and for which songs have been rated.
interface: Python file opinions.py, state kept in the module and shared by all callers; `rate(listener: str, title: str, stars: int) -> None` with stars from 1 to 5 (otherwise ValueError), replacing that listener's earlier stars for the song; `average(title: str) -> float` gives the unrounded mean over listeners, and raises KeyError if nobody has rated the song; `rated() -> list[str]` gives each rated title once, in no guaranteed order
demo: ada gives Dune 5 stars, bob gives Dune 1 star, then bob changes his to 3 stars; print the average of Dune as a whole number
expect: 4

## charts (uses opinions)
Here `ranking` puts all the rated songs in order of their average stars. Songs with the same average are in order of title, and songs that nobody has rated are left out.
interface: Python file charts.py, stateless, reads ratings made through `opinions.rate`; `ranking() -> list[str]` gives the titles of all rated songs from highest to lowest average, ties in alphabetical order of title, unrated songs left out, and [] if nothing is rated; the place of a song is its list index + 1
demo: ada gives Amber 2 stars, Breeze 5 stars and Dune 4 stars, and bob gives Amber 4 stars; print the rated songs from best to worst, separated by spaces
expect: Breeze Dune Amber

## diary
Remembers everything that people play. `log` notes that a listener played a song and how much of it they heard, which can be anything from none of it to all of it. `plays` gives back everything a listener has played, with how much of each song they heard.
interface: Python file diary.py, state kept in the module and shared by all callers; `log(listener: str, title: str, fraction: float) -> None` notes one play, where fraction is the share of the song heard from 0.0 (none) to 1.0 (all), not a percentage (outside that range raises ValueError); `plays(listener: str) -> list[tuple[str, float]]` gives a new list of (title, fraction) pairs from oldest to newest, so the last play is `plays(listener)[-1]`, with repeated plays kept as separate entries, and [] for a listener with no plays
demo: ada hears all of Amber and then a quarter of Cinder; print the song she played last and how much of it she heard as a whole percentage without a percent sign, separated by a space
expect: Cinder 25

## listening (uses discography, diary)
Works out how much time a listener has spent on music. A song that was heard only in part counts only for that part of its length.
interface: Python file listening.py, stateless, reads plays noted through `diary.log`; `time_spent(listener: str) -> float` gives the total seconds listened, the sum of song length times fraction heard over all plays, not rounded (callers round or convert to minutes themselves), and 0.0 for a listener with no plays
demo: ada hears all of Amber and then half of Dune; print the time she has spent in whole seconds
expect: 355

## yearbook (uses opinions, charts, diary, listening)
Sums up the year of a listener in three facts: the song they played last, the time they have spent listening in full minutes, rounded down, and the place of that last song in the charts, where the best song has place 1. If nobody has rated that song, its place is 0.
interface: Python file yearbook.py, stateless, reads what was entered through `opinions.rate` and `diary.log`; `summary(listener: str) -> tuple[str | None, int, int]` gives (title of the last song played, full minutes spent listening rounded down, place of that song in the charts counted from 1 or 0 if nobody has rated it), and (None, 0, 0) for a listener with no plays
demo: ada gives Amber 5 stars, Breeze 4 stars and Dune 3 stars, then hears all of Amber and after that half of Dune; print the three facts about her in the order above, separated by spaces
expect: Dune 5 3
