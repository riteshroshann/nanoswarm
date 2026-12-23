```python
# freezer.py
SAMPLES = {"fly": "ATGGCTTGGTTAGCTTGGCA", "worm": "GCCTTAAAAATGTTTCATGG", "moss": "TTGACCAGGA"}


def dna(sample):
    return SAMPLES[sample]
```

```python
# demo_freezer.py
import freezer

print(freezer.dna("worm")[-5:])
```

```python
# pairing.py
PAIRS = {"A": "T", "T": "A", "C": "G", "G": "C"}


def opposite(dna):
    return "".join(PAIRS[letter] for letter in reversed(dna))
```

```python
# demo_pairing.py
import freezer
import pairing

print(pairing.opposite(freezer.dna("moss")))
```

```python
# scissors.py
import pairing


def codons(dna, reading):
    strand = dna if reading > 0 else pairing.opposite(dna)
    return [strand[i : i + 3] for i in range(abs(reading) - 1, len(strand) - 2, 3)]
```

```python
# demo_scissors.py
import scissors

print(len(scissors.codons("ACCATGAAAG", 1)), scissors.codons("ACCATGAAAG", -2)[1])
```

```python
# ribosome.py
import scissors

LETTERS = {"ATG": "M", "GCT": "A", "TGG": "W", "TTA": "L", "AAA": "K", "CAT": "H", "TTT": "F"}
STOPS = {"TAA", "TAG", "TGA"}


def translate(dna, reading):
    protein = ""
    for codon in scissors.codons(dna, reading):
        if protein and codon in STOPS:
            break
        if protein or codon == "ATG":
            protein += LETTERS.get(codon, "X")
    return protein
```

```python
# demo_ribosome.py
import ribosome

print(ribosome.translate("CATGAAATAGC", 2), ribosome.translate("CATGAAATAGC", -3))
```

```python
# finder.py
import ribosome


def longest(dna):
    return max((ribosome.translate(dna, reading) for reading in (1, 2, 3, -1, -2, -3)), key=len)
```

```python
# demo_finder.py
import finder
import freezer

print(finder.longest(freezer.dna("fly")), finder.longest(freezer.dna("worm")))
```

```python
# mutations.py
def mutate(dna, position, letter):
    return dna[: position - 1] + letter + dna[position:]
```

```python
# demo_mutations.py
import freezer
import mutations

print(mutations.mutate(freezer.dna("moss"), 3, "C"))
```

```python
# shares.py
def share(dna):
    return 100 * (dna.count("G") + dna.count("C")) // len(dna)
```

```python
# demo_shares.py
import freezer
import shares

print(shares.share(freezer.dna("worm")))
```

```python
# effects.py
import finder
import freezer
import mutations
import shares


def effect(sample, position, letter):
    before = freezer.dna(sample)
    after = mutations.mutate(before, position, letter)
    lost = len(finder.longest(before)) - len(finder.longest(after))
    return lost, shares.share(after) - shares.share(before)
```

```python
# demo_effects.py
import effects

print(*effects.effect("fly", 11, "G"))
```
