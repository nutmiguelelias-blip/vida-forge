# VIDA Forge · Related work and open tests

[Español](ANTECEDENTES.md) · Targeted review of primary sources, 15 December 2026. This note proposes experiments. It establishes no Forge results, software runs or permissions to reuse external materials.

**What counts as improvement?** Restoration asks how closely an output matches a withheld original. Editing asks whether the requested change succeeded and everything else stayed intact. Generation from text can be tested against explicit constraints such as the time on a clock. There is no unique ground truth clock for pixel comparisons.

## Two originals, one observation

Imagine two cards with alternating black and white stripes in opposite order. If a camera averages each pair, both look gray. Picking the right card once may be luck. A useful test also asks how confident the system should be.

Let a fair bit B select between distinct images x₀ and x₁. If D(x₀) = D(x₁) = y and the system sees only Y = y, then H(B | Y) = 1 bit and I(B; Y) = 0. Any binary decision, even with independent randomness, is correct half the time in expectation. The optimal probability forecast for B = 1 under squared loss is 1/2. This elementary deduction from [Shannon’s information theory](https://web.mit.edu/6.441/spring05/reading/shannon1948.pdf) applies to this design. Correlated side information or unequal prior probabilities change the problem.

- Verify exact equality of the full input, including channels and visible metadata. Keep answer keys, filenames, ordering and seeds away from the reconstruction process. Freeze outputs before revealing originals.
- Score both possibilities and include controls where a visible difference survives. Report accuracy, fraction answered and, if probabilities are available, mean (p − B)² over all cases. Universal abstention leaves conditional accuracy undefined.
- Separate local uncertainty from overall quality. A large identical background can hide failure on the only symbol that matters.

## What reconstruction can measure

[Shannon’s sampling theorem](https://fab.cba.mit.edu/classes/S62.12/docs/Shannon_noise.pdf) assumes a band limit. Downsampling without adequate filtering can make high frequencies appear as lower ones. Sweep orientations of gratings with known frequency and phase. Measure amplitude and phase against the registered original. Shifted signals can share Fourier magnitudes. Check displacement and contrast changes too. [Dead leaves targets](https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/30/12/art00015) already use overlapping circles to study texture and noise. Fresh seeds discourage memorization of exact answers but allow learning the family. Hold out entire pattern families and degradations too.

For a linear measurement A, any change v with Av = 0 leaves the observation intact. [DDNM](https://arxiv.org/abs/2212.00490) exploits this separation in diffusion restoration. [Bhadra et al.](https://pubmed.ncbi.nlm.nih.gov/33950837/) studied hallucination maps in tomography. Report the measurement residual ‖Aẋ − y‖, error against the original and estimated uncertainty separately. Account for expected noise magnitude. For JPEG or clipping, reapply the actual process and avoid assuming linearity. Without an original, a small residual leaves the identity of missing details unresolved.

[Blau and Michaeli](https://arxiv.org/abs/1711.06077) formalized the tension between perceptual realism and distortion. Report PSNR with fixed range, [SSIM](https://ece.uwaterloo.ca/~z70wang/publications/ssim.html) for structure and [LPIPS](https://arxiv.org/abs/1801.03924) for perceptual similarity separately when available. None alone certifies a printed code. Compare characters including accents and report exact matches too.

## Locating errors and deciding when to stop

[GenEval](https://arxiv.org/abs/2310.11513) uses detectors to assess counts, location, co-occurrence and color. [SLD](https://arxiv.org/abs/2311.16090) already assesses generated outputs and corrects composition errors. [Type-R](https://arxiv.org/abs/2411.18159) locates and repairs faulty text. A detector may miss an occluded cup and an automated reader may drop the accent in CAFÉ. Blindly audit a sample of successes and failures, including missing detections.

**Forge hypothesis.** Adding a preservation check to local selection could reduce damage while retaining useful repairs. Predefine verifiable units such as characters or cells. During testing, separately count initially incorrect units that became correct and initially correct units that became incorrect. Divide each by its own initial population. Break down results inside and outside the mask. Mark empty denominators as inapplicable. When pixel preservation is required, check exact equality outside the mask after saving and reloading.

Use the same proposals to compare selection with and without protection against leaving the image alone. The selector sees only information available in deployment. The examiner uses withheld answers. If damage falls because nearly everything is rejected, report lost repairs and acceptance rate. When comparing processes that generate different proposals, match budgets and record actual cost.

[Geifman and El-Yaniv](https://arxiv.org/abs/1705.08500) study how risk changes when fewer cases are answered. [Angelopoulos et al.](https://proceedings.mlr.press/v162/angelopoulos22a.html) calibrate intervals for images. Distinguish the fraction answered from the fraction of true values covered by intervals. Report width too. Calibrate on separate scenes, retest under new degradations and avoid attributing per-pixel guarantees to heuristic maps.

## Learning from evaluations

[DDPM](https://arxiv.org/abs/2006.11239) learns to reverse a noise process. [Flow matching](https://arxiv.org/abs/2210.02747) learns a velocity field to transport samples between distributions. Both can produce proposals. Fidelity needs a separate check.

[Pick-a-Pic](https://arxiv.org/abs/2305.01569) collects choices between images. [ImageReward](https://arxiv.org/abs/2304.05977) learns preferences and [Diffusion-DPO](https://arxiv.org/abs/2311.12908) tunes a diffusion model through comparisons. Aesthetic preferences can favor sharp but false lettering. First test selection among frozen candidates. If independent evaluation confirms a benefit, build training pairs from verified improvements and retain ties as ties. Adapt the loss to the model parameterization before transferring it to another generator. [LoRA](https://arxiv.org/abs/2106.09685) trains low-rank matrix updates. It facilitates comparison with and without an adapter while leaving the reward objective open.

## Software and license scope

| Primary resource | Proposed use and stated scope |
| --- | --- |
| [Diffusers](https://github.com/huggingface/diffusers) and [Flux2KleinPipeline](https://huggingface.co/docs/diffusers/api/pipelines/flux2) | Apache-2.0 library for running models. Pin version, parameters and revision of each component. |
| [BFL FLUX.2](https://github.com/black-forest-labs/flux2) | Apache-2.0 inference code. The project table distinguishes licenses across variants. |
| [Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) and [Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) | Both model cards list Apache-2.0 for those weights. Start generation and editing with the distilled model. Study the undistilled base for adaptation. |
| [GenEval](https://github.com/djghosh13/geneval), [SLD](https://github.com/tsunghan-wu/SLD), [Type-R](https://github.com/CyberAgentAILab/Type-R) | MIT, MIT and Apache-2.0 code respectively. Type-R is archived and SLD documents version incompatibilities. Treat as prior work pending validation in separate environments. |

Review auxiliary weights, encoders, training data, evaluation images and redistribution permissions separately. Linking a paper does not incorporate its materials into this project.

## Independent evaluation

Freeze criteria, thresholds and budget before testing. Separate original photographs, scenes, derivatives and sources. Compare paired differences and resample whole scenes for uncertainty intervals. Crops do not count as new scenes. Test noise, oversharpening, contrast, repetition and widespread rejection. Record regressions too.

Adapting [ITU-R BT.500](https://www.itu.int/rec/R-REC-BT.500-15-202305-I/en), randomize sides, hide method names and keep viewing conditions comparable. Ask separately which image looks more natural and which better preserves the displayed original. Allow ties and uncertainty. This proposed design involves no participants yet and makes no claim of standards compliance.

The potential contribution is to test jointly what was repaired, what was damaged and what was impossible to distinguish. This review establishes neither scientific priority nor experimental advantage.
