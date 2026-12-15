# What is lost when we protect a pixel?

**V.I.D.A. Forge · Study I · Restoration and controlled generation**

Miguel coordinated this exploration as an amateur researcher. AI models helped implement the code, prepare and check the tests, and document the results. Experimental report dated December 15, 2026. The study has not undergone external peer review.

![Illustrative Siemens star with 72 pairs and a central cross](figures/article/motivation-en.svg)

*Figure 1. The star illustrates the question. The charts in the first experiment had between 12 and 24 pairs and were generated from different seeds.*

### Abstract

We trained two identical image restoration networks. One incurred an additional cost for worsening pixels that a classical estimator had already reconstructed well. We compared them on ten external photographs with eight degradations per scene. We repeated the comparison on twenty museum objects and five paired training runs.

**Mean absolute error fell by 12.74% on the ten scenes and 4.34% in the replication.** The protected network also made fewer repairs. In the first sample, perceptual distance as measured by LPIPS increased. Which model is preferable depends on the kind of error that matters for a given use.

A separate experiment tested a last-layer adaptation of FLUX.2 Klein Base. Its average advantage on twelve charts with partial information was inconclusive. A geometric correction brought three clocks closer to the requested time by redrawing the hands after generation.

[Spanish version](ARTICLE.md) · [Print PDF](ARTICLE.en.pdf) · [Data and code](https://github.com/nutmiguelelias-blip/vida-forge) · [Interactive demonstration](https://nutmiguelelias-blip.github.io/vida-forge/)

---

## 1. How we tested the idea

Each 192 × 192 source was independently subjected to blur, motion, JPEG compression, 2× downsampling, noise, exposure change, a missing region and radial distortion. The restoration algorithms knew the degradation type and parameters. We used RGB in [0,1] without camera calibration. We fixed the [operators and parameters](RESTORE.md) in advance.

| Held-out source | Blur | Protected network |
| --- | --- | --- |
| ![Synthetic reference](figures/article/chart-reference.png) | ![Blurred input](figures/article/chart-A.png) | ![D reconstruction](figures/article/chart-D.png) |

*Figure 2. First chart by identifier, chart-000, with 23 pairs. After blur, the reader identified 183 of the 256 cells correctly and left 73 blank. After D it got all 256 right. E also got all 256 right. Images are shown at eight bits.*

### What distinguishes the networks

Classical baseline E uses a fixed method per operator. D0 and D are residual networks with 16,707 parameters. They share initialization, 900 AdamW updates and batches of eight 40 × 40 patches. Training used 64 synthetic scenes. Another 32 calibrated the error estimator for candidate selection. We trained none of our networks on the test photographs.

Let a and e respectively be absolute and squared errors averaged across the three channels of one pixel relative to the source. D0 minimizes mean e. D minimizes the average of the expression below.

> L = e(D) + 4 · I[a(E) ≤ 0.025] · max(0, e(D) − e(E))

The indicator equals one if E is already close. Training and scoring use the ground truth. The predictor receives measurements with opaque identifiers and locks the outputs before comparison with the original. Processes share a machine. Hashes help detect accidental changes.

[Fixed protocol](PROTOCOL.md) · [Input commitment](../results/commitment.json) · [Prediction lock](../results/prediction-lock.json)

---

## 2. Less damage and fewer repairs

For each of ten GB82 photographs, we averaged eight degradations within the scene. **Damage** counts pixels whose mean absolute error goes from ≤ 0.025 under E to > 0.05 under a candidate. **Repair** reverses both cutoffs. Both fractions use all pixels as the denominator, including those on which the verifier might abstain.

![D minus D0 in mean error, damage and repair for ten photographs](figures/article/gb82-en.svg)

*Figure 3. D minus D0. Each line starts at its column’s zero. A drop in repairs counts against D. MAE is multiplied by one thousand and both rates are shown in percentage points (pp).*

| Measure | D0 | D | Difference and 95% interval |
| --- | ---: | ---: | ---: |
| MAE | 0.018690 | 0.016308 | −0.002382 [−0.002877, −0.001928] |
| Damage | 0.3908% | 0.1527% | −0.2381 [−0.3589, −0.1271] pp |
| Repair | 1.1047% | 0.6388% | −0.4659 [−0.7162, −0.2300] pp |
| LPIPS | 0.060866 | 0.062370 | +0.001504 [+0.000685, +0.002199] |

The primary damage hypothesis held in ten scenes. Nine showed fewer repairs. Each network changed about 79.44% of the pixels from E. The secondary MAE contrast favored D in all ten scenes. [LPIPS](https://arxiv.org/abs/1801.03924) with SqueezeNet, added after scoring, worsened on nine scenes. This distance compares neural network features. We collected no judgments from human participants.

[Individual rows](../results/exam-v1/rows.csv) · [Perceptual analysis](../results/exam-v1/perceptual.json) · [Independent review](../review/INDEPENDENT.md)

---

## 3. What carries over to another sample?

We selected twenty Smithsonian CC0 objects, with four baskets, four minerals, four orchids, four quilts and four teapots. We designed this replication after seeing the GB82 results. The restoration code and thresholds remained fixed. We used the original training seed and four new ones.

![Mean MAE difference by training seed for the replication](figures/article/seeds-en.svg)

*Figure 4. D minus D0 for each pair of training runs. The first study’s seed, 770013, produced the largest drop. Seed 845210 increased the error.*

| Measure | D0 | D | Difference and 95% interval |
| --- | ---: | ---: | ---: |
| MAE | 0.019323 | 0.018484 | −0.000839 [−0.001009, −0.000674] |
| Damage | 1.2976% | 1.0281% | −0.2695 [−0.3701, −0.1777] pp |
| Repair | 1.3031% | 0.8123% | −0.4909 [−0.5510, −0.4316] pp |

MAE decreased on 19 of 20 objects. Both damage and repairs fell on all 20. Relative to D0 we measured 20.77% less damage and 37.67% fewer repairs. Exposure was the only degradation for which mean MAE increased across the five seeds (+0.000306).

### How uncertain are these effects?

Both studies use paired source-level differences and 10,000 scene bootstrap samples. In the replication we first averaged eight degradations and five seeds within each object, then resampled within object categories. The percentile intervals are descriptive. They do not account for multiple comparisons, choosing other subjects or drawing new training seeds.

[Replication design](REPLICATION.md) · [Provenance](../data/museum.json) · [1,600 rows](../results/museum/rows.csv) · [Effects by group](../results/museum/report.json)

---

## 4. What can a local correction do?

On GB82 we compared E with whole-image selection B and region-level selection C. B and C used the same four classical proposals. C allows up to three changes if predicted error falls and excess measurement inconsistency does not increase on forward simulation. The primary C minus E contrast in MAE was −0.000541 [−0.001559, +0.000578]. The interval spans both signs. Comparing C with B gave +0.000355 [−0.000582, +0.001306].

### A target with a known answer

In a separate battery, Black Forest Labs’ FLUX.2 Klein 4B ran 18 tasks at 384 × 384 with four steps. Three asked for 10:37. Clockwise from twelve, the hands should be at 318.5° and 222°. The system detected the center and redrew the hands within a limited area.

| Initial generation | Geometric correction |
| --- | --- |
| ![Original clock from seed 12583](figures/clock-12583.png) | ![Clock with redrawn hands](figures/clock-12583-after.png) |

*Figure 5. Seed 12583. The minute hand’s error dropped from 162.35° to 1.14° according to a second reader. A stray mark remains near two. Time and visual finish are separate criteria.*

Across the three clocks, all six final angular deviations were under 2.24°. On the book test, the reader identified one out of ten codes before correction and eight after in the only scene with ten detected spines. We left the other two scenes unchanged. On a poster with a known pattern, copying back the reference corrected 118 wrong bits in one output. The other two had all 256 bits correct from the start.

[All 18 cases](../results/generation.json) · [Clock controls](../results/clock-control.json) · [Examples and credits](figures/README.md)

---

## 5. Did the generator learn to preserve detail?

We adapted the final projection of [FLUX.2 Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) using two low-rank matrices. Each variant added 12,800 parameters and took 240 updates on 16 synthetic charts. The original model remained intact. The plain adaptation minimized squared error in the model’s velocity estimate. The protected adaptation added a penalty for worsening the most accurate starting quartile of internal positions.

The exam supplied a noisy representation of twelve additional charts. We evaluated three levels per chart and averaged within each source. This task supplies partial information. The table measures damage and repair relative to the frozen model’s output.

| Model | RGB MAE | SSIM | Velocity MSE | Damage | Repair |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen | 0.146489 | 0.662128 | 0.389045 | — | — |
| Plain | 0.145666 | 0.664456 | 0.381704 | 0.312% | 0.446% |
| Protected | 0.145642 | 0.664654 | 0.382130 | 0.191% | 0.279% |

The primary MAE difference between protected and plain was −0.000024 [−0.000366, +0.000266]. Five charts improved and seven got worse. Damage and repair both fell on all twelve. Velocity MSE rose by 0.000426. The mean advantage in RGB fidelity remains inconclusive.

| Frozen Base | Plain adaptation | Protected adaptation |
| --- | --- | --- |
| ![Frozen Base with common noise](figures/base-frozen.png) | ![Plain with common noise](figures/base-plain.png) | ![Protected with common noise](figures/base-protected.png) |

*Figure 6. One text description from noise, 50 steps and seed 412906. All three outputs show a regular checkerboard where the prompt asked for random cells. The six-character code is illegible. This exploratory example had no secret bit key to guess.*

[Fixed design](BASE-PROTOCOL.md) · [Partial reconstruction results](../results/head/report.json) · [Checkerboard diagnosis](BASE-RESULTS.md)

---

## 6. When to say “I don’t know”

A camera that averages 2 × 2 squares can return the same reading if one diagonal is swapped for the other. We built eight pairs with this property. Given the repeated mean z and a perturbation d with zero mean in each square, the originals are z + d and z − d. Every component of d equals +1/8 or −1/8. The following identity holds for any fixed answer g.

> [MSE(g, z + d) + MSE(g, z − d)] / 2 = MSE(g, z) + 1/64

![Two different diagonals produce the same mean](figures/article/twins-en.svg)

*Figure 7. Single-channel example. Both blocks average 4/8. The lowest attainable squared error averaged over the pair is 1/64. A guess can match either source by chance.*

On the pairs, repeating the mean attained 0.015625. D scored 0.026406 and D0 scored 0.025805. The empirical risk indicator for both networks abstained on 0% of the pixels. A separate criterion based on the full set of compatible values and a tolerance of 0.1 declined to certify detail on 100%. The confidence estimate failed precisely when the observation lacked information.

### Would a historical photograph change the conclusion?

In a single Earthrise test, LPIPS distance dropped from 0.0830 to 0.0430 after restoration with fast Klein. MAE rose from 0.00577 to 0.00866. Classical unsharp masking achieved 0.00553. One image cannot establish a general effect. For archival use, retain the original, label every intervention and seek independent evidence before attributing a reconstructed detail to a historical scene.

[Ambiguous pairs](../results/exam-v1/twins.csv) · [Historical case](../results/generation.json) · [Evaluator limitations](EVALUATOR.md)

---

## 7. How to reproduce or challenge the result

The first exam contained 288 observations. Twenty-four charts, ten photographs and one NASA image underwent eight degradations. We added eight measurements shared by distinct pairs. We publish 1,680 ordinary rows and the ambiguity controls separately. The charts resemble the training patterns. Additional crops never count as independent photographs.

**A falsification test.** Fix two networks with identical initialization and change only the loss. Test on fresh scenes, split by source and record the damage and repair thresholds in advance. Publish both rates with MAE and coverage, including regressions. If D increases damage or loses its MAE advantage, the result’s scope narrows. Add blinded perceptual trials to measure human preference.

### Materials and review

The [independent reviewer in this session](../review/INDEPENDENT.md), another AI agent, recalculated the first exam’s contrasts from the rows. This provides a computational check within the project. There was no external human review. A disclosed seed supports exact input reconstruction. Use a fresh seed for a new exam.

The [run logs](RUNS.md) separate shared computation, evaluation and training. The 18 fast inferences totaled 1,370.73 s excluding shared text preparation. The three Base variants took 3,189.75 s together. Both ran on a GTX 1650 with different resolutions and step counts. We did not measure electrical consumption. The [model card](MODEL_CARD.md) details components, licenses and intended use. MIT applies to our own code. Each external reference and model retains its own terms.

### Related work

[Blau and Michaeli](https://arxiv.org/abs/1711.06077) studied the trade-off between appearance and distortion. [Zhang et al.](https://arxiv.org/abs/1801.03924) developed LPIPS. [Geifman and El-Yaniv](https://arxiv.org/abs/1705.08500) study selective prediction risk. [Wang, Yu and Zhang](https://arxiv.org/abs/2212.00490) separate determined and ambiguous components in restoration. Our low-rank adaptation follows the approach of [Hu et al.](https://arxiv.org/abs/2106.09685). This experiment examines a particular penalty and its failure modes. We make no claim to priority over these lines of research.

[Figure code](../scripts/article_figures.py) · [Recalculate exam](../review/recalculate.py) · [Image provenance](DATA.md) · [Follow-up protocol](WINDOW-PROTOCOL.md)
