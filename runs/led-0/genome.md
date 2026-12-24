# genome
A small lab tool that finds the proteins hidden in DNA and shows what a mutation does to them.

## freezer
Holds the DNA of three samples, written with the letters A, C, G and T: fly ATGGCTTGGTTAGCTTGGCA, worm GCCTTAAAAATGTTTCATGG, moss TTGACCAGGA. Other modules get the DNA of a sample by its name.
interface: Python file `freezer.py`; `get_dna(name: str) -> str` takes a lowercase sample name (`"fly"`, `"worm"` or `"moss"`) and returns its full DNA as an uppercase string of A, C, G, T; an unknown name raises `KeyError`.
demo: print the last five letters of the DNA of worm
expect: CATGG

## pairing (uses freezer)
DNA has two strands, and this module works out the second one from the first: the letters come in reverse order, with A and T swapped and C and G swapped.
interface: Python file `pairing.py`; `opposite_strand(dna: str) -> str` takes an uppercase DNA string (not a sample name) and returns its opposite strand, already reversed and with A/T and C/G swapped, as an uppercase string of the same length.
demo: print the opposite strand of moss
expect: TCCTGGTCAA

## scissors (uses pairing)
Here `codons` cuts a piece of DNA into codons, which are groups of three letters, and drops any letters left over at the end. Every piece of DNA has six readings: three that start at its first, second or third letter, and then three that start at the first, second or third letter of its opposite strand.
interface: Python file `scissors.py`; `codons(dna: str, reading: int) -> list[str]` takes a DNA string and a reading number from 0 to 5 (0, 1, 2 = starting at the first, second, third letter of `dna`; 3, 4, 5 = starting at the first, second, third letter of its opposite strand, which `codons` works out itself, so always pass the original DNA) and returns the three-letter codons in order, stop codons included and leftover letters dropped; the list is empty if there are none, and any other reading number raises `ValueError`.
demo: for the DNA ACCATGAAAG, print how many codons the reading from its first letter has, then the second codon of the reading from the second letter of its opposite strand, separated by a space
expect: 3 CAT

## ribosome (uses scissors)
Here `translate` turns one reading of a piece of DNA into a protein, one letter for each codon: ATG is M, GCT is A, TGG is W, TTA is L, AAA is K, CAT is H, TTT is F, and any other codon is X. The protein begins with the first ATG and ends just before the next stop codon (TAA, TAG or TGA), or at the end of the DNA if there is none. A reading without ATG gives an empty protein.
interface: Python file `ribosome.py`; `translate(dna: str, reading: int) -> str` takes the original DNA string and a reading number from 0 to 5, numbered exactly as in `scissors.codons` (0-2 = first to third letter of `dna`, 3-5 = first to third letter of its opposite strand), and returns the protein as a string with one letter per codon, including the leading M from the first ATG, excluding the stop codon, with X for unlisted codons, and `""` if the reading has no ATG.
demo: for the DNA CATGAAATAGC, print the protein read from its second letter, then the protein read from the third letter of its opposite strand, separated by a space
expect: MK M

## finder (uses freezer, ribosome)
Tries all six readings of a piece of DNA and gives the longest protein among them. If two are equally long, the one from the earlier reading wins.
interface: Python file `finder.py`; `longest_protein(dna: str) -> str` takes a DNA string (not a sample name; get it from `freezer.get_dna` first) and returns only the longest protein string among readings 0 to 5, with the lowest reading number winning ties, and `""` if every reading is empty.
demo: print the longest protein in fly, then the longest protein in worm, separated by a space
expect: MAWLAW MKHF

## mutations (uses freezer)
Here `mutate` changes a single letter of a piece of DNA into another letter and gives back the changed DNA.
interface: Python file `mutations.py`; `mutate(dna: str, position: int, letter: str) -> str` takes a DNA string (not a sample name), a position counted from 1 (1 = first letter, so the eleventh letter is 11) and the new uppercase letter (A, C, G or T), and returns the changed DNA as a new string of the same length; a position outside 1 to `len(dna)` raises `ValueError`.
demo: change the third letter of moss to C, then print the changed DNA
expect: TTCACCAGGA

## shares (uses freezer)
Here `share` works out what share of the letters in a piece of DNA are G or C.
interface: Python file `shares.py`; `share(dna: str) -> float` takes a DNA string (not a sample name) and returns the share of letters that are G or C as an unrounded fraction from 0.0 to 1.0 (not a percentage; callers multiply by 100 and round themselves), and 0.0 for empty DNA.
demo: print the share of G and C in worm as a whole percentage, without a percent sign
expect: 35

## effects (uses freezer, finder, mutations, shares)
Shows what changing one letter in the DNA of a sample would do: how many letters its longest protein loses, and how much its share of G and C goes up.
interface: Python file `effects.py`; `effect(name: str, position: int, letter: str) -> tuple[int, int]` takes a sample name as in `freezer.get_dna`, a position counted from 1 and the new uppercase letter, and returns `(letters_lost, gc_points_up)`, where `letters_lost` is the length of the longest protein before minus after and `gc_points_up` is the G and C share after minus before in percentage points, computed as `round(100 * (after - before))`; either number is negative if the change goes the other way.
demo: change the eleventh letter of fly to G, then print how many letters its longest protein loses and by how many percentage points its share of G and C goes up, as whole numbers separated by a space
expect: 3 5
