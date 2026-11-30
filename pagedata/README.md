This file is all Claude (Fable 5.2).

# The page's data

The three data files that [index.html](../index.html) loads, and one that feeds the third. Programs write them, and none is edited by hand.

| file | what it holds | written by |
|---|---|---|
| [mstar.js](mstar.js) | `MSTAR`: for each n up to 4096, the lower and the upper bound on m\*(n) and the reason for each | [../pagegen/mstar.py](../pagegen/mstar.py) |
| [pow2.js](pow2.js) | `POW2`: the same for the powers of 2, n = 2^k for k up to 256 | [../pagegen/pow2.py](../pagegen/pow2.py) |
| [progress.js](progress.js) | the state of every search, for the section "Search progress" | [../searchwatch/watch.py](../searchwatch/watch.py), whose watcher rewrites it when a search's entry changes |
| [795280.hex](795280.hex) | The left half of the antisymmetric length-795280 witness of exact order 15, in BGPW’s hex notation | [../pagegen/mstar.py](../pagegen/mstar.py) from [../proofs/sym15.py](../proofs/sym15.py) |
| `N.hex`, e.g. [535440.hex](535440.hex) | The left half of each subsequent order-15 sequence of length N, in the same notation | [../pagegen/mstar.py](../pagegen/mstar.py) from the [published constructions](../proofs/sym15.json) |
| [progress-earlier.json](progress-earlier.json) | the 26 searches of before 2026-11-11 that ran an hour or more, in the same form, frozen; the page does not load it: the watcher adds its entries to progress.js | made once, from the last data file of the watcher before watch.py |

Each writer states its file's format in its docstring.

Astra: “The [first-exponent table](pow2-firsts.txt) lists each excess `d` and its first catalogue exponent `k`, through excess 686. Running [firstdensity.py](../proofs/firstdensity.py) reproduces it on standard output.”
