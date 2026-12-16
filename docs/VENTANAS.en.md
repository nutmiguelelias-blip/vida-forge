# Where should we look again?

**V.I.D.A. Forge · Study II · Generation, correction and measurement**

Miguel coordinated this exploration as an amateur researcher. AI models assisted with programming, tests, independent calculations and documentation. Project report dated 16 December 2026, without external peer review.

### Abstract

Two drawings may produce the same observation. We count how many sources fit a measurement to decide where to guide a generator, when to change its pixels and what to ask a second sensor. The three decisions have different information available. We separate their effects using 16 open images, four held-out charts and 30 text generations.

> The signal that helped select a new measurement performed worse than uniform guidance when used inside the generator.

| Decision on 16 references | MSE reduction | 95% interval |
| --- | ---: | ---: |
| Plain adapter versus Base | 1.79% | 0.66 to 3.10% |
| Volume versus uniform guidance | −7.09% | −8.94 to −4.66% |
| Projected versus native protected Base | 55.67% | 53.29 to 58.93% |
| Volume versus random queries | 16.15% | 9.38 to 24.00% |
| Edge and volume versus edge alone | 1.66% | 0.77 to 2.51% |

Each row compares two options on the same scenes. Positive reductions favour the first. Effects are not additive. Guidance received no extra data. Acquisition obtained a second reading at 1,638 positions with equal cost on each side.

### An important limit

No native generation passed all five chart checks under the registered reader. The compositing program could impose the known forms. Given the simulated integer measurements, the projected classical baseline had a lower MSE than any of the tested generative branches.

[Español](VENTANAS.md) · [PDF](VENTANAS.en.pdf) · [Protocol](WINDOW-PROTOCOL.md) · [Text gallery](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html?lang=en)

---

## 1. Two patterns, one observation

A toy camera sees four binary tiles. It reports three numbers, the total, top-row sum and left-column sum. Two originals give the signature (2, 1, 1). Any algorithm that always returns one specific answer to this input must be wrong for the other original. In this case a single additional, noiseless corner measurement resolves the tie.

![Two diagonal patterns and a question that separates them](figures/article/ambiguity-en.svg)

*Figure 1. The corner bit is an additional observation. A generator could draw either diagonal before receiving it.*

### A worst-case rule

Let c(s) count admissible originals yielding exact first reading s. For integer error radius r, a received value can be compatible with 2r + 1 consecutive first readings. Let W be the largest number of originals in any such window. If there is a second integer error of radius e, every alternative in that window requires 2e + 1 disjoint levels.

> Minimum raw levels for the second reading = W × (2e + 1).

The [window law](../formal/conexiones/Ley.lean) allows any second function of the original. It requires identification for every allowed pair of errors without saturation. For four 8-bit values in one channel and r = e = 1, the window spanning sums 509 through 511 contains 33,554,176 originals. A second channel requires 100,662,528 levels. Fixed fields of 10 and 27 bits together exceed the 32-bit input size.

After G28 registration, a [separate study](PESO-DOBLE.md#english) established a minimum largest weight of 443,523 and a minimum total of 446,979 for nonnegative integer weights. After acquisition both readings can be [archived together in 36 bits](CENSO.md#english). This does not change the registered budgets.

### What remains empirical

The [inverse](../formal/conexiones/Inversor.lean) verifies a specific linear reading. A local count of alternatives measures combinatorial ambiguity. It does not establish which alternatives are common in nature or where a model is most likely to be wrong. Those are empirical questions.

---

## 2. Can the models draw the chart?

We fixed [one English prompt](../data/window-generation.json), six seeds and 256 × 256 outputs. It requested a random 16 × 16 grid, a 72-pair star with a cross, the string VIDA42, a slanted edge and two opposing groups of diagonal stripes. No secret bit string was provided. We evaluated grid format and detectable repetition.

| Frozen Base | Protected adapter | Fast Klein |
| --- | --- | --- |
| ![Frozen Base](figures/windows/550319-frozen.png) | ![Protected adapter](figures/windows/550319-protected.png) | ![Fast Klein](figures/windows/550319-fast.png) |

*Figure 2. The first registered seed, 550319. The dots on the left form regular patterns. Plus signs are visible despite the fixed reader’s score.*

| Model | Grid | Star | Word | Edge | Stripes | All |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 0 | 0 | 2 | 0 | 0 | 0 |
| Plain | 0 | 0 | 2 | 0 | 0 | 0 |
| Protected | 0 | 0 | 2 | 0 | 0 | 0 |
| Fast | 0 | 0 | 1 | 0 | 0 | 0 |
| Tiny-SD | 0 | 0 | 0 | 0 | 0 | 0 |

The [original reader](WINDOW-READERS.md) detected periodicity in all six grids from each Klein variant and three from Tiny-SD. The other three were unresolved. The star test requires detection of both 72 pairs and a cross. None passed. A supplementary local search also failed to confirm the star.

The three Base variants shared their initial noise and 50 steps. The adapters only change the final projection. The fast version used four steps. Tiny-SD was added as an exploratory comparison with a different latent space. The Base batch steps totalled 19,391.51 seconds of shared computation. [The thirty images](figures/windows/contacto.pdf) allow readers to see successes missed by automatic grading.

---

## 3. The reader makes mistakes too

The selector split each six-image set into two triplets. It used correlation with the known regions, excluding the entire matrix. The two first candidates in each Klein variant met zero of ten requirements. Selecting one per triplet raised this to one of ten in each variant, the word. Tiny-SD stayed at zero. Two selections per model have little power to evaluate a selector.

### An extra digit that still passed

![Original, redraw and change map for seed 212845](figures/windows/lector.png)

*Figure 3. Fast Klein, seed 212845. Blue shows the fixed windows and green the second locator. Red in the central image highlights outside ink. A 2 appears next to the black edge. The right panel shows absolute change.*

A script repainted five predefined regions using a new grid. All thirty edited images passed. On average 64.52% of their pixels changed. The rest stayed fixed. All thirty retained dark components outside the mask. Deliberately adding a bar outside the specified regions in 24 additional tests also failed to trigger any of the five checks.

### A failed grade with the right word

After seeing the failure we designed the [retrospective T36 test](TEXT-RESULTS.md#english). The first reader looked for lettering in a preset crop. Locating a line by its geometry and using the same OCR engine changed exact VIDA42 recognition from 7 to 24 of 24 Klein outputs. The images stayed unchanged. The second rule located possible crosses in the 24 cases and a questionable intersection in one Tiny-SD image.

We retained the primary grades. The new method needs testing with new prompts. This distinction matters when using a verifier as a signal for training.

[Annotated comparison](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html?model=fast&seed=212845&show=1&lang=en) · [Registered criteria](WINDOW-READERS.md#english)

---

## 4. Reconstruction from noisy sums

Here the answer is known. Each 2 × 2 tile provides three RGB totals, each with uniform integer noise from −1 to 1. Imagine rebuilding a mosaic when given only the total amount of each colour across four tiles. The receiver cannot see the original arrangement.

Eight [GB82 scenes and eight Smithsonian objects](../data/window-photos.json) provide the 16 references in this analysis. Four synthetic charts are reported separately. The crop is 256 × 256 and the first observation costs 61,440 bytes. Identifiers are opaque. Both seeds receive the same observation of a scene.

### Inputs and controls

FLUX.2 Klein Base starts from interpolated sums, shares its internal noise between variants and follows the last six steps of a fifty-step schedule. We compare its original final projection with the two registered adapters. Fast Klein, Tiny-SD and classical controls have different costs. Their operation counts are not assumed equal.

| Method | Native MSE | Projected MSE | Native SSIM | Native LPIPS |
| --- | ---: | ---: | ---: | ---: |
| Frozen Base | 161.86 | 71.02 | 0.810 | 0.145 |
| Plain Base | 158.96 | 71.06 | 0.813 | 0.138 |
| Protected Base | 160.27 | 71.05 | 0.812 | 0.139 |
| Uniform guidance | 102.66 | 67.19 | 0.857 | 0.132 |
| Volume guidance | 109.93 | 67.68 | 0.853 | 0.132 |
| Shuffled guidance | 103.97 | 67.33 | 0.856 | 0.132 |
| Fast Klein | 1904.08 | 190.82 | 0.667 | 0.158 |
| Tiny-SD | 253.50 | 80.37 | 0.706 | 0.200 |
| Repeated mean | 86.32 | 86.31 | 0.886 | 0.104 |
| Classical | 69.44 | 64.93 | 0.897 | 0.112 |
| Network D0 | 72.88 | 69.06 | 0.893 | 0.097 |
| Network D | 68.55 | 65.46 | 0.899 | 0.103 |
| Compatible draw | 2521.60 | 2521.60 | 0.170 | 0.590 |

*Native scores precede measurement consistency. Projection uses the recorded sums. MSE is the mean squared difference over RGB values from 0 to 255. Smaller is better. We average the two seeds within each scene.*

[Protocol](WINDOW-PROTOCOL.md) · [Configuration](../data/window-reconstruction.json) · [Adapter training](BASE-PROTOCOL.md)

---

## 5. Guidance during generation

Local volume H sums the base-two logarithms of the counts of compatible quadruples across channels. We rank volume on a 16 × 16 grid. Lower volume means a stronger pull towards the measured input. Uniform guidance applies 0.25 everywhere. Shuffled guidance retains the same gains as H and permutes their positions.

![Native error reduction relative to the control in each row](figures/contrasts/guide-en.svg)

*Figure 4. Negative values mean higher MSE. Each guidance rule uses protected Base with the same observations and steps. Position matters. Volume guidance lost to uniform guidance on 13 of 16 images.*

Against unguided protected Base, uniform guidance reduced MSE by 35.95% and volume guidance by 31.41%. Mean absolute differences between the two outputs per scene decreased from 6.40 to 3.40 and 3.67 levels respectively. This measures similarity across two seeds. It does not establish collapse or perceived quality.

The [G30 precision control](ROUNDING.md) modified how the map was calculated. Rounding the sums changed mean MSE of volume guidance by 0.0047% on the first seed. Compared with using distance to mid-gray alone, the full map improved MSE by 0.41%.

---

## 6. Picking the next blocks

We selected 1,638 of 16,384 positions without their answers. Edge selection uses squared variation among neighbouring measurements. The combined rule multiplies that variation by normalized volume. Each mask used 16,384 bits, added measurements 132,678 and alignment two. Including the first observation, each message took 80,073 bytes.

![Effects of query policy by image type](figures/contrasts/ask-en.svg)

*Figure 5. Random queries gave MSE 63.96 on photos and 693.34 on charts. Each series has its own baseline. Volume queries improved on random queries for 13 photos and all four charts.*

On photos, combining edges and volume gave 42.92 versus 43.65 for edges alone, winning on 14 of 16 scenes. The [worst-case bound](ROBUST.md) favoured minimax on every comparison of seed pairs, but its observed MSE was 15.20% higher than the edge rule. On charts the volume-only selection reduced MSE by 65.94% versus random.

On photos the point estimate for volume exceeded the 10% ceiling we had anticipated. Its 9.38% to 24.00% interval still includes 10%. The extra measurement recovered content at the requested locations. Other positions retained the previous reconstruction.

---

## 7. What each correction guarantees

Euclidean projection onto the band of compatible sums cannot increase distance to an original in the band. Rounding can break that property. For truth (4, 5, 4, 4), going from (4, 4, 4, 4) to (5, 4, 4, 4) fixes the total but increases squared loss from 1 to 2.

The [certificate](../formal/CertifiedChange.lean) checks a proposal p and its correction q. Subtracting their losses at truth x leaves an expression linear in x plus a constant.

> Loss change = ‖q‖² − ‖p‖² + 2 (p − q) · x.

A change passes if the largest possible increase over all admissible sources is nonpositive. Protection applies to the aggregate loss of four intensities in one channel. An individual pixel or a perceptual measure may still get worse.

For protected Base, 666,765 of 1,466,108 proposed changes passed. The certificate avoided all local increases, leaving 10.32% higher MSE than applying the full integer projection.

![Cost of rejecting changes that could make the initial prediction worse](figures/contrasts/bound-en.svg)

*Figure 6. Declined changes left the initial values in place. For this variant 50.82% of the sums remained outside the band.*

[1,057,003 finite checks](../results/windows/finite-checks.json) · [Check changes](../results/windows/cuts.json) · [Audit](../results/windows/audit.json)

---

## 8. One approximate hint per block

Should we spend the extra information on a few exact measurements or send a small correction everywhere? The digital sender in G31 knows the source. It considers 169 intensity detail patterns and sends the selected index. Index zero allows abstention.

To protect index j against an additive integer error bounded by one, transmit 3j + 1. Integer division by three recovers j. Nine bits accommodate 170 fully protected centres. We used 169. Including the registered reservation, both the hints and the fixed comparator with 1,638 edge queries cost 18,633 extra bytes each.

| Receiver, 16 references | MSE | Exact RGB blocks |
| --- | ---: | ---: |
| Projected mean alone | 86.306 | 10.01% |
| Mean with edges | 48.986 | 20.00% |
| Mean with filtered axial code | 18.383 | 10.82% |
| Mean with filtered multiaxial code | 11.687 | 10.79% |
| Protected Base with edges | 43.647 | 10.30% |
| Protected Base with multiaxial hints | 11.126 | 0.33% |

The filtered multiaxial code reduced MSE by **76.14%** versus edges for the mean receiver. The paired 95% interval was 69.21% to 79.94% with 10,000 bootstrap samples. It won on 13 of 16 scenes. Full block matches decreased. A sensor intended to record small codes exactly might favour the other design.

### When the filter protects a block

For the mean receiver the sender rejects a correction if any allowed configuration of sum errors could increase block squared error. This removed all 423 increases seen without the multiaxial filter. Applied to Base, the same message reduced mean error against the projected proposal yet worsened 37,508 of 524,288 blocks in these images. The guarantee depends on the receiver.

[Channel geometry](SMALL-CHANNEL.md) · [G31 tables](../results/windows/small/summary.json) · [Verification](../results/windows/small/review.json)

---

## 9. From nine bits to one

The individual field reduces the dictionary. The sparse alternative transmits nine-bit words at prearranged sites. The group method uses one word to identify both a position in a group and the detail to apply there. The sender can choose using the original. The receiver learns the location from the message itself.

![Three curves and the one-bit controls in 16 images](figures/rates/photos-mean-en.svg)

*Figure 7. Reductions use the fixed comparator. A two-bit field transmits one safe symbol. A one-bit field cannot fit the required error margins. One bit per block on average can still transmit shared nine-bit words.*

With groups and a two-bit budget, mean reduction was 35.65%. Its individual 95% interval was 26.50% to 40.09%. Because 28 alternatives are explored in this branch, we also report an approximate simultaneous band. The lower bound was 7.93% at two bits and 22.19% at three.

The first point crossing for individual fields occurred at five bits, outside the predicted range of six through eight. A more favourable result can also falsify a prediction.

[Complete table](figures/rates/TABLE-en.md) · [Branch intervals](../results/windows/rates/contrasts.csv) · [Budget](../results/windows/rates/budget.csv)

---

## 10. Does it replicate on twenty other objects?

The second sample contains Smithsonian baskets, minerals, orchids, quilts and teapots. We committed to this exam before learning the preceding outcome. It repeats the mean receiver. The check against the original 16 images covered 320 pairs. The minimum fingerprint distance was 18, above the exclusion threshold of 9.

![Replication on twenty objects](figures/rates/transfer-mean-en.svg)

*Figure 8. G32R. At nine bits, mean MSE went from 123.322 to 24.164. The 80.41% reduction had an individual interval of 77.43% to 82.48%. Two of twenty objects got worse.*

The first grouped crossing of 20% again occurred at two bits, and the first sufficient simultaneous lower bound occurred at three. The one-bit reduction was 1.98%. Eight of twenty objects improved. The median change was −3.67%. Two objects worsened when moving from three bits to four.

If the comparator budget also falls to one bit per block, its position mask alone would use up the budget. That baseline keeps the mean with no new data. Relative to it, one-bit grouping improved MSE by 40.02%. The comparator changes the conclusion.

[Registered predictions](../results/windows/transfer/prediction.md) · [Per-object data](../results/windows/transfer/scenes.csv) · [Replication](RATE-TRANSFER.md)

---

## 11. How to check the findings

We froze [queries](../results/windows/requests.json), [answers](../results/windows/receipts.json) and [reconstructions](../results/windows/outputs.json) in that order. G31 and G32 messages were committed separately before scoring. Hashes detect file changes. Process separation was a procedural control on one local computer.

### Numerical reproduction

A [second program independent of the evaluator](../scripts/window_external_audit.py) scored all 6,880 outputs again. It checked 2,080 masks and 6,814,080 queried blocks when counting both seeds. Across 25,559,040 channel quadruples, no certified change increased squared loss. The [audit](../results/windows/audit.json) found neither MSE discrepancies nor unauthorized changes outside requested positions.

The [table replay](../review/check_tables.py) reconstructed 8,876 G28–G30 comparisons. We resampled paired scenes 10,000 times within strata of sizes 8, 4 and 4, using seed 712634. Four charts were treated separately. Intervals at this stage are descriptive. The bit sweep also has its own simultaneous band.

### Resources and limitations

On a 4 GB GTX 1650, the 40 primary Base batches produced 240 outputs in 27,351 recorded seconds. The rounding extension produced 60 outputs in 7,413 seconds. Fast Klein used 3,566 seconds and Tiny-SD used 53 seconds. Timings include shared stages. They are neither comparable latencies nor energy estimates. [Logs](../results/windows/tables/costs.csv) include model calls and peak allocator memory.

Only two seeds per scene and one text instruction were studied. Automated format tests can miss valid content. No human judgements were collected. To challenge a conclusion, match the information and costs on both sides, publish seeds and retain unfavourable results.

[Tables](../results/windows/tables/means.csv) · [Criteria](WINDOW-GRADING.md) · [Replication](WINDOW-REPLAY.md) · [Contributors](CONTRIBUTIONS.md)
