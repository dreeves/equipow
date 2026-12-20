# 480:13 — the search seen through mirror pairs: what it explains and what it does not buy

Written 2026-12-17 (UTC) after reading equipow.dreev.es, the sourcery ledger through its entry of 2026-12-16 16:13, AGENTS.md and the agents' handoff file (repository commit 7ec2772).

## Summary

- **480:13 is still open.** Nothing here settles it, and I found no change to the running search that I can show to be a large speed-up.
- I rewrote the problem in mirror pairs (positions j and 479−j) and measured an LP walk of my own in those terms on six keys of the hardest level (mod-11 energy 12, mod-13 energy 12). That gives a picture of what the walk's frontier is made of, and it rules out, with numbers, the ways of strengthening or reorganising the search that this picture suggests (section 4).
- One exact but small saving came out of it: 296 of the 5,692 keys at that level are their own mirror image, and each of those can be walked at about half cost by dropping, at the end of mod 17, the rows that are the mirror image of another row (section 2, item 6). That is about 2.6% of the level if those keys cost what the others cost.
- By the project's own forecast of 2026-12-16 08:35 PST (118 days, band 65 to 206, on nine chains at about 0.75 of a core each) the remaining work is about 19,000 core-hours of that Mac (band about 10,500 to 33,000). The work is independent key by key, so more cores shorten it in proportion.

Everything numerical below is floating-point LP (HiGHS) on sampled rows, or a heuristic count. None of it is a certificate.

## 1. State of the search, as read from the log

- The campaign of form trees is paused; a "price walk" runs instead. It fixes a key (the residue profiles mod 7, 11, 13), then pins one class-sum form at a time mod 17, 19, 23 (stages 1 to 56), 29 (to 84), then 31 and 37 for leftovers, and prices each candidate row with a fast dual ascent whose result is checked in exact integers.
- At 06:30 PST on December 16, 70,503 keys were open: 28,232 at (20,12), 15,987 at (16,16), 11,088 at (16,12), 9,504 at (12,16), 5,692 at (12,12). The first (12,12) key took 6,038 CPU seconds and 91 million parents; that level is about 92% of what is left.
- The agents measured and dropped: reordering primes, a greedy coordinate order, LLL coordinates, warm starts, longer ascents, an LP per row, symmetry of keys, skipping checks of kept candidates.

## 2. The mirror split (exact statements)

Write f_j = g_j + h_j and f_(479−j) = g_j − h_j for j = 0..239. In a ±1 sequence exactly one of g_j, h_j is ±1 and the other is 0: pair j is *agreeing* (g_j ≠ 0) or *opposing* (h_j ≠ 0). The log already uses these words: Astra proved at least 22 pairs of each kind, and at least 104 opposing pairs in most of the hardest keys.

1. **Moments.** Order 13 holds exactly when g has vanishing centred moments of degrees 0, 2, …, 12 and h has vanishing centred moments of degrees 1, 3, …, 11. The symmetric part alone is a ternary palindrome of order 14.
2. **Profiles.** For a modulus M let σ(c) = 479 − c mod M. With G_c = (D_c + D_σ(c))/2 and H_c = (D_c − D_σ(c))/2, G depends on g only and H on h only. For a prime p ≥ 17 the profile is a polynomial of degree at most p − 14 in t = c − c0 mod p (c0 the class fixed by σ); G is its even part and H its odd part, with (p − 13)/2 free residue parameters each (2 + 2 at 17, 3 + 3 at 19, 5 + 5 at 23).
3. **Parity glue.** G_c + H_c ≡ n_c (mod 2) for each class c ≠ c0, where n_c is the class size. Symmetric forms and antisymmetric forms each take values on a grid of step 2p, but only one combination in 2^((p−1)/2) satisfies the glue (1 in 256 at 17, 1 in 512 at 19).
4. **The relaxation.** The box −1 ≤ f ≤ 1 is the diamond |g_j| + |h_j| ≤ 1. Call Σ|g_j| the G-mass and Σ|h_j| the H-mass. A ±1 solution has G-mass + H-mass = 240 exactly; the LP only has ≤ 240. The two halves of the problem meet only in these 240 capacity rows.
5. **Mass transfer (a valid cut).** In any row R of the walk, every solution has G-mass ≤ 240 − min over LP(R) of the H-mass, and the same with G and H exchanged.
6. **Self-mirror keys.** The map f_j → −f_(479−j) sends g to −g and keeps h. It maps a key to itself exactly when all three of its profiles are antisymmetric under σ. At (12,12) that is 4 × 2 × 64 = 512 of the 22,176 triples; the map f_j → f_(479−j) fixes the 2 × 2 × 20 = 80 all-symmetric triples. These counts reproduce the project's 5,692 keys by Burnside: (22,176 + 512 + 80)/4 = 5,692. So 256 + 40 = 296 keys carry a symmetry that acts on the rows of their own walk: for the 256, the symmetric part of every residue profile changes sign and the antisymmetric part is fixed. At a stage where every pinned modulus is complete, a row whose profiles are larger than their mirror image in some fixed order can be dropped, because its subtree is the mirror image of a kept row's subtree. This needs no LP. In my sample of 254 rows of such a key at the end of mod 17 the symmetric profile was never zero, so the rule would drop half of the rows there and halve everything after mod 17. (A sign condition on a single symmetric form does less: each short symmetric form mod 17 was zero on 43% to 50% of those rows.) The log's "keys are already orbits, so symmetry offers nothing more" is right for the other 5,396 keys and misses this stabiliser.

## 3. Measurements

### 3.1 Set-up

Code: `walk480.py`. LP in mirror-pair variables (960 columns, 240 capacity rows) or in the 480 sign variables. Base rows: 13 moments, zero class sums mod 3, 4, 5 and the key's profiles mod 7, 11, 13 (50 independent rows). Walk coordinates: for p = 17, 19, 23 an LLL-reduced basis of the forms (weights that are polynomials of degree ≤ 12 mod p), constant direction removed, each prime's coordinates ordered by LP width at the root, grid step 2p.

This is not the project's walk: its base has 59 rows and extra early stages (I believe the mod-9 profile among them), which mine lacks, so my frontiers are larger than the project's and absolute sizes should not be compared.

Frontier sizes are estimated by keeping a uniform sample of 300 rows per stage: all children of the sampled rows are generated and 300 of them are kept. Two runs of the same key differed by a factor 3 at the peak. After the peak the sample thins and dies out before the true frontier does, so the mod-23 figures are unreliable.

### 3.2 Frontier sizes for six keys

| Key | Type | Root LP mass G / H | Rows at end of mod 17 | Sum over mod-19 stages | Peak (stage) | Rows at end of mod 19 (sample left) | Sum over all stages run |
|---|---|---|---|---|---|---|---|
| FR12 (run 1) | all three profiles antisymmetric | 0.0 / 149.0 | 1.8e5 | 1.3e9 | 6.0e8 (46) | 2.8e7 (39) | 6.3e9 |
| FR12 (run 2, stopped after mod 19) | all three profiles antisymmetric | 0.0 / 149.0 | 1.8e5 | 4.6e8 | 6.7e7 (30) | 1.3e7 (58) | 4.6e8 |
| FRb | all three profiles antisymmetric | 0.0 / 146.0 | 2.3e5 | 1.8e8 | 2.0e7 (27) | 1.8e6 (26) | 2.0e8 |
| PG | all three profiles symmetric | 154.0 / 0.0 | 3.4e5 | 1.0e9 | 1.3e8 (30) | 2.3e7 (53) | 1.4e9 |
| MX12 | mod 7 and 11 antisymmetric; mod 13 mixed, 2 of 6 class pairs symmetric | 26.0 / 136.0 | 1.4e5 | 5.8e7 | 7.7e6 (26) | 2.6e5 (10) | 6.1e7 |
| MXk1b | mod 7 and 11 antisymmetric; mod 13 mixed, 2 of 6 class pairs symmetric | 26.0 / 127.5 | 4.2e5 | 8.8e8 | 1.1e8 (27) | 1.7e7 (48) | 1.2e9 |
| MXk2 | mod 7 and 11 antisymmetric; mod 13 mixed, 4 of 6 class pairs symmetric | 52.0 / 126.0 | 3.3e5 | 1.8e9 | 2.4e8 (42) | 5.2e7 (65) | 3.8e9 |

"Sum" is the sum over stages of the estimated number of frontier rows, the analogue of the project's count of parents. The full profiles of the keys are in the JSON files.

Five of the six keys have sums between 2 × 10^8 and 6 × 10^9 and one has 6 × 10^7. In this small sample the size has no visible relation to whether the key is its own mirror image. Given the sampling error and the thinning of the samples (last count in the seventh column), differences below a factor of about 5 mean nothing.

### 3.3 The mass ledger along the walk

Joint LP minima for sampled frontier rows (medians, with 10% and 90% quantiles), in pairs out of 240:

Key FR12:

| Stage | Modulus | Estimated rows | Rows sampled | G-mass | H-mass | Total | Share with total ≤ 230 | ≤ 220 |
|---|---|---|---|---|---|---|---|---|
| 4 | 17 | 606 | 100 | 19 (3–42) | 156 (149–177) | 200 (167–228) | 94% | 81% |
| 8 | 17 | 3.0e4 | 100 | 29 (12–50) | 161 (149–177) | 210 (185–230) | 90% | 72% |
| 12 | 17 | 1.6e5 | 100 | 37 (21–50) | 166 (155–180) | 216 (198–228) | 92% | 67% |
| 16 | 17 | 1.8e5 | 100 | 48 (36–60) | 169 (156–183) | 221 (205–232) | 83% | 42% |
| 20 | 19 | 2.9e6 | 100 | 51 (35–62) | 167 (155–180) | 225 (210–233) | 78% | 36% |
| 25 | 19 | 7.3e7 | 100 | 45 (36–58) | 163 (154–174) | 222 (207–232) | 78% | 46% |
| 30 | 19 | 2.2e8 | 100 | 47 (38–56) | 167 (159–176) | 224 (212–233) | 81% | 30% |
| 34 | 19 | 2.8e7 | 39 | 49 (39–58) | 166 (161–176) | 224 (214–233) | 74% | 33% |
| 40 | 23 | 2.6e8 | 100 | 50 (40–57) | 170 (164–176) | 228 (214–234) | 66% | 23% |
| 46 | 23 | 6.0e8 | 100 | 49 (43–54) | 173 (169–179) | 227 (222–233) | 69% | 0% |

Key MX12:

| Stage | Modulus | Estimated rows | Rows sampled | G-mass | H-mass | Total | Share with total ≤ 230 | ≤ 220 |
|---|---|---|---|---|---|---|---|---|
| 4 | 17 | 650 | 100 | 29 (26–52) | 138 (136–153) | 199 (173–223) | 94% | 87% |
| 8 | 17 | 3.0e4 | 100 | 47 (32–65) | 147 (136–161) | 217 (194–231) | 89% | 61% |
| 12 | 17 | 2.1e5 | 100 | 51 (37–67) | 152 (142–164) | 220 (202–232) | 87% | 48% |
| 16 | 17 | 1.4e5 | 100 | 55 (44–69) | 156 (145–169) | 223 (210–233) | 75% | 38% |
| 20 | 19 | 1.5e6 | 100 | 55 (46–67) | 156 (146–167) | 224 (212–232) | 78% | 34% |
| 25 | 19 | 7.0e6 | 100 | 56 (49–66) | 161 (152–169) | 225 (219–233) | 73% | 14% |
| 30 | 19 | 3.9e6 | 100 | 58 (51–69) | 163 (154–170) | 229 (222–235) | 56% | 4% |


- Most rows sit 7 to 35 pairs below capacity all the way.
- The symmetric part of a typical row has LP mass 45 to 58. It is never zero at the end of mod 17 (0 of 254 sampled rows in the pure-antisymmetric key), because the parity glue forces a nonzero symmetric profile for all but one parity pattern in 256.
- The caps that today's proven bounds give (G-mass ≤ 136, H-mass ≤ 218) remove no sampled row at any stage. Caps at the values my heuristic counts suggest are the truth for the first key (G-mass ≤ 68, H-mass ≤ 200) remove at most 1% of its rows.
- A blanket "tax" would need to be large: rows whose total mass is at most 230 (a tax of 10 pairs) are 66% to 94% of the frontier at every sampled stage of the first key; at most 220 (a tax of 20 pairs), 30% at the mod-19 peak and none at the mod-23 peak.

### 3.4 The frontier at the end of mod 17, in split coordinates

For 60 sampled rows of each of the first two keys I split the mod-17 profile into its symmetric part a and antisymmetric part b and enumerated every symmetric profile compatible with b.

| | FR12 | MX12 |
|---|---|---|
| Rows analysed | 60 | 60 |
| Symmetric profiles per antisymmetric profile, harmonic mean | 7.6 (range 2–94) | 6.3 (range 1–52) |
| Distinct symmetric profiles among all sampled rows | 245 of 254 | 174 of 186 |
| LP cost of the symmetric profile, Σ\|a_c\|: median (10%–90%) | 50 (32–64) | 49 (38–60) |
| One-sided minimal H-mass of the antisymmetric profile | 161 (151–176) | 149 (140–160) |
| Joint minimal total mass | 222 (208–231) | 221 (208–231) |
| Conflict: joint total minus the two one-sided masses | 7 (1–14) | 20 (13–30) |
| G budget (240 − joint minimal H-mass) minus Σ\|a_c\| | 21 (13–33) | 36 (24–45) |
| Crossed pairs (a of one row, b of another) LP-feasible | 133 of 200 | 126 of 200 |
| Infeasible crossed pairs whose one-sided masses sum above 240 | 4 of 67 | 0 of 74 |
| log2 of the heuristic number of integer symmetric parts within budget | 39 (16–58) | 46 (24–69) |
| Rows with that number below 1 | 0 of 60 | 2 of 60 |

- The symmetric profile is not determined by the antisymmetric one, but nearly: 6 to 8 per antisymmetric profile, on harmonic average.
- Profiles taken from different frontier rows are LP-compatible about two times in three, and when they are not, the plain sum of the two one-sided masses almost never shows it (4 of 67 and 0 of 74 infeasible pairs). The conflicts are positional.
- The cheapest way for the LP to realise a symmetric profile a is mass Σ|a_c|, spread thinly inside each class pair, with zero profile at every other modulus. A real symmetric part cannot be spread: by a maximum-entropy count, integer symmetric parts with a given mod-17 profile start to exist around Σ|a_c| + 7 to 15 pairs (three profiles examined in detail). But the rows' budgets (240 minus the row's minimal H-mass) are 13 to 33 pairs above Σ|a_c| (10% to 90% quantiles, first key), and the same count gives 2^15 to 2^58 integer symmetric parts within budget for the first key's rows (2^24 to 2^69 for the second). So exact integer knowledge of the symmetric part at mod 17 would remove almost none of these rows (0 of 60 and 2 of 60).

### 3.5 Where the work is

In a second run of the first key I recorded which rows at the end of mod 17 the later frontier descends from. Sorting those 250 rows by slack (240 minus the minimal total mass):

Share of the frontier at each later stage that descends from each third:

| Stage | Low-slack third (2–14 pairs) | Middle third (14–23) | High-slack third (23–61) |
|---|---|---|---|
| 17 | 14% | 34% | 52% |
| 18 | 6% | 29% | 65% |
| 20 | 1% | 11% | 88% |
| 24 | 0% | 3% | 97% |
| 28 | 0% | 1% | 99% |

The rows that are close to capacity at the end of mod 17, the ones where integer arguments about forced signs can bite, are numerous and carry almost none of the later work. The work descends from rows with 23 to 60 pairs to spare.

## 4. Ideas tested

| Idea | Test | Result |
|---|---|---|
| Add cuts from support bounds: G-mass ≤ 240 − (least number of opposing pairs), H-mass ≤ 240 − (least number of agreeing pairs) | LP widths of 36 forms mod 17 and 19 at the root of one mixed case; survival of sampled rows at 11 stages | Mean squared half-width 17.44 with no cap, 17.43 at caps 89/199, 16.85 at 85/185, 16.31 at 80/180. Along the walk, see 3.3: no row lost at the proven caps, at most 1% at the heuristic ones. No gain. |
| Mass transfer (section 2, item 5) with integer lower bounds on the symmetric part | Heuristic counts for 120 rows (3.4) | The budgets are far above where integer symmetric parts begin. No gain at the end of mod 17. |
| Prove such integer bounds with one-sided LP trees | Symmetric-part tree with 30 symmetric forms mod 19, 23, 29 and a mass budget, for one row's profile (Σ\|a_c\| = 40) | At budget 42: 1,006 nodes in 120 s, not closed, 100 leaves LP-feasible with all 30 forms pinned. At 44: 1,046 nodes, 180 such leaves. The one-sided relaxation cannot see that the symmetric part is ternary. |
| Walk the symmetric and antisymmetric coordinates of a prime separately and join the two lists through the glue | Three rows at the end of mod 17 (slack 18, 28, 35): exact half-walks mod 19, all glue-compatible pairs tested, against the joint walk from the same row | The joint children agree (0, 0 and 1). Cost in row-stages: joint 14, 136, 1,925; split 58, 395, 4,115 plus 0, 1, 496 joint tests. The half-walks see too much slack: of 496 glue-compatible pairs one was feasible. Worse than the joint walk. |
| Decide pairs of one-sided rows by their masses alone | Crossed pairs in 3.4 | Detects 4 of 141 infeasible pairs. Useless. |
| Sharper coordinates from prime powers | LP half-widths at the root, in grid steps, of dual-lattice coordinates | mod 17: 3.5 to 4.3; mod 19: 3.8 to 4.8; mod 23: 3.8 to 5.9. mod 9: 2.8 (six coordinates; I believe the project already pins these). mod 25: 7.1 to 10.4. mod 27: nothing below 6.6 beyond the six mod-9 ones. mod 49: nine at 4.2, the rest above 8.2. mod 121: the narrowest have half-width 2.0 at step 2, the full range of a sum of four signs; I did not look further. |
| The nine sharp mod-49 coordinates | They are block first moments T = Σ_s s·D_(c+7s) of a class c mod 7 whose sum is ±49, fixed mod 7 (Codex's H_a of December 14 reduced mod 7) | Twelve such forms (three multipliers for each of the four sparse classes) have half-width 4.2 steps each, but they are nearly independent of each other and of the mod-p forms: by a sampled estimate the twelve together allow about 4 million value combinations at the root. They would multiply the frontier, not cut it. |

Why these fail has one cause. The LP lets the symmetric part be a thin fractional layer that satisfies each prime's profile at the cost of that profile alone; the cost does not add up across primes, and nothing short of integrality of g makes it add up. The parity glue is the only place where the two halves constrain each other beyond capacity, and the walk's generic coordinates already carry it.

## 5. What I would pass on to the agents

1. The mirror rule for the 296 self-mirror keys (section 2, item 6). It is exact arithmetic on completed profiles. The factor 2 is an argument, not a measurement: the one walk I ran with a sign condition (on a single class-pair sum, which removes fewer rows) came out larger than its control, 2.3 × 10^5 against 1.1 × 10^5 estimated rows at the end of mod 17 with samples of 200, which can only be sampling noise.
2. Do not spend time on: support caps, one-sided bounds for the symmetric or antisymmetric part by LP trees, factoring a prime's stages into two half-walks, moduli 25, 27, 49, 121.
3. Filters applied at the end of mod 17 should be judged by the work under the rows they remove, not by the number of rows: by 3.5 the two differ by orders of magnitude. (Astra's log says the same of one of its filters: it rejected more than a quarter of the sampled rows and saved under 2% of the later work.)
4. The frontier of a hard key is LP-real and its size is set by rows with tens of pairs of spare capacity. A real gain needs a relaxation that charges for fractional sharing of a mirror pair between g and h, or integer reasoning about the symmetric part. I did not find a cheap one.

## 6. Limits of this work

- Floating-point LP throughout; sampled frontiers with errors of a factor 2 to 3 near the peak and worse after it; six keys in all, two of them studied in detail.
- My relaxation lacks the project's extra base rows, so sizes are not the project's sizes.
- The integer thresholds are maximum-entropy estimates, not proofs. They were within 0 to 2 bits of exact counts on small cases (n = 24 to 40) checked earlier in this work.
- Earlier parts of this work (the 18-case table of LP masses and heuristic support ranges, and the one-sided budget trees) are in the JSON files listed below.

## 7. Files

- `walk480.py`: the LP walk in mirror-pair and sign variables, sampling, split and mass analyses, dual-lattice coordinates for odd moduli, the mod-49 block-moment forms.
- `mirror480.py`: one-sided LPs and trees, lattices of residue profiles, short symmetric and antisymmetric forms.
- `analyze_walk.py`, `zsummary.py`: the tables above from the JSON files.
- `walk480_data.zip`: the raw results (one JSON per run).
