```python
# easel.py
def blank(width, height):
    return [["."] * width for _ in range(height)]


def paint(picture, row, column):
    picture[row][column] = "#"


def show(picture):
    return ["".join(row) for row in picture]
```

```python
# demo_easel.py
import easel

picture = easel.blank(5, 3)
easel.paint(picture, 1, 3)
print(*[row.count("#") for row in easel.show(picture)])
```

```python
# shapes.py
import easel


def rectangle(picture, row, column, width, height):
    for r in range(row, row + height):
        for c in range(column, column + width):
            easel.paint(picture, r, c)
```

```python
# demo_shapes.py
import easel
import shapes

picture = easel.blank(6, 6)
shapes.rectangle(picture, 1, 2, 3, 2)
print(*[row.count("#") for row in easel.show(picture)])
```

```python
# mirrors.py
import easel


def flip(picture):
    rows = easel.show(picture)
    image = easel.blank(len(rows[0]), len(rows))
    for r, row in enumerate(rows):
        for c, pixel in enumerate(reversed(row)):
            if pixel == "#":
                easel.paint(image, r, c)
    return image
```

```python
# demo_mirrors.py
import easel
import mirrors

picture = easel.blank(5, 5)
easel.paint(picture, 1, 0)
print(*[column.count("#") for column in zip(*easel.show(mirrors.flip(picture)))])
```

```python
# census.py
import easel


def count(picture, row):
    return easel.show(picture)[row].count("#")
```

```python
# demo_census.py
import census
import easel

picture = easel.blank(5, 5)
easel.paint(picture, 2, 1)
easel.paint(picture, 2, 3)
print(census.count(picture, 2))
```

```python
# packing.py
import easel


def pack(picture):
    lengths, colour = [0], "."
    for pixel in "".join(easel.show(picture)):
        if pixel != colour:
            lengths.append(0)
            colour = pixel
        lengths[-1] += 1
    return lengths
```

```python
# demo_packing.py
import easel
import packing

picture = easel.blank(4, 4)
easel.paint(picture, 0, 0)
easel.paint(picture, 0, 1)
easel.paint(picture, 1, 2)
print(*packing.pack(picture))
```

```python
# stamps.py
import easel


def stamp(big, small, row, column):
    for r, line in enumerate(easel.show(small)):
        for c, pixel in enumerate(line):
            if pixel == "#":
                easel.paint(big, row + r, column + c)
```

```python
# demo_stamps.py
import easel
import stamps

big, small = easel.blank(5, 5), easel.blank(2, 2)
easel.paint(small, 0, 0)
easel.paint(small, 0, 1)
stamps.stamp(big, small, 2, 1)
print(*[row.count("#") for row in easel.show(big)])
```

```python
# workshop.py
import easel
import mirrors
import shapes
import stamps


def emblem():
    tile, picture = easel.blank(3, 3), easel.blank(6, 6)
    shapes.rectangle(tile, 1, 0, 2, 1)
    stamps.stamp(picture, tile, 0, 0)
    stamps.stamp(picture, tile, 3, 0)
    stamps.stamp(picture, mirrors.flip(tile), 0, 3)
    return picture
```

```python
# demo_workshop.py
import easel
import workshop

print(*[column.count("#") for column in zip(*easel.show(workshop.emblem()))])
```

```python
# archive.py
import census
import packing
import workshop


def record():
    picture = workshop.emblem()
    return census.count(picture, 1), census.count(picture, 4), len(packing.pack(picture))
```

```python
# demo_archive.py
import archive

print(*archive.record())
```
