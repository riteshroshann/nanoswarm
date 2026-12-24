# playlist
The part of a music player that knows the songs, the playlists and what people listen to.

## discography
Holds the songs: Amber by Nova, 3:20 long; Breeze by Nova, 2:45; Cinder by Otto, 4:05; Dune by Pia, 5:10. Other modules look up the artist and the length of a song by its title.
interface: Python module discography.py with functions `artist(title: str) -> str` and `length(title: str) -> int` (whole seconds, e.g. length("Amber") == 200); titles are capitalised exactly as in the plan ("Amber", "Breeze", "Cinder", "Dune"); an unknown title raises KeyError
demo: print the length of Cinder in seconds and its artist, separated by a space
expect: 245 Otto

## mixtapes
Keeps the playlists, each under its own name, and a playlist starts to exist with its first song. `add` puts a song at the end of a playlist or, when asked, at a chosen place in it, and the songs from that place on move back by one. `songs` gives the songs of a playlist in playing order.
interface: Python module mixtapes.py with module-level state, functions `add(playlist: str, title: str, place: int | None = None) -> None` (place counts from 1, so place=2 makes the song second and moves later songs back by one; None puts it at the end; the first add creates the playlist) and `songs(playlist: str) -> list[str]` (a new list of titles in playing order; an unknown playlist raises KeyError)
demo: put Amber, Breeze and Cinder at the end of the playlist trip, then put Dune in second place; print the songs of trip in playing order, separated by spaces
expect: Amber Dune Breeze Cinder

## timing (uses discography, mixtapes)
Works out how long a playlist lasts with `runtime`, and how far into the playlist one of its songs starts with `start`. There are two seconds of silence between one song and the next, and none before the first or after the last.
interface: Python module timing.py with functions `runtime(playlist: str) -> int` (whole seconds, including 2 seconds of silence between neighbouring songs, none before the first or after the last) and `start(playlist: str, title: str) -> int` (whole seconds from the beginning of the playlist to the start of the first occurrence of that title, including the silences before it, so the first song gives 0; a title not in the playlist raises ValueError); an unknown playlist raises KeyError
demo: put Amber and Breeze at the end of the playlist trip, then put Dune in second place; print how long trip lasts and how far into it Dune starts, both in seconds, separated by a space
expect: 679 202

## opinions
Remembers how many stars, from one to five, each listener gives to a song. When a listener rates a song again, the new stars replace the old ones. Other modules ask for the average of a song and for which songs have been rated.
interface: Python module opinions.py with module-level state, functions `rate(listener: str, title: str, stars: int) -> None` (stars 1 to 5, otherwise ValueError; rating again replaces the old stars), `average(title: str) -> float` (unrounded mean over listeners; an unrated song raises KeyError) and `rated() -> list[str]` (a new list of the titles with at least one rating, each once, in alphabetical order)
demo: ada gives Dune 5 stars, bob gives Dune 1 star, then bob changes his to 3 stars; print the average of Dune as a whole number
expect: 4

## charts (uses opinions)
Here `ranking` puts all the rated songs in order of their average stars. Songs with the same average are in order of title, and songs that nobody has rated are left out.
interface: Python module charts.py with function `ranking() -> list[str]` (a new list of the titles of all rated songs, best average first, equal averages in alphabetical order of title, unrated songs left out, [] if nothing is rated; the best song is at index 0, so its place is index + 1)
demo: ada gives Amber 2 stars, Breeze 5 stars and Dune 4 stars, and bob gives Amber 4 stars; print the rated songs from best to worst, separated by spaces
expect: Breeze Dune Amber

## diary
Remembers everything that people play. `log` notes that a listener played a song and how much of it they heard, which can be anything from none of it to all of it. `plays` gives back everything a listener has played, with how much of each song they heard.
interface: Python module diary.py with module-level state, functions `log(listener: str, title: str, fraction: float = 1.0) -> None` (the part heard as a fraction from 0.0 for none to 1.0 for all, not a percentage or seconds; outside that range raises ValueError) and `plays(listener: str) -> list[tuple[str, float]]` (a new list of (title, fraction) pairs, oldest first, so the last played is plays(listener)[-1]; repeated plays are all kept; a listener with no plays gives [])
demo: ada hears all of Amber and then a quarter of Cinder; print the song she played last and how much of it she heard as a whole percentage without a percent sign, separated by a space
expect: Cinder 25

## listening (uses discography, diary)
Works out how much time a listener has spent on music. A song that was heard only in part counts only for that part of its length.
interface: Python module listening.py with function `time_spent(listener: str) -> float` (total in seconds, not minutes, unrounded, summing song length times fraction heard over every play including repeats; a listener with no plays gives 0.0; callers do their own rounding)
demo: ada hears all of Amber and then half of Dune; print the time she has spent in whole seconds
expect: 355

## yearbook (uses opinions, charts, diary, listening)
Sums up the year of a listener in three facts: the song they played last, the time they have spent listening in full minutes, rounded down, and the place of that last song in the charts, where the best song has place 1. If nobody has rated that song, its place is 0.
interface: Python module yearbook.py with function `summary(listener: str) -> tuple[str, int, int]` (in this order: title of the song played last, full minutes spent listening rounded down, place of that song in the charts counting from 1, or 0 if nobody has rated it; a listener with no plays raises ValueError)
demo: ada gives Amber 5 stars, Breeze 4 stars and Dune 3 stars, then hears all of Amber and after that half of Dune; print the three facts about her in the order above, separated by spaces
expect: Dune 5 3
