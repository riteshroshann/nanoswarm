# library
The lending desk of a small village library, where days are counted in whole numbers and day 1 is a Monday.

## bookshelf
Holds the books, each with the number of copies the library owns and the age from which it may be borrowed: emma 2 copies from age 12, dune 1 copy from age 14, heidi 3 copies from age 6. Other modules look up both numbers by the name of the book.
interface: copies(book) returns the number of copies as an int; youngest(book) returns the age in years as an int
demo: print the number of copies of emma and the age from which it may be borrowed, separated by a space
expect: 2 12

## membership
Holds the members and their ages: ada 34, ben 9, cleo 13, dan 20. Other modules look up the age of a member.
interface: age(member) returns the age in years as an int
demo: print the age of ben
expect: 9

## permissions (uses bookshelf, membership)
Decides whether a member is old enough for a book. `allowed` gives the answer.
interface: allowed(member, book) returns True or False
demo: print yes or no for cleo borrowing emma and then for cleo borrowing dune, separated by a space
expect: yes no

## desk (uses bookshelf, permissions)
Lends books and takes them back. When a member asks for a book, `lend` hands it out if the member is old enough for it and not all of its copies are out, and otherwise nothing happens. `bring_back` ends a loan, and `loans` tells which books a member has right now and on which day each of them went out.
interface: lend(member, book, day) lends the book if it can; bring_back(member, book) ends the loan; loans(member) returns a dict from book to the day it was lent, empty if there are none
demo: cleo asks for dune on day 2, ada asks for it on day 3 and dan on day 4; ada brings it back and dan asks again on day 5; then print how many books cleo, ada and dan have, in that order, separated by spaces
expect: 0 0 1

## deadlines (uses desk)
Works out when a book that a member has must be back. That is ten days after the day it was lent, or one day later if this would be a Sunday. `due` gives the day.
interface: due(member, book) returns the number of the day as an int
demo: ada borrows emma on day 4; print the number of the day on which it must be back
expect: 15

## penalties (uses deadlines)
Here `fine` works out the fine for a book that a member still has on a given day: 0.25 for every day after the day it had to be back, but never more than 3.00.
interface: fine(member, book, today) returns the fine in cents as an int, 0 if the book is not late
demo: ada borrows emma on day 4; print the fine for it in cents on day 20
expect: 125

## accounts (uses desk, penalties)
Works out what a member owes on a given day, which is the fines for all the books the member still has, added up.
interface: owed(member, today) returns the sum in cents as an int
demo: ada borrows heidi on day 4 and emma on day 8; print what she owes in cents on day 29
expect: 575

## letters (uses desk, deadlines, accounts)
Writes the letter that a member with late books gets on a given day. It has one line for each late book, in alphabetical order, with the name of the book and the number of days it is late, separated by a space. The last line is only the sum that the member owes, in dollars with two digits after the decimal point.
interface: letter(member, today) returns the text, its lines joined by newlines
demo: ada borrows heidi on day 4, emma on day 8 and dune on day 20; print her letter of day 29 with its lines joined by spaces
expect: emma 11 heidi 14 5.75
