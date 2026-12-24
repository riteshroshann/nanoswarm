# pixels
A drawing kit for tiny black and white pictures.

## easel
Makes the pictures that all other modules work with. `blank` makes a white picture of a given width and height, `paint` turns one pixel of a picture black, and `show` turns a picture into its rows, top row first, with a hash for every black pixel and a dot for every white one.
interface: Python module `easel.py`; a picture is an opaque value, touched only through these functions; all rows and columns everywhere are 0-based ints, row 0 at the top, column 0 at the left, always passed row before column, while sizes are passed width before height; `blank(width, height) -> picture` returns a new all-white picture; `paint(picture, row, col) -> None` blackens that pixel by changing the picture in place (position must be inside the picture); `show(picture) -> list[str]` returns one string per row, top row first, each exactly width characters, `#` for black and `.` for white (so height is `len(show(p))` and width is `len(show(p)[0])`)
demo: make a white picture 5 wide and 3 high, paint the pixel in the second row from the top and the fourth column from the left, then print how many black pixels each row has, from top to bottom, separated by spaces
expect: 0 1 0

## shapes (uses easel)
Paints a filled black `rectangle` onto a picture, given the place of its top left corner, its width and its height.
interface: Python module `shapes.py`; `rectangle(picture, row, col, width, height) -> None` paints a filled black rectangle onto the easel picture in place, with its top left corner at 0-based (row, col), row before column and width before height; it must fit entirely inside the picture
demo: on a white picture 6 wide and 6 high, paint a rectangle 3 wide and 2 high whose top left corner is in the second row from the top and the third column from the left, then print how many black pixels each row of the picture has, from top to bottom, separated by spaces
expect: 0 3 3 0 0 0

## mirrors (uses easel)
Makes the mirror image of a picture with `flip`: left and right change places, top and bottom stay as they are.
interface: Python module `mirrors.py`; `flip(picture) -> picture` returns a new easel picture of the same size with left and right swapped and top and bottom kept; the original is left unchanged
demo: on a white picture 5 wide and 5 high, paint the leftmost pixel of the second row from the top, make the mirror image, then print how many black pixels each column of the mirror image has, from left to right, separated by spaces
expect: 0 0 0 0 1

## census (uses easel)
Counts how many black pixels there are in one row of a picture.
interface: Python module `census.py`; `count_row(picture, row) -> int` returns the number of black pixels in the given 0-based row (0 is the top row) of an easel picture, leaving the picture unchanged
demo: on a white picture 5 wide and 5 high, paint the second and the fourth pixel from the left in the third row from the top, then print how many black pixels that row has
expect: 2

## packing (uses easel)
Shortens a picture to a few numbers with `pack`. It reads the pixels like a page of text, from left to right and from the top row down, and notes how long each stretch of pixels of the same colour is; a stretch can run on from the end of one row into the next. The first number always stands for white, so it is 0 if the first pixel is black.
interface: Python module `packing.py`; `pack(picture) -> list[int]` returns the lengths of the alternating colour runs of an easel picture read left to right from the top row down, runs continuing across row ends; the first number always counts white (0 if the first pixel is black), later numbers are all positive, the last run is included even if white, and the picture is left unchanged
demo: on a white picture 4 wide and 4 high, paint the first and the second pixel from the left in the top row and the third pixel from the left in the second row, then print the numbers it packs into, separated by spaces
expect: 0 2 4 1 9

## stamps (uses easel)
Puts a small picture onto a bigger one, given the place where the top left corner of the small one goes. Its black pixels are painted onto the bigger picture, and its white pixels change nothing.
interface: Python module `stamps.py`; `stamp(big, small, row, col) -> None` paints the black pixels of easel picture `small` onto easel picture `big` in place, with the top left corner of `small` at 0-based (row, col) of `big`, row before column; white pixels of `small` change nothing, `small` is left unchanged and must fit entirely inside `big`
demo: make a white picture 5 wide and 5 high and a small picture 2 wide and 2 high whose top row is black and whose bottom row is white, put the small one onto the big one with its top left corner in the third row from the top and the second column from the left, then print how many black pixels each row of the big one has, from top to bottom, separated by spaces
expect: 0 0 2 0 0

## workshop (uses easel, shapes, mirrors, stamps)
Makes the emblem of the drawing club, a picture 6 wide and 6 high. It starts from a tile, a picture 3 wide and 3 high that is white except for a rectangle 2 wide and 1 high whose top left corner is in the second row from the top and the leftmost column. The tile goes into the top left and the bottom left quarter of the emblem, the mirror image of the tile goes into the top right quarter, and the bottom right quarter stays white.
interface: Python module `workshop.py`; `emblem() -> picture` takes no arguments and returns a new, finished 6 by 6 easel picture of the club emblem on every call
demo: print how many black pixels each column of the emblem has, from left to right, separated by spaces
expect: 2 2 0 0 1 1

## archive (uses census, packing, workshop)
Writes the record of the emblem, which is made of three numbers: how many black pixels its second row from the top has, how many its fifth row from the top has, and how many numbers it packs into.
interface: Python module `archive.py`; `record() -> list[int]` takes no arguments and returns exactly three ints in this order: black pixels in the emblem's second row from the top (0-based row 1), black pixels in its fifth row from the top (0-based row 4), and the count of numbers the emblem packs into (the length of the packed list)
demo: print the three numbers of the record in this order, separated by spaces
expect: 4 2 7
