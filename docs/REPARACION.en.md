# When is it safe to correct?

**V.I.D.A. Forge · Study IV · One reading, four pixels and two decisions**

Miguel coordinated this project as an amateur researcher. AI models helped implement, verify and document the work. 16 December 2026. Experimental report without external peer review.

### The question

A sensor adds four intensities. Its reading may be off by one. We want to adjust a digital proposal while ensuring that the total squared error of the group cannot increase for any original consistent with the reading. Requiring the adjusted image itself to match the reading can make that guarantee impossible.

> We give an exact rule for deciding when both requirements can hold. In the conflict case, enforcing agreement costs an additional 1 + 2d in worst-case loss change.

The distance d is measured from the entry of the unrestricted solution closest to black or white. The cost is a sum of squares. The result holds for four integers in one channel and a sum with integer error of at most one. It is [formalised in Lean](../formal/RoundPlan.lean).

### Did this help on photographs?

We rescored 16 previously studied images with FLUX.2 Klein Base and the protected adapter. The cautious rule reduced mean squared error by **9.55%** against the earlier safety filter and by **0.22%** against conventional integer projection. A further 15.10% of the groups remained outside the allowed band. A classical method achieved lower mean error.

The correction uses existing measurements. It required no new generation, no additional measurement and no weight adjustment. The comparison is retrospective. The theorem protects the group. A single pixel can get worse.

[Try the four tiles](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?lang=en) · [Español](REPARACION.md) · [PDF](REPARACION.en.pdf) · [Replay and sources](REPARACION-REPLAY.md#english)

---

## 1. Four twos and a surprise

The proposal starts with four tiles of value 2 on a scale from 0 to 5. Their sum is 8. The sensor reads 14. There are 240 possible originals because the true sum can be 13, 14 or 15.

![Four choices for a reading of 14](figures/round/sum14-en.svg)

*Figure 1. The maximum is the largest error increase over the initial proposal across all 240 possible originals. A negative value guarantees a smaller error even in the worst case.*

Raising all entries by one gives four threes. This helps all 240 originals but adds to 12. We could increase the first 3 to 4 to reach 13. Six originals would be worse off than at the start. Leaving that 3 alone and raising the other three instead gives 15 and improves every one of the 240 originals.

For the original (0, 3, 5, 5) the initial error is 23. The sum-13 answer raises it to 24. The sum-15 answer lowers it to 12. Other originals may have different gains. Both adjustments meet the reading.

The unrestricted optimum has worst change −6. The distance from 3 to white, here equal to 5, is two. Requiring agreement with the reading costs five.

> −6 + (1 + 2 × 2) = −1.

The [interactive example](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?lang=en&example=14) lets you try all 240 possibilities. Lean uses a different one of the four tied positions for the remaining 3.

---

## 2. A reading worth leaving unresolved

All four entries now equal 4 on a scale from 0 to 255. The reading is 18. The original may add up to 17, 18 or 19. The proposal sums to 16. Adding one to the first tile seems natural. When does it hurt?

If the true first intensity is a, the error changes by (5 − a)² − (4 − a)², or 9 − 2a. This is positive when a is between zero and four.

![Counts of originals by first intensity](figures/round/sum18-en.svg)

*Figure 2. For each sum s and value a between 0 and s, the other three positions admit (s − a + 2)(s − a + 1)/2 allocations. Counts are added over the three sums. No uniform photographic distribution is assumed.*

**This adjustment harms 2,315 of the 4,010 possible originals.** The smallest worst-case increase without enforcing the sum is zero. Requiring agreement costs 1 + 2 × 4 = 9. Every matching integer correction risks at least nine units of additional error for some admissible original.

With a reading of zero and the same input, the cautious rule returns four zeros. Even its smallest improvement over the proposal is 56 units. These two examples illustrate why a policy may decline to enforce a reading.

[Try 18](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?lang=en&example=18) · [Try zero](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?lang=en&example=0) · [Python rule](../vida_forge/safe_band.py)

---

## 3. The optimisation problem

Let p be an integer proposal in the four-dimensional box with entries from 0 to M. A measurement independent of the generator observes the sum of the original x plus an integer error of −1, 0 or 1. The reading is stored without clipping. Its range extends from −1 to 4M + 1.

Given y, let X contain all integer points in the box with sums in the interval from L = max(0, y − 1) to U = min(4M, y + 1). The loss E(q, x) is the sum of squared differences over the four coordinates.

> R(q) = maximum over x in X of [E(q, x) − E(p, x)].

A nonpositive R ensures that group error cannot increase. No prior distribution on the originals is assumed. A maximising original may depend on q.

| Question | Allowed answers | Objective |
| --- | --- | --- |
| R37 | Entire integer box | Minimise R |
| R38 forced | Only points in X | Minimise R |
| R38 cautious | Entire integer box | Enforce membership in X when safe |

If p belongs to X, keep it. This gives zero. Any other answer has positive loss at x = p. If the sum of p exceeds U, replace every entry v with M − v and the reading with 4M − y. This reflection preserves both the loss and the measurement condition. It suffices to consider proposals with sum below L.

### What is protected

The comparison always uses the same starting point p. It gives a bound on a group, with no per-pixel guarantee, calibrated probability or claim about colour or visual appeal. It requires the true original to be in X. Misalignment or an incorrect tolerance invalidates the application.

[Formal definitions](../formal/SafeRound.lean) · [Measurement protocol](WINDOW-PROTOCOL.md)

---

## 4. The best protection without a sum constraint

Define a(k) by adding k to each entry of p and capping at M. Find a nonnegative integer k at which the sum equals L, or two consecutive levels whose sums strictly bracket L. Such a level exists since the final sum reaches 4M.

Let n be the number of entries of a(k) below M and let r be the gap to L. If r is zero, choose that level. Otherwise each active coordinate can increase by one. If 2r is smaller than n, round the common shift down. If 2r is greater than or equal to n, round up. Write j for the selected level and b for a(j).

### An attainable bound

> W = −E(p, b) + 2j × (sum of b − L).

For every admissible x the change in loss is the sum of 2(bᵢ − pᵢ)(bᵢ − xᵢ) minus E(p, b). Replacing bᵢ − pᵢ by j gives an upper bound. Whenever they differ, bᵢ equals M and bᵢ − xᵢ is nonnegative. Since the sum of x is at least L, the change is at most W.

### Why no other integer answer can do better

Construct two originals with sum L. If b already sums to L use b twice. If the discrepancy is one unit, adjust it in a different active coordinate for each witness. If it is two units, use disjoint pairs of active coordinates. There is room because we rounded to the nearest level. Each witness attains W and their mean differs from b by at most half a unit in every coordinate.

Hence b is a nearest integer to that mean in each coordinate. It minimises the sum of the two losses. No other integer answer can improve both losses strictly. At least one witness enforces a change of at least W against every competitor. This proves equality. Keeping p was allowed, so W ≤ 0.

[Witnesses in Lean](../formal/RoundPlan.lean) · [Implementation](../vida_forge/safe_rounding.py)

---

## 5. The exact price of matching the reading

If b already matches, W remains optimal in X. If it misses with upward tie-breaking, its sum can only be L − 1. At least three active coordinates must remain. With four entries, rounding up overshoots L by at most two units. Rounding down leaves a positive gap r with 2r below n, so r = 1 and n is three or four.

The interval then runs from the sum of b plus one to its sum plus three. Let d be the smallest distance to an endpoint among the four entries.

> d = min { minᵢ bᵢ, M − maxᵢ bᵢ }.

The smallest worst change among matching answers is **W + 1 + 2d**. A matching integer answer has no risk of increasing group loss if and only if this quantity is nonpositive.

### Two ways to attain the bound

When the black endpoint is closer, raise one smallest entry by one. The resulting sum is L. The additional loss relative to b is 1 + 2(bᵢ − xᵢ), at most 1 + 2d since xᵢ is nonnegative.

When the white endpoint is closer, leave a largest entry i unchanged and raise the other three by one. These three entries have room to increase. The resulting sum is L + 2. The additional loss satisfies

> 3 + 2 × (sum of b − sum of x + xᵢ − bᵢ) ≤ 1 + 2d.

Here the sum of x is at least L and xᵢ does not exceed M. When the two strategies tie we raise one entry. The same reasoning works for a decrease by reflecting the intensity scale.

This proves an upper bound. We still need to rule out every other correction that might have a smaller worst change.

[Constructions in Lean](../formal/SafeBand.lean) · [Both outputs in Python](../vida_forge/safe_band.py)

---

## 6. Ruling out every better alternative

Consider an arbitrary matching output q and write e = q − b. Its four increments sum to 1, 2 or 3. Some index i has eᵢ at least one and another index j has eⱼ at most zero. Let N be the sum of squared entries of e. This is a positive integer.

### A third position

Select a coordinate u with 2eᵤ + 1 ≤ N. We can forbid one position in advance. If none of the three remaining positions worked, each would satisfy N ≤ 2eᵤ ≤ 2eᵤ² because all entries are integers. Adding gives 3N ≤ 2N, a contradiction.

When d is positive, exclude j. When d is zero, exclude the only saturated position in b, if there is one. At least three entries have room to increase.

### Construct an original that tests q

Start at b. Remove d units at i, add d units at j and finally add one unit at u. The first transfer fits by the definition of d. For positive d, u differs from j and the final unit fits even when u equals i. When d is zero, u is also unsaturated.

This x sums to L and leaves every saturated entry of b unchanged. Consequently the change from p to b for this original is exactly W. The further increase from b to q against this same original is

> N + 2d(eᵢ − eⱼ) − 2eᵤ ≥ 1 + 2d.

This uses eᵢ − eⱼ ≥ 1 and the choice of u. The competing q was arbitrary. For each candidate there exists an admissible original enforcing a change of at least W + 1 + 2d. Together with the previous construction this establishes the exact price of the additional constraint.

[Lower bound](../formal/SafeBand.lean) · [Statement for all readings](../formal/RoundPlan.lean)

---

## 7. From a failure to a verification

The early R37 hybrid tried a favourable allocation at the nearest sum and, if necessary, the higher common shift. On the smallest scales it appeared to recognise every case with a safe matching answer. The reading of 14 in section 1 disproved this generalisation. We retained the code and the failure.

### Two enumeration controls

For R37 we used maxima M = 1, 2 and 3. All 4,843 combinations of proposal and reading were checked against every answer in the integer box and every compatible original. Across 51,938,259 triples, both tie-breaking policies attained the unrestricted optimum.

For R38 we tested M from 1 through 6. Only the initial proposal was sorted because a common permutation preserves the optimal value. For each proposal and reading we retained every order of the original and every matching answer.

| M | Inputs | No safe matching answer | Missed by hybrid |
| --- | ---: | ---: | ---: |
| 1 to 3 | 725 | 72 | 0 |
| 4 | 1,330 | 110 | 0 |
| 5 | 2,898 | 210 | 6 |
| 6 | 5,670 | 366 | 22 |
| Total | 10,623 | 758 | 28 |

After checking 914,989,005 triples, R38 agreed with the optimal values and existence decisions on all 10,623 inputs. The two counts of inputs use different domains. Enumeration checks the implementation on small scales.

### From small cases to the general statement

Lean Core 4.36.0 checked both bounds and the edge cases, including reflection for decreases. The 40 public theorems rely only on standard axioms. The NumPy implementation was checked separately. Section 11 describes the negative control.

[R37 counts](../results/rounding-safe/finite.json) · [R38 counts](../results/rounding-band/finite.json) · [Lean log](../formal/rounding-axioms.txt)

---

## 8. The price on known images

We reused the 16 open 256 × 256 references from [Study II](VENTANAS.en.md). The primary comparison uses two seeds of FLUX.2 Klein Base with its protected adapter. Each image contains 16,384 blocks of four pixels and three channels per block. This gives 1,572,864 channel groups. These are related observations.

![Measurement agreement, harm and mean error](figures/round/risk-en.svg)

*Figure 3. Harm is measured against the initial proposal for the same image and seed. A group is harmed if its sum of squares increases. MSE is the average per pixel component.*

The R38 cautious output matches 18,435 more readings than the R37 hybrid without losing any previously matched readings. That is 1.17 percentage points. The relative mean error reduction between these two versions is 0.0196%.

In the cautious output, 1,114,159 individual pixel components suffered greater error. The other values in each group of four offset this harm. The group guarantee cannot establish that a letter or small structure was preserved.

Forcing agreement achieved lower mean error but harmed 28,333 groups. A policy that requires safety should report all 237,432 residual inconsistencies of the cautious option.

[Results by image](../results/rounding-band/cases.csv) · [Bounds audit](../review/band_scores.py)

---

## 9. Which baseline did it beat?

The earlier filter withheld each correction whose maximum harm was positive. Standard projection enforced the sum and rounded without this risk check. We compare the R38 cautious decision with both baselines.

![Error change in sixteen photographs](figures/round/each-en.svg)

*Figure 4. Each row averages two seeds on the same measurement. Values show percentage reductions in MSE. The two columns have different scales.*

The reduction against the filter was 9.55%, with a 95% interval of 6.43% to 14.63%. Against projection it was 0.22%, from 0.16% to 0.31%. The shell si-seashell-04 worsened by 0.033% against projection. The gb-haze scene lost 0.004% against the R37 hybrid.

We used 100,000 paired bootstrap samples of photos with replacement within each source and subject group, eight GB82 images, four bowls and four shells. The seed was 370016. Intervals describe this known sample.

[R37 controls](../results/rounding-safe/summary.json) · [R38 results](../results/rounding-band/summary.json)

---

## 10. One criterion across thirteen methods

The cautious rule accepts an RGB proposal and independent readings. Its input can come from a generator, a classical estimate or a small network. Each row uses the same postprocessing with no extra bits or model calls.

| Proposal | Initial MSE | Cautious MSE | Gain (%) | Unmatched (%) |
| --- | ---: | ---: | ---: | ---: |
| Base frozen | 161.86 | 70.87 | 9.66 | 14.85 |
| Base plain | 158.96 | 70.91 | 9.42 | 15.44 |
| Base protected | 160.27 | 70.89 | 9.55 | 15.10 |
| Uniform guidance | 102.66 | 67.08 | 8.59 | 18.69 |
| Volume guidance | 109.93 | 67.57 | 8.53 | 18.42 |
| Shuffled guidance | 103.97 | 67.21 | 8.54 | 18.64 |
| Fast Klein | 1904.08 | 189.88 | 1.51 | 2.31 |
| Tiny-SD | 253.50 | 80.16 | 7.17 | 13.67 |
| Repeated mean | 86.32 | 86.32 | 0.00 | 22.65 |
| Classical | 69.44 | 64.86 | 2.91 | 16.41 |
| Network D0 | 72.88 | 68.96 | 3.34 | 21.03 |
| Network D | 68.55 | 65.34 | 2.78 | 21.10 |
| Admissible draw | 2521.60 | 2521.60 | 0.00 | 0.00 |

*Results on 16 photographs. Relative reductions compare with the earlier safety filter for the same method. Divide the cautious mean MSE by that control’s mean MSE and subtract the ratio from one. Lower MSE is better.*

The classical method yielded MSE 64.86. The best generative branch yielded 67.08 with uniform guidance. The random draw that already matched the readings retains an error of 2,521.60. A reconstruction can satisfy the sensor and still miss badly.

Four procedural charts were kept outside this table. On protected Base their error reduction against the previous filter was 0.15%. The twenty scenes and all methods together covered 25,559,040 channel groups. The cautious rule worsened none against their own starting points.

[Catalogue](../data/window-photos.json) · [Timing](../results/rounding-band/times.json) · [Generation costs](VENTANAS.en.md)

---

## 11. How to check or challenge the result

We recorded [seven R37 predictions](../results/rounding-safe/prediction.md) and committed [2,080 outputs](../results/rounding-safe/lock.json). After identifying the hybrid failure we recorded [six R38 predictions](../results/rounding-band/prediction.md) and committed [1,040 outputs](../results/rounding-band/lock.json). The first series was left unchanged. A separate program checked every worst-case bound, sum constraint and outcome on the known originals.

### Checking the proof

All six checkers accepted the export of 40 public Lean theorems. In a temporary copy we replaced one proof with the proof of a different statement. Four checkers rejected the mismatch. Two, lean4lean and nanoda, terminated with internal errors. These errors do not count as clean rejections. The [log](../formal/rounding-axioms.txt) records fingerprints and dependencies.

### Related work

[Capped projection by Wang and Lu](https://arxiv.org/abs/1503.01002) and [sum-preserving rounding by Cont and Heidari](https://arxiv.org/abs/1501.00014) study related constraints. [Eldar, Ben-Tal and Nemirovski](https://webee.technion.ac.il/Sites/People/YoninaEldar/Download/EBN04c.pdf) studied risk differences in linear estimation. Here we hold a proposal fixed and compare losses of four integers for each possible truth. We make no global priority claim.

### Two different challenges

A counterexample to the formula needs a valid scale, proposal and reading for which the claimed optimum fails. A mismatch between the formal definitions and the interpretation is also relevant. To evaluate practical use, hold out new scenes before choosing metrics. Retain losses against every rival and report the readings that remain unmatched.

No human study, physical prototype or external validation was performed. Third-party images and models retain their own licences. The original code is MIT licensed.

[Reproduction](REPARACION-REPLAY.md#english) · [Code](https://github.com/nutmiguelelias-blip/vida-forge) · [Contributions](CONTRIBUTIONS.md#english)
