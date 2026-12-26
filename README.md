# Resonance Checks

**Igor Holt · Developer Tools · Python 3.9+**

Resonance Checks is an offline regression suite for developers changing a matching algorithm. It replays 16 synthetic scoring examples and six calibration checks. It prints a JSON receipt with a checksum for each scoring example. It never needs a real profile.

## Run from the repository

```sh
git clone https://github.com/igor-holt/resonance-checks.git
cd resonance-checks
python3 -IB plugins/resonance-checks/skills/resonance-replay/scripts/replay.py
```

A successful run exits with code 0 and reports `aff01_threshold_checks = 6`, `aff15_passed = 16` and the fixture SHA-256 below. Compare the exact status, score, cap, label and evidence count in each row against a separate build before accepting a change. The suite itself tests only the included reference implementation.

```text
de8b3174b98192387de44c9a1d1fa70e7f412e8caaa463b8e0b561ffc8b14b4f
```

## Install from GitHub

With a Codex CLI that supports plugins, add this repository as a marketplace and install the plugin.

```sh
codex plugin marketplace add igor-holt/resonance-checks
codex plugin add resonance-checks@resonance-tools
```

In a supported host, ask “Run the synthetic suite and explain why two perfect traits produce no score.” A host without Python execution can explain the rules but cannot verify a fresh run.

## What a failure looks like

| Change in a candidate build | Expected result | Reason to investigate |
| --- | --- | --- |
| Accept a high control of 0.70 or a low control of 0.60 | Both equalities fail | AFF-01 requires high > 0.70 and low < 0.60 before rounding. |
| Give two perfect traits a score when network inputs are maximal | No score | AFF-15 requires at least three jointly evidenced dimensions. |
| Treat gaps of 100, 0, 0, 0, 0 like five gaps of 20 | 53.7 and 71.0 | Root mean square penalizes a concentrated gap more heavily. |
| Raise the score for three perfect traits to 100 | 94.0 | The network contribution is capped at 9 points for three traits. |

The Python reference uses decimal half-up rounding to tenths. The lower of the two confidence values scales the departure from 50. A scale score is neither a percentile nor an estimated probability. None of these checks validates romantic outcomes or authorizes matching or outreach.

## Verify a release

Run `python3 -IB tools/verify.py` to check the manifests, pinned inputs, per-case receipts, confidence boundaries and rejection of a modified fixture copy. Run `python3 -IB tools/verify.py --build` to generate a deterministic, plugin-only ZIP in `dist/`. The script requires only the standard library.

## Support

[Report a technical issue](https://github.com/igor-holt/resonance-checks/issues) with the version, Python version and synthetic case ID. Keep all personal information and credentials out of reports.

[Privacy notice](PRIVACY.md) · [Terms of use](TERMS.md)
