# How much can one more bit help?

**V.I.D.A. Forge · Study III · Sequential measurement and digital coding**

Miguel coordinated the exploration as an amateur researcher. AI models assisted with code, verification and documentation. Experimental report dated 16 December 2026. No external peer review.

### The challenge

The sender holds an image. The receiver knows the channel sums of each 2 × 2 block with bounded integer noise. We allowed the sender another 2,048 bytes per image, averaging one additional bit per block. Our target was at least 20% less mean error than querying exactly 1,638 blocks chosen by edge strength.

> On 80 fresh images, digital coding reduced error by 43.45%. A two-round simulation reduced it by 23.08%. The former uses the digital reference, the latter simulates detections.

| Method | Mean MSE | Reduction | 95% interval |
| --- | ---: | ---: | ---: |
| Edge control | 134.31 | Reference | — |
| Direct count | 103.97 | 22.59% | 19.96 to 25.27% |
| Two simulated rounds | 103.32 | 23.08% | 20.45 to 25.75% |
| Digital coding | 75.95 | 43.45% | 39.48 to 48.25% |

The registered intervals resample entire images within eight categories. Regrouping by author credit in a subsequent analysis moved the lower endpoint for two rounds to 19.994%. The digital method retained a lower bound of 38.76%.

### When to use it

An extra hint is worth evaluating if the first measurement is mandatory. The total packet size is 63,488 bytes. When the whole budget is available to store an image, JPEG 4:4:4 achieves much lower error. Section 10 reports this additional comparison.

[Español](PISTAS.md) · [PDF](PISTAS.en.pdf) · [Results by photo](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?lang=en&study=digital) · [80-photo protocol](WAVE-TEST.md#english)

---

## 1. The price of a hint

We ask whether a small budget can cut mean image error by at least 20%. Each original is oriented, converted to 8-bit RGB and centre-cropped to 256 × 256. The unit under evaluation is this crop. Pixels outside the crop and original file bytes are beyond the task.

Every four-pixel block supplies three sums. Each sum has an independent uniformly drawn integer error of −1, 0 or 1, without clipping. Each recorded integer takes ten bits. The 16,384 blocks need 61,440 initial bytes. Both parties know this digital measurement. The sender also retains the original crop.

| Component | Extra bits | Extra bytes |
| --- | ---: | ---: |
| Edge baseline | 149,062 before padding | 18,633 |
| One average bit per block | 16,384 | 2,048 |
| Of those, decisions or data | 14,336 | 1,792 |
| Of those, channel protection | 2,048 | 256 |

The edge baseline selects by variation among neighbouring sums. It sends 16,384 position bits and three 27-bit integers for each of 1,638 blocks that can be resolved exactly. The last byte contains two padding bits. The simple version keeps a repeated mean elsewhere. A stronger version uses a context estimate learned on seven development images.

### Protecting fourteen answers

An integer j packs fourteen binary decisions. We send 3j + 1 through a sixteen-bit field with integer error at most one. Integer division by three returns j. This assumes one error per word. Independent bit flips would be a different channel.

> 61,440 + 2,048 = 63,488 bytes, equivalent to 7.75 bits per RGB pixel.

The extra bit is an average per block. Distribution of shared software and calibration is excluded. Explicitly charging for each query address changes how many measurements fit. We test this separately.

---

## 2. The next question

In the [six-state game](SIX-STATES.md), two of four tiles are on. Each individual reading has an independent probability of reversal of 1/6. We enumerated all fixed plans and solved the adaptive tree recursively. In a static scene the optimal plans tied at one, two and three questions. At four, final risk went from 0.118051 to 0.115174, a 2.437% expected reduction. Redrawing the state on every turn erases the advantage.

### Twenty Smithsonian objects

In the [first photographic study](SEQUENCE-RESULTS.md), the receiver keeps sixteen possible local corrections. In the registered variant eight are the negatives of the other eight and preserve the same sum. It selects the next batch for its expected error reduction. Each received word eliminates inconsistent alternatives.

![Differences by object and selective coverage curve](figures/pregunta-en.svg)

The adaptive plan achieved 6.60% less error than the better fixed plan with the same hypotheses. It lost to group selection with context at the same byte cost. Opposite signs alone showed no clear advantage. The second plot shows a warning that motivated a separate test.

---

## 3. An answer that changes when saved

A fractional estimate can match all the data and cease to do so when converted to integer pixels. In the first photographic experiment, the mean of the surviving alternatives agreed with all 286,720 responses. Rounding introduced 142 contradictions across 141 blocks.

For those blocks we enumerated combinations of the integers immediately above and below each component. We also included surviving candidates from the catalogue. We kept the closest to the mean among those satisfying the measurements. No additional measurement bit was requested.

### The cost of restoring consistency

The 142 contradictions disappeared. Of the modified blocks, 95 improved, 42 worsened and 4 tied. Mean error went from 56.549164 to 56.548993. The paired interval for relative reduction, −0.000093% to +0.000956%, contains zero. The demonstrated gain was consistency.

![Integer constraint on four tiles](figures/article/rounding-en.svg)

*Figure 2. The four tiles add up to 4 ± 1 and the top row adds up to less than the bottom row. We compare four possible originals. Each example uses summed squared error.*

The [Lean counterexample](INTEGER-CUT.md#english) proves that any integer answer satisfying the inequality increases the error on one or more of those four witnesses relative to the initial answer. A fractional answer improves all 51 compatible integer originals. The example was constructed after the failure was observed. The [interactive version](https://nutmiguelelias-blip.github.io/vida-forge/web/decidir.html?lang=en) shows all 51 possibilities.

---

## 4. Two passes and a physical assumption

The [two-pass program](WAVE-KNOWN.md#english) arrived with a table for twenty known images and a separate historical example. The reproduction matched all 21 rows. Mean error dropped by 31.22% against edges. Nine images reached 20% and five worsened. On Earthrise, excluded from that average, error increased by 248.35%.

### How the simulation works

For each of three orientations the sender compares the brightness fraction p on the positive side with the receiver’s estimate q. It can calculate p because it retains the original. The first pass checks 10,752 magnitudes. The second asks for the sign of 3,584 contrasts. Both ends share the same history.

Each question draws a detection count from a Poisson distribution with mean λ. It then counts binomial successes. The direct counter uses probability p. For magnitude queries, the two-mode alternative uses the following probability at visibility V.

> P = p(1 − q) + (1 − p)q − 2V√[p(1 − p)q(1 − q)]

With V = 1 and p = q the ideal port goes dark. This assumes a phase relation supplied by the simulator. A JPEG supplies digitized intensities. We measured no optical phase and built no device. Both counting mechanisms can be simulated using classical arithmetic. We report expected detections separately from electrical energy.

### The validation question

On the pilot, the direct counter already achieved a 30.34% reduction against edges. The two-mode advantage over the direct counter was 1.26%. This motivated [separate comparisons](WAVE-TEST.md#english) for detector type, light level and the cost of specifying the next address.

---

## 5. The cost of specifying an address

The [digital control](DIGITAL-TEST.md#english) gives the sender direct access to RGB and the initial observation. The receiver computes a context prediction from the sums and seven public training images. The residual is expressed in three Haar contrasts per block. The sender can send signs and levels in a shared intensity direction or choose a difference between channels and pay for the choice.

If k positions in a group of n are active, we only need to distinguish among the possible subsets. The message pays for the count and one index. Both sides can repeat the same ordering calculation from the first observation. The sender still has to communicate which positions in this order need changes.

> Position index cost = ceiling of log₂ of C(n, k).

This applies enumerative coding. A 32-bit header and 32-bit checksum leave 14,272 payload bits before protection. The sender compares up to three shortlisted options and can keep the context prediction. It selects a single frame. The receiver decodes without the original.

| Synthetic target | Exact edge queries | Received |
| --- | --- | --- |
| ![Known target](figures/packet/original.png) | ![Edge control](figures/packet/bordes.png) | ![Decoded crop](figures/packet/recibida.png) |

*Figure 3. On this known drawing, MSE fell from 958.29 to 128.53, but only 8,362 of 16,384 blocks were exact. The packet and local calibration allow [reproduction](PACKET.md#english).*

On four practice images, a first attempt using a DEFLATE-compressed table reduced mean error by only 13.63% against edges. We selected another recipe using these examples and obtained 41.72%. On all twenty known images, including those four, it reached 45.98%. This selection on development data requires a separate test.

---

## 6. Testing on fresh photographs

The exam retained all 80 Wikimedia Commons images. Questions, packets and reconstructions were frozen before reference scoring. We checked 3,160 internal pairs and 8,320 pairs against previous files. Minimum 63-bit fingerprint distances were 14 and 12, above the exclusion threshold of 9.

![Method comparison and intervals](figures/wave/targets-en.svg)

*Figure 4. Changes relative to edge queries. Each simulation is first averaged over three runs per photo. Intervals resample photos within each category 100,000 times, seed 34261215.*

Two rounds improved on 74 images. On 43 images the reduction reached 20%. Direct counts were close. Against this control the reduction was 0.63%, with an individual interval of 0.51% to 0.78%. Against the strongest of fifteen protected alternatives the simultaneous band ran from −3.33% to 4.59%.

Digital coding had lower MSE than two rounds on all 80 images, a 26.48% reduction. The additional byte budget was identical. Having the entire RGB reference at the sender constitutes a different sensing condition.

[Two-round lock](../results/wave/predictions.json) · [Digital lock](../results/digital/outputs.json) · [Source overlap](../results/wave/overlap.json)

---

## 7. Two losses for the digital method

The mean is sensitive to cases with larger starting errors. Digital coding improved 78 of 80 photographs and reached 20% on 76. The median individual reduction was 41.20%. The average of those percentages was 37.14%. The ratio of mean MSEs gave a 43.45% reduction.

![Reduction by subject](figures/wave/groups-en.svg)

*Figure 5. Ten images per category. Each contrast uses only the corresponding group. Topics were fixed before the exam. Featured photographs may differ from a collection of everyday snapshots.*

For a [São Paulo façade](https://commons.wikimedia.org/w/index.php?oldid=1309770515), MSE fell from 813.13 to 231.01. For a [cactus flower](https://commons.wikimedia.org/w/index.php?oldid=1303293665), a change from 2.55 to 11.66 represents 357.73% more error. The other loss was 2.57% on a peace lily. The catalogue preserves each credit and licence.

Dropping one photo at a time kept digital reductions between 41.14% and 44.34%. For the two rounds the range was 22.03% to 23.93%. This post hoc sensitivity check adds no new images.

[Individual results](../results/digital/photos.csv) · [Sensitivity](SENSITIVITY.md#english) · [Licences](../data/wave-commons.json)

---

## 8. Light, visibility and the return channel

The two-round calculation assumes 4,096 expected detections on each of 14,336 queries. This means 58,720,256 simulated detections per run at ideal visibility. A degraded JPEG by itself cannot provide this additional information.

![Sensitivity to light counts and visibility](figures/wave/light-en.svg)

*Figure 6. Each series varies one assumption at a time. The 20% line marks the target against the fixed edge control. Detection counts are model expectations. No energy was measured.*

At visibility 0.99 the reduction fell to 16.95%. At zero visibility the error exceeded the edge comparator by 14.12%. At 512 detections per query and ideal visibility, the reduction was 18.50%. Three other seeds at the original settings yielded 23.09%, close to the primary estimate.

Paying to send each query position and direction leaves room for only 840 answers. Error increased by 22.27% relative to edge queries. Allocating the same total light across the 840 questions did little to change this loss. Sharing the query schedule is part of the method.

[Costs](../results/wave/costs.json) · [Protocol](WAVE-TEST.md#english) · [Results](../results/wave/summary.json)

---

## 9. When the remaining options agree

A list of hypotheses can lose its last correct answer. The remaining options can agree and still be wrong. Which regions deserve review? We kept the same adaptive control reconstruction in all 80 scenes and changed only the ranking of blocks deemed reliable.

![Error on accepted blocks against the share of each image retained](figures/wave/coverage-en.svg)

*Figure 7. The reconstructed pixels are unchanged. Only selection varies. At full coverage all five rankings have the same MSE of 130.28.*

U measures the spread of the remaining corrections. L is the squared distance from their mean to the initial prediction. Their sum M = U + L also records a large shift when all remaining options agree.

At 1,638 of 16,384 blocks, selecting the lowest U values gave an MSE of 325.64. Using M lowered it to 10.66. The reduction was 96.73%, with an interval from 94.85% to 98.35%. **This leaves out 14,746 blocks** per photo. At half coverage the reduction was 59.40%.

Ranking by small differences between neighbouring sums achieved 9.49 and beat M on 71 of 80 images at the most selective setting. The interval for the aggregate contrast includes a tie. This simple rule deserves a place in future comparisons.

[Definitions](SEQUENCE-ALERT.md) · [Coverage results](../results/sequence/alert/summary.json) · [Audit](../results/digital/review.json)

---

## 10. Where the proposal loses

### Lower error can hide fewer exact matches

Of 1,310,720 blocks, digital coding recovered 73,919 exactly. The edge control recovered 215,184. This means 141,265 fewer exact matches. Distributing many small corrections can reduce squared error while losing exact equality. Against the initial context predictor, no block got worse on these 80 images.

### Which component mattered

| Variant with a fixed first measurement | Mean MSE |
| --- | ---: |
| Context predictor | 171.21 |
| JPEG residual | 108.43 |
| Exact proportions without counting noise | 101.99 |
| WebP residual | 89.53 |
| Single digital proposal | 76.22 |
| Brightness contrast only | 75.95 |
| With colour options | 75.95 |

Removing the colour options left all 80 packets and reconstructions identical. Cumulative proposal time dropped from 111.52 to 54.56 seconds. These timings exclude shared stages. Digital coding reduced MSE by 25.53% against the exact proportions. The simultaneous band against the best prior competitor ran from 20.78% to 30.27%.

### If the only task is storage

A subsequent experiment allowed free allocation of all 63,488 bytes. JPEG 4:4:4 achieved an MSE of 3.00 and won on all 80 images. Even protecting every word against the integer perturbation yielded 4.38. The encoder could spend more on detail because it was free to omit the sums.

The audit checked 6,880 reconstructions for the measurement test and 640 for digital coding. A second run of the file control regenerated all 480 selected files. There was no human evaluation.

[Other groupings](SENSITIVITY.md#english) · [File control](ARCHIVE-CONTROL.md#english) · [Statistics](../results/digital/summary.json)

---

## 11. How to challenge the conclusions

Reproduction requires the first observation, a sender retaining the source and a receiver with only the permitted inputs. The previous choices are available for inspection. For new validation, hold out different scenes and register a prediction before opening them.

### Data, method and provenance

| Material | Question to test |
| --- | --- |
| [20 objects](../data/sequence-sources.json) and [sequences](SEQUENCE.md) | Does adapting the plan to observations help? |
| [80 Commons files](../data/wave-commons.json) and [registered study](WAVE-TEST.md) | Is the 20% target sustained against edges? |
| [Warning maps](SEQUENCE-ALERT.md) | Does uncertainty identify regions of higher error? |
| [Digital packet](PACKET.md) and [evaluation](DIGITAL-TEST.md) | What can a sender with access to every pixel convey? |
| [Table checks](../review/check_tables.py) | Do the same contrasts follow from the per-image data? |

### How to strengthen a replication

Account separately for the cost of directing queries, detections, computation time and transmitted bytes. Cluster related scenes if their provenance is known. Retain failures in the mean. Report the worst individual result and sensitivity to leaving out each photo. A comparison to the strongest rival requires selecting that rival again in each resample.

The computations use NumPy, Pillow, SciPy, scikit-image and the tools listed in the [contributions](CONTRIBUTIONS.md). The [weight study](PESO-DOBLE.md#english) and [two GPU censuses](CENSO.md#english) check a different question. The acquisition tests do not establish performance on real sensors, historical restorations or a quantum advantage.

[Interactive results](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?lang=en&study=digital) · [Source and licence](https://github.com/nutmiguelelias-blip/vida-forge)
