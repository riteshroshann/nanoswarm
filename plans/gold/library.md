```python
# bookshelf.py
BOOKS = {"emma": (2, 12), "dune": (1, 14), "heidi": (3, 6)}


def copies(book):
    return BOOKS[book][0]


def youngest(book):
    return BOOKS[book][1]
```

```python
# demo_bookshelf.py
import bookshelf

print(bookshelf.copies("emma"), bookshelf.youngest("emma"))
```

```python
# membership.py
AGES = {"ada": 34, "ben": 9, "cleo": 13, "dan": 20}


def age(member):
    return AGES[member]
```

```python
# demo_membership.py
import membership

print(membership.age("ben"))
```

```python
# permissions.py
import bookshelf
import membership


def allowed(member, book):
    return membership.age(member) >= bookshelf.youngest(book)
```

```python
# demo_permissions.py
import permissions

print(*("yes" if permissions.allowed("cleo", book) else "no" for book in ("emma", "dune")))
```

```python
# desk.py
import bookshelf
import permissions

OUT = {}


def lend(member, book, day):
    taken = sum(book == other for _, other in OUT)
    if permissions.allowed(member, book) and taken < bookshelf.copies(book):
        OUT[member, book] = day


def bring_back(member, book):
    del OUT[member, book]


def loans(member):
    return {book: day for (owner, book), day in OUT.items() if owner == member}
```

```python
# demo_desk.py
import desk

desk.lend("cleo", "dune", 2)
desk.lend("ada", "dune", 3)
desk.lend("dan", "dune", 4)
desk.bring_back("ada", "dune")
desk.lend("dan", "dune", 5)
print(*(len(desk.loans(member)) for member in ("cleo", "ada", "dan")))
```

```python
# deadlines.py
import desk


def due(member, book):
    day = desk.loans(member)[book] + 10
    return day + 1 if day % 7 == 0 else day
```

```python
# demo_deadlines.py
import deadlines
import desk

desk.lend("ada", "emma", 4)
print(deadlines.due("ada", "emma"))
```

```python
# penalties.py
import deadlines


def fine(member, book, today):
    late = max(0, today - deadlines.due(member, book))
    return min(300, 25 * late)
```

```python
# demo_penalties.py
import desk
import penalties

desk.lend("ada", "emma", 4)
print(penalties.fine("ada", "emma", 20))
```

```python
# accounts.py
import desk
import penalties


def owed(member, today):
    return sum(penalties.fine(member, book, today) for book in desk.loans(member))
```

```python
# demo_accounts.py
import accounts
import desk

desk.lend("ada", "heidi", 4)
desk.lend("ada", "emma", 8)
print(accounts.owed("ada", 29))
```

```python
# letters.py
import accounts
import deadlines
import desk


def letter(member, today):
    late = {book: today - deadlines.due(member, book) for book in desk.loans(member)}
    lines = [f"{book} {late[book]}" for book in sorted(late) if late[book] > 0]
    return "\n".join([*lines, f"{accounts.owed(member, today) / 100:.2f}"])
```

```python
# demo_letters.py
import desk
import letters

desk.lend("ada", "heidi", 4)
desk.lend("ada", "emma", 8)
desk.lend("ada", "dune", 20)
print(" ".join(letters.letter("ada", 29).splitlines()))
```
