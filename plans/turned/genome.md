# genome
A small lab tool that finds the proteins hidden in DNA and shows what a mutation does to them.

## freezer
Holds the DNA of three samples, written with the letters A, C, G and T: fly ATGGCTTGGTTAGCTTGGCA, worm GCCTTAAAAATGTTTCATGG, moss TTGACCAGGA. Other modules get the DNA of a sample by its name.
interface: dna(sample) returns the DNA as a string
demo: print the last five letters of the sequence of worm
expect: CATGG

## pairing (uses freezer)
DNA has two strands, and this module works out the second one from the first: the letters come in reverse order, with A and T swapped and C and G swapped.
interface: opposite(dna) takes the DNA itself as a string and returns the opposite strand as a string
demo: print the opposite strand of moss
expect: TCCTGGTCAA

## scissors (uses pairing)
Here `codons` cuts a piece of DNA into codons, which are groups of three letters, and drops any letters left over at the end. Every piece of DNA has six readings: three that start at its first, second or third letter, and then three that start at the first, second or third letter of its opposite strand.
interface: codons(dna, reading) returns the codons as a list of strings; reading is 1, 2 or 3 for the starting letter in the DNA, and -1, -2 or -3 for the starting letter in the opposite strand
demo: for the DNA ACCATGAAAG, print how many codons the reading from its first letter has, then the second codon of the reading from the second letter of its opposite strand, separated by a space
expect: 3 CAT

## ribosome (uses scissors)
Here `translate` turns one reading of a piece of DNA into a protein, one letter for each codon: ATG is M, GCT is A, TGG is W, TTA is L, AAA is K, CAT is H, TTT is F, and any other codon is X. The protein begins with the first ATG and ends just before the next stop codon (TAA, TAG or TGA), or at the end of the DNA if there is none. A reading without ATG gives an empty protein.
interface: translate(dna, reading) returns the protein as a string, empty if there is none; reading is 1, 2 or 3 for the starting letter in the DNA, and -1, -2 or -3 for the starting letter in the opposite strand
demo: for the DNA CATGAAATAGC, print the protein read from its second letter, then the protein read from the third letter of its opposite strand, separated by a space
expect: MK M

## finder (uses freezer, ribosome)
Tries all six readings of a piece of DNA and gives the longest protein among them. If two are equally long, the one from the earlier reading wins.
interface: longest(dna) takes the DNA itself as a string and returns the protein as a string
demo: print the longest protein in fly, then the longest protein in worm, separated by a space
expect: MAWLAW MKHF

## mutations (uses freezer)
Here `mutate` changes a single letter of a piece of DNA into another letter and gives back the changed DNA.
interface: mutate(dna, position, letter) returns the changed DNA as a string; position is an int that counts from 1
demo: change the third letter of moss to C, then print the changed DNA
expect: TTCACCAGGA

## shares (uses freezer)
Here `share` works out what share of the letters in a piece of DNA are G or C.
interface: share(dna) takes the DNA itself as a string and returns a percentage from 0 to 100 as an int, rounded down
demo: print the share of G and C in worm as a whole percentage, without a percent sign
expect: 35

## effects (uses freezer, finder, mutations, shares)
Shows what changing one letter in the DNA of a sample would do: how many letters its longest protein loses, and how much its share of G and C goes up.
interface: effect(sample, position, letter) returns a tuple of two ints, the protein letters lost and the rise in percentage points; position counts from 1
demo: change the eleventh letter of fly to G, then print how many letters its longest protein loses and by how many percentage points its share of G and C goes up, as whole numbers separated by a space
expect: 3 5
