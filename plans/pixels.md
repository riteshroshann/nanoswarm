# pixels
A drawing kit for tiny black and white pictures.

## easel
Makes the pictures that all other modules work with. `blank` makes a white picture of a given width and height, `paint` turns one pixel of a picture black, and `show` turns a picture into its rows, top row first, with a hash for every black pixel and a dot for every white one.
interface: blank(width, height) returns a new picture; paint(picture, row, column) changes the picture itself and returns nothing, with row and column counted from 0 at the top left; show(picture) returns a list of strings, one for each row
demo: make a white picture 5 wide and 3 high, paint the pixel in the second row from the top and the fourth column from the left, then print how many black pixels each row has, from top to bottom, separated by spaces
expect: 0 1 0

## shapes (uses easel)
Paints a filled black `rectangle` onto a picture, given the place of its top left corner, its width and its height.
interface: rectangle(picture, row, column, width, height) changes the picture itself and returns nothing, with row and column of the top left corner counted from 0
demo: on a white picture 6 wide and 6 high, paint a rectangle 3 wide and 2 high whose top left corner is in the second row from the top and the third column from the left, then print how many black pixels each row of the picture has, from top to bottom, separated by spaces
expect: 0 3 3 0 0 0

## mirrors (uses easel)
Makes the mirror image of a picture with `flip`: left and right change places, top and bottom stay as they are.
interface: flip(picture) returns the mirror image as a new picture and leaves the old one as it was
demo: on a white picture 5 wide and 5 high, paint the leftmost pixel of the second row from the top, make the mirror image, then print how many black pixels each column of the mirror image has, from left to right, separated by spaces
expect: 0 0 0 0 1

## census (uses easel)
Counts how many black pixels there are in one row of a picture.
interface: count(picture, row) returns the number of black pixels as an int, with row counted from 0 at the top
demo: on a white picture 5 wide and 5 high, paint the second and the fourth pixel from the left in the third row from the top, then print how many black pixels that row has
expect: 2

## packing (uses easel)
Shortens a picture to a few numbers with `pack`. It reads the pixels like a page of text, from left to right and from the top row down, and notes how long each stretch of pixels of the same colour is; a stretch can run on from the end of one row into the next. The first number always stands for white, so it is 0 if the first pixel is black.
interface: pack(picture) returns the lengths as a list of ints
demo: on a white picture 4 wide and 4 high, paint the first and the second pixel from the left in the top row and the third pixel from the left in the second row, then print the numbers it packs into, separated by spaces
expect: 0 2 4 1 9

## stamps (uses easel)
Puts a small picture onto a bigger one, given the place where the top left corner of the small one goes. Its black pixels are painted onto the bigger picture, and its white pixels change nothing.
interface: stamp(big, small, row, column) changes the big picture itself and returns nothing, with row and column of the top left corner counted from 0
demo: make a white picture 5 wide and 5 high and a small picture 2 wide and 2 high whose top row is black and whose bottom row is white, put the small one onto the big one with its top left corner in the third row from the top and the second column from the left, then print how many black pixels each row of the big one has, from top to bottom, separated by spaces
expect: 0 0 2 0 0

## workshop (uses easel, shapes, mirrors, stamps)
Makes the emblem of the drawing club, a picture 6 wide and 6 high. It starts from a tile, a picture 3 wide and 3 high that is white except for a rectangle 2 wide and 1 high whose top left corner is in the second row from the top and the leftmost column. The tile goes into the top left and the bottom left quarter of the emblem, the mirror image of the tile goes into the top right quarter, and the bottom right quarter stays white.
interface: emblem() returns the emblem as a new picture
demo: print how many black pixels each column of the emblem has, from left to right, separated by spaces
expect: 2 2 0 0 1 1

## archive (uses census, packing, workshop)
Writes the record of the emblem, which is made of three numbers: how many black pixels its second row from the top has, how many its fifth row from the top has, and how many numbers it packs into.
interface: record() returns the three numbers as a tuple of ints, in this order
demo: print the three numbers of the record in this order, separated by spaces
expect: 4 2 7
