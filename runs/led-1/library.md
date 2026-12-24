# library
The lending desk of a small village library, where days are counted in whole numbers and day 1 is a Monday.

## bookshelf
Holds the books, each with the number of copies the library owns and the age from which it may be borrowed: emma 2 copies from age 12, dune 1 copy from age 14, heidi 3 copies from age 6. Other modules look up both numbers by the name of the book.
interface: Python module `bookshelf.py` with `copies(book: str) -> int`, the number of copies the library owns, and `min_age(book: str) -> int`, the age from which it may be borrowed; book names are lowercase strings such as `"emma"`, and an unknown book raises `KeyError`.
demo: print the number of copies of emma and the age from which it may be borrowed, separated by a space
expect: 2 12

## membership
Holds the members and their ages: ada 34, ben 9, cleo 13, dan 20. Other modules look up the age of a member.
interface: Python module `membership.py` with `age(member: str) -> int`, the member's age in years; member names are lowercase strings such as `"ada"`, and an unknown member raises `KeyError`.
demo: print the age of ben
expect: 9

## permissions (uses bookshelf, membership)
Decides whether a member is old enough for a book. `allowed` gives the answer.
interface: Python module `permissions.py` with `allowed(member: str, book: str) -> bool`, `True` if the member's age is at least the book's minimum age (it returns a bool, not "yes"/"no", and does not look at available copies); an unknown name raises `KeyError`.
demo: print yes or no for cleo borrowing emma and then for cleo borrowing dune, separated by a space
expect: yes no

## desk (uses bookshelf, permissions)
Lends books and takes them back. When a member asks for a book, `lend` hands it out if the member is old enough for it and not all of its copies are out, and otherwise nothing happens. `bring_back` ends a loan, and `loans` tells which books a member has right now and on which day each of them went out.
interface: Python module `desk.py` with `lend(member: str, book: str, day: int) -> None`, which checks age and free copies itself and silently does nothing if the loan is refused or the member already has that book; `bring_back(member: str, book: str) -> None`, which ends the loan and does nothing if there is none; and `loans(member: str) -> dict[str, int]`, a new dict from each book the member has right now to the day it was lent, `{}` if none; loans are kept in module-level state shared by all callers, empty at program start.
demo: cleo asks for dune on day 2, ada asks for it on day 3 and dan on day 4; ada brings it back and dan asks again on day 5; then print how many books cleo, ada and dan have, in that order, separated by spaces
expect: 0 0 1

## deadlines (uses desk)
Works out when a book that a member has must be back. That is ten days after the day it was lent, or one day later if this would be a Sunday. `due` gives the day.
interface: Python module `deadlines.py` with `due(member: str, book: str) -> int`, the day number on which a book the member has right now must be back, already moved off Sundays (days divisible by 7), with the lending day taken from `desk` so callers do not pass it; raises `KeyError` if the member does not have the book.
demo: ada borrows emma on day 4; print the number of the day on which it must be back
expect: 15

## penalties (uses deadlines)
Here `fine` works out the fine for a book that a member still has on a given day: 0.25 for every day after the day it had to be back, but never more than 3.00.
interface: Python module `penalties.py` with `fine(member: str, book: str, day: int) -> int`, the fine in whole cents (25 per day after the due day, at most 300) on the given day for a book the member has right now, `0` if it is not late; raises `KeyError` if the member does not have the book.
demo: ada borrows emma on day 4; print the fine for it in cents on day 20
expect: 125

## accounts (uses desk, penalties)
Works out what a member owes on a given day, which is the fines for all the books the member still has, added up.
interface: Python module `accounts.py` with `owes(member: str, day: int) -> int`, the total in whole cents of the fines on the given day for all books the member has right now, `0` if there are none.
demo: ada borrows heidi on day 4 and emma on day 8; print what she owes in cents on day 29
expect: 575

## letters (uses desk, deadlines, accounts)
Writes the letter that a member with late books gets on a given day. It has one line for each late book, in alphabetical order, with the name of the book and the number of days it is late, separated by a space. The last line is only the sum that the member owes, in dollars with two digits after the decimal point.
interface: Python module `letters.py` with `letter(member: str, day: int) -> list[str]`, the lines of the letter without newlines: `"<book> <days late>"` for each late book in alphabetical order, then the sum owed in dollars as a bare number such as `"4.25"` with no currency sign or label; returns `[]` if the member has no late books, and prints nothing itself.
demo: ada borrows heidi on day 4, emma on day 8 and dune on day 20; print her letter of day 29 with its lines joined by spaces
expect: emma 11 heidi 14 5.75
