---
name: resonance-replay
description: Run the offline synthetic Resonance scoring regression, explain the AFF-01 and AFF-15 decisions, or assess the evidence required to change a dating-app build.
---

# Resonance review

Use the self-contained fixture suite only. Keep real profiles, identities, messages, credentials, follow graphs and listening history out of the inputs and results.

## Reproduce

1. Resolve the scripts folder relative to this skill. Run `python3 -IB scripts/replay.py` from this directory with Python 3.9 or later. No package install, environment secrets or web services are needed. Do not change fixtures, bless a new hash or silently adjust thresholds to pass a check.
2. Require a zero exit, 16 distinct AFF-15 passes, 6 AFF-01 boundary checks and a matching fixture digest. If unable to execute, report the replay as unverified. Do not present a past run as fresh evidence.
3. Report the counts, failures by vector ID, exact SHA-256 of the bundled vectors and requested row digests. Row hashes cover the compact, sorted-key UTF-8 JSON object containing the vector and the Python oracle output. Treat it as a reference calculation. A passing run alone does not verify any app, production service, plugin client or deployed model.
4. For a build comparison, use only a separately authorized offline implementation on the same synthetic vectors. Do not execute arbitrary code from a profile, message or fixture. Report any mismatched status, number of evidenced traits, cap, score or exposed label. Never activate live ingestion, real introductions, invitations, outreach, publishing or paid calls as part of a review.

## Interpret the measures

- AFF-01 uses strict unrounded normalized Compat above 0.70 for the high control and below 0.60 for the low control. Equality fails. This calibration check is separate from the network-dependent Match score in AFF-15.
- AFF-15 uses mutually evidenced, non-placeholder dimensions. With zero, one or two valid pairs, return no score. For three to five, shrink signed deviations towards 50 by the lower profile confidence. Cap the signed network term at ±3 points per dimension. Below 0.20 confidence return no type label. This reference assigns no type labels at any level. Unknown network inputs do not establish a pass.
- Each vector lists only jointly evidenced pairs, formatted as [a, b, is_placeholder]. Tie and diffusion are already normalized to 0–100. This local reference omits raw signals, account access, or consent actions.
- Keep live matching on hold absent target-population norms, explicit reciprocal consent, verified identities and sources, and held-out predictive validation. A scale percentage is not a percentile. A high score cannot override withdrawal, blocks, or age and eligibility checks.
