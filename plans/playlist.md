# playlist
The part of a music player that knows the songs, the playlists and what people listen to.

## discography
Holds the songs: Amber by Nova, 3:20 long; Breeze by Nova, 2:45; Cinder by Otto, 4:05; Dune by Pia, 5:10. Other modules look up the artist and the length of a song by its title.
interface: artist(song) returns the name as a string; length(song) returns the length in seconds as an int
demo: print the length of Cinder in seconds and its artist, separated by a space
expect: 245 Otto

## mixtapes
Keeps the playlists, each under its own name, and a playlist starts to exist with its first song. `add` puts a song at the end of a playlist or, when asked, at a chosen place in it, and the songs from that place on move back by one. `songs` gives the songs of a playlist in playing order.
interface: add(playlist, song, place=None) puts the song at the end, or at a place that counts from 1; songs(playlist) returns a list of titles
demo: put Amber, Breeze and Cinder at the end of the playlist trip, then put Dune in second place; print the songs of trip in playing order, separated by spaces
expect: Amber Dune Breeze Cinder

## timing (uses discography, mixtapes)
Works out how long a playlist lasts with `runtime`, and how far into the playlist one of its songs starts with `start`. There are two seconds of silence between one song and the next, and none before the first or after the last.
interface: runtime(playlist) returns seconds as an int; start(playlist, song) returns the seconds from the beginning of the playlist as an int
demo: put Amber and Breeze at the end of the playlist trip, then put Dune in second place; print how long trip lasts and how far into it Dune starts, both in seconds, separated by a space
expect: 679 202

## opinions
Remembers how many stars, from one to five, each listener gives to a song. When a listener rates a song again, the new stars replace the old ones. Other modules ask for the average of a song and for which songs have been rated.
interface: rate(listener, song, stars) stores the stars; average(song) returns the average as a float; rated() returns a list of the titles that have stars
demo: ada gives Dune 5 stars, bob gives Dune 1 star, then bob changes his to 3 stars; print the average of Dune as a whole number
expect: 4

## charts (uses opinions)
Here `ranking` puts all the rated songs in order of their average stars. Songs with the same average are in order of title, and songs that nobody has rated are left out.
interface: ranking() returns a list of titles, the best song first
demo: ada gives Amber 2 stars, Breeze 5 stars and Dune 4 stars, and bob gives Amber 4 stars; print the rated songs from best to worst, separated by spaces
expect: Breeze Dune Amber

## diary
Remembers everything that people play. `log` notes that a listener played a song and how much of it they heard, which can be anything from none of it to all of it. `plays` gives back everything a listener has played, with how much of each song they heard.
interface: log(listener, song, percent) stores a play, percent is an int from 0 to 100; plays(listener) returns a list of (song, percent) tuples, the oldest play first
demo: ada hears all of Amber and then a quarter of Cinder; print the song she played last and how much of it she heard as a whole percentage without a percent sign, separated by a space
expect: Cinder 25

## listening (uses discography, diary)
Works out how much time a listener has spent on music. A song that was heard only in part counts only for that part of its length.
interface: total(listener) returns the time in seconds as an int, rounded down
demo: ada hears all of Amber and then half of Dune; print the time she has spent in whole seconds
expect: 355

## yearbook (uses opinions, charts, diary, listening)
Sums up the year of a listener in three facts: the song they played last, the time they have spent listening in full minutes, rounded down, and the place of that last song in the charts, where the best song has place 1. If nobody has rated that song, its place is 0.
interface: facts(listener) returns a tuple of the title, the minutes as an int and the place as an int
demo: ada gives Amber 5 stars, Breeze 4 stars and Dune 3 stars, then hears all of Amber and after that half of Dune; print the three facts about her in the order above, separated by spaces
expect: Dune 5 3
