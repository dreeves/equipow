This file is all Claude (Fable 5.2, Opus 5.5).

# The page's data

The three data files that [index.html](../index.html) loads, one that feeds the third, and the files that its links offer to download. Programs write them, and none is edited by hand.

| file | what it holds | written by |
|---|---|---|
| [mstar.js](mstar.js) | `MSTAR`: for each n up to 4096, the lower and the upper bound on m\*(n) and the reason for each | [../pagegen/mstar.py](../pagegen/mstar.py) |
| [pow2.js](pow2.js) | `POW2`: the same for the powers of 2, n = 2^k for k up to 256 | [../pagegen/pow2.py](../pagegen/pow2.py) |
| [progress.js](progress.js) | the state of every search, for the section "Search progress" | [../searchwatch/watch.py](../searchwatch/watch.py), whose watcher rewrites it when a search's entry changes |
| [795280.hex](795280.hex) | The left half of the antisymmetric length-795280 witness of exact order 15, in BGPW’s hex notation | [../pagegen/mstar.py](../pagegen/mstar.py) from [../proofs/sym15.py](../proofs/sym15.py) |
| `N.hex`, e.g. [535440.hex](535440.hex) | The left half of each subsequent order-15 sequence of length N, in the same notation | [../pagegen/mstar.py](../pagegen/mstar.py) from the [published constructions](../proofs/sym15.json) |
| `N.hex` for each N of [../proofs/symcenters.json](../proofs/symcenters.json), e.g. [338784.hex](338784.hex) | The left half of the (−1)^m-symmetric sequence of length N and exact order m, 17 to 19, that is a center of the page's [symmetric constructions](../index.html#symcenters), in the same notation | [../pagegen/mstar.py](../pagegen/mstar.py) from [../proofs/symcenters.py](../proofs/symcenters.py) |
| [progress-earlier.json](progress-earlier.json) | the 26 searches of before 2026-11-11 that ran an hour or more, in the same form, frozen; the page does not load it: the watcher adds its entries to progress.js | made once, from the last data file of the watcher before watch.py |

Each writer states its file's format in its docstring.

Astra: “The [first-exponent table](pow2-firsts.txt) lists each excess `d` and its first catalogue exponent `k`, through excess 686. Running [firstdensity.py](../proofs/firstdensity.py) reproduces it on standard output.”

Astra: “The [unrestricted first-exponent bounds](dyadic-firsts.txt) give the catalogue exponent, a certified upper bound on the unrestricted first, an exact order witnessed there, the power-of-two valuation used for the center, and its proof recipe. Rows marked `catalogue` use the existing construction. The six original `mirror` recipes give exact orders with the required reflection symmetry and display the valuation of the first center. Their prefix layouts and extra tile groups are in the same recipe file as the `heads` rows. A `product` row gives two smaller excesses whose constructed lengths multiply and whose guaranteed orders add. The [split-seam constructions](../proofs/dyadicsplit.json) include ordinary joins (`split`) and a shared center with reflected sides (`split-mirror`). The `split-odd` and `split-odd-mirror` recipes also use odd multiples of the dyadic prefix length. A `split-entropy` row uses the [integer stencil count](../proofs/stencilcount.py). Its prefix can specify the number of factors at each stride, and its filler can specify the multiplicity of each Littlewood polynomial in the expanded product. Each listed order is exact. All [direct constructions](../proofs/dyadicseeds.txt) remain available, including earlier witnesses for the same excess and those superseded by products. Run `python3 -B -I -S proofs/dyadicfirsts.py` from the checkout root to replay all 686 rows, including the [mixed-product recipes](../proofs/dyadicheads.json). Add `--reflections` to count the records and intermediate exponents with exact reflected witnesses. Add `--brackets` to print the lower and upper exponents for every excess.”
