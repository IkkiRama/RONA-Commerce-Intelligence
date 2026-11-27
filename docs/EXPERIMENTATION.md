# RONA Experimentation & Causal Inference Methodology (`docs/EXPERIMENTATION.md`)

## A/B Testing & Statistical Rigor
1. **Sample Ratio Mismatch (SRM)**: Automatic Pearson $\chi^2$ goodness-of-fit test comparing observed vs expected allocation ratios; flags `p < 0.001` as an assignment integrity failure.
2. **Frequentist Tests**: Two-proportion Z-test (conversion/CTR), Welch's unequal-variance t-test (continuous revenue/AOV), and percentile Bootstrap confidence intervals.
3. **Variance Reduction (CUPED)**: Adjusts post-experiment outcome $Y$ using pre-experiment covariate $X$ via $Y_{\text{cuped}} = Y - \theta (X - \bar{X})$ where $\theta = \frac{\text{Cov}(Y, X)}{\text{Var}(X)}$, shrinking variance when $\text{Corr}(Y, X)$ is non-zero.
4. **Multiple Testing**: Holm-Bonferroni FWER control and Benjamini-Hochberg FDR adjustment across multi-variant or multi-metric comparisons.
5. **Sequential Testing**: O'Brien-Fleming $\alpha$-spending boundaries across interim looks to prevent peeking inflation.
6. **Bayesian Testing**: Beta-Binomial conjugate posteriors for conversion rates and Normal-Normal posteriors for continuous metrics, reporting $P(\text{Treatment} > \text{Control})$ and 95% credible intervals.

## Causal Uplift Modeling
- **Valid Data Requirement**: Uplift estimators run exclusively on verified randomized or properly identified treatment/control data (`criteo_uplift`, `synthetic_commerce`). Transaction-only datasets are guarded and never fabricated into treatment groups.
- **Meta-Learners**: S-Learner, T-Learner, X-Learner, and Doubly Robust (AIPW) estimator with cross-fitted nuisance models.
- **Evaluation**: Qini curve, Area Under the Uplift Curve (AUUC), expected policy value across targeting fractions, and conceptual response quadrant taxonomy (*Persuadables*, *Sure Things*, *Lost Causes*, *Sleeping Dogs*) without claiming observable individual counterfactuals.
