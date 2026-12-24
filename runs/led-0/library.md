# library
The lending desk of a small village library, where days are counted in whole numbers and day 1 is a Monday.

## bookshelf
Holds the books, each with the number of copies the library owns and the age from which it may be borrowed: emma 2 copies from age 12, dune 1 copy from age 14, heidi 3 copies from age 6. Other modules look up both numbers by the name of the book.
interface: Python module bookshelf.py (as with all modules here: plain module-level functions, import by module name, demo only under `if __name__ == "__main__":`, books and members are lowercase str names, days are int); `copies(book: str) -> int` returns the number of copies owned and `min_age(book: str) -> int` the age in years from which it may be borrowed (that age itself is enough); both raise KeyError for an unknown book
demo: print the number of copies of emma and the age from which it may be borrowed, separated by a space
expect: 2 12

## membership
Holds the members and their ages: ada 34, ben 9, cleo 13, dan 20. Other modules look up the age of a member.
interface: membership.py; `age(member: str) -> int` returns the member's age in years; raises KeyError for an unknown member
demo: print the age of ben
expect: 9

## permissions (uses bookshelf, membership)
Decides whether a member is old enough for a book. `allowed` gives the answer.
interface: permissions.py; `allowed(member: str, book: str) -> bool` (member first) returns True if the member's age is at least the book's minimum age, else False (a bool, not "yes"/"no"; only the demo prints those words); ignores whether copies are available; KeyError for an unknown member or book
demo: print yes or no for cleo borrowing emma and then for cleo borrowing dune, separated by a space
expect: yes no

## desk (uses bookshelf, permissions)
Lends books and takes them back. When a member asks for a book, `lend` hands it out if the member is old enough for it and not all of its copies are out, and otherwise nothing happens. `bring_back` ends a loan, and `loans` tells which books a member has right now and on which day each of them went out.
interface: desk.py; keeps all loans in module-level state shared by all callers, empty at import; `lend(member: str, book: str, day: int) -> bool` checks age and free copies itself, records the loan and returns True, or changes nothing and returns False if the member is too young, all copies are out or the member already has that book (so at most one copy of a book per member); `bring_back(member: str, book: str) -> None` ends the loan (no day argument), KeyError if there is no such loan; `loans(member: str) -> dict[str, int]` returns a fresh dict of only the books the member has right now, mapping book name to the day it was lent, in no promised order, {} if none
demo: cleo asks for dune on day 2, ada asks for it on day 3 and dan on day 4; ada brings it back and dan asks again on day 5; then print how many books cleo, ada and dan have, in that order, separated by spaces
expect: 0 0 1

## deadlines (uses desk)
Works out when a book that a member has must be back. That is ten days after the day it was lent, or one day later if this would be a Sunday. `due` gives the day.
interface: deadlines.py; `due(member: str, book: str) -> int` returns the day number by which a book the member has right now must be back, already moved past Sunday (it looks up the lending day in desk itself; the book is late only on days greater than this one); KeyError if the member does not have the book
demo: ada borrows emma on day 4; print the number of the day on which it must be back
expect: 15

## penalties (uses deadlines)
Here `fine` works out the fine for a book that a member still has on a given day: 0.25 for every day after the day it had to be back, but never more than 3.00.
interface: penalties.py; `fine(member: str, book: str, day: int) -> int` returns the fine in whole cents (not dollars) as of `day` for a book the member still has, 25 per day after the due day, already capped at 300, and 0 if it is not late; KeyError if the member does not have the book
demo: ada borrows emma on day 4; print the fine for it in cents on day 20
expect: 125

## accounts (uses desk, penalties)
Works out what a member owes on a given day, which is the fines for all the books the member still has, added up.
interface: accounts.py; `owes(member: str, day: int) -> int` returns the sum in whole cents (not dollars) of the fines as of `day` for all books the member has right now, 0 if there are none; books already brought back do not count
demo: ada borrows heidi on day 4 and emma on day 8; print what she owes in cents on day 29
expect: 575

## letters (uses desk, deadlines, accounts)
Writes the letter that a member with late books gets on a given day. It has one line for each late book, in alphabetical order, with the name of the book and the number of days it is late, separated by a space. The last line is only the sum that the member owes, in dollars with two digits after the decimal point.
interface: letters.py; `letter(member: str, day: int) -> str` returns (does not print) the letter as lines joined by "\n" with no trailing newline: one line "<book> <days late>" per late book in alphabetical order, where days late is `day` minus the due day (not capped), then a last line with only the sum owed in dollars such as "5.75", without a currency sign or other words; returns "" if the member has no late books
demo: ada borrows heidi on day 4, emma on day 8 and dune on day 20; print her letter of day 29 with its lines joined by spaces
expect: emma 11 heidi 14 5.75
