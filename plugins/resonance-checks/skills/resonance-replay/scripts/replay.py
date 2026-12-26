"""Offline regression oracle for the synthetic Resonance vectors. No profile ingestion."""
from decimal import Decimal as D, ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path
import json


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def q(n):
    return n.quantize(D("0.1"), rounding=ROUND_HALF_UP)


def number(x, high=100):
    if type(x) not in (int, float) or not 0 <= x <= high:
        raise ValueError("out of range")
    return D(str(x))


def evaluate(v):
    pairs = v["pairs"]
    if len(pairs) > 5 or len(v["confidence"]) != 2:
        raise ValueError("invalid dimensions")
    gaps = []
    for a, b, placeholder in pairs:
        if type(placeholder) is not bool:
            raise ValueError("non-boolean placeholder")
        if not placeholder:
            gaps.append(number(a) - number(b))
    e = len(gaps)
    c = min(number(x, 1) for x in v["confidence"])
    ans = dict(E=e, score=None, cap=None, label=None, status="insufficient_data")
    if e and e < 3:
        ans["status"] = "insufficient_trait_evidence"
    if e >= 3:
        t = q(100 - (sum(x*x for x in gaps) / e).sqrt())
        n = D("0.15") * (q(number(v["tie"])) + q(number(v["diffusion"])) - 100)
        cap = 3 * e
        dev = D("0.70") * (t - 50) + max(-cap, min(cap, n))
        status = "scored" if c >= D(".20") else "scored_low_confidence"
        ans.update(score=float(q(50 + c * dev)), status=status, cap=cap)
    return ans


def checks():
    data = Path(__file__).with_name("vectors.json").read_bytes()
    if sha256(data).hexdigest() != VECTOR_HASH:
        raise ValueError("unexpected vector file")
    vectors = json.loads(data)
    assert len(vectors) == len(set(v["id"] for v in vectors)) == 16
    result = []
    for v in vectors:
        out = evaluate(v)
        result.append({"id":v["id"], "pass": out == v["expected"], "actual":out,
                       "sha256":sha256(canonical({"vector":v, "result":out})).hexdigest()})
    # AFF-01 regression uses synthetic constant inputs, never calibration identities.
    def gate(hi, lo):
        return all(type(n) in (float, int) and 0 <= n <= 1 for n in (hi,lo)) and hi > .70 and lo < .60
    boundary = [gate(.7001,.5999), not gate(.7, .5999), not gate(.7001, .6),
                not gate(.6,.8), not gate(1.1,.2), not gate(True,.2)]
    return {"synthetic_only":True, "aff01_threshold_checks":sum(boundary),
            "aff15_passed":sum(x["pass"] for x in result), "vectors_sha256":VECTOR_HASH,
            "rows":result, "live_matching":False, "outcome_validation":False}


VECTOR_HASH = "de8b3174b98192387de44c9a1d1fa70e7f412e8caaa463b8e0b561ffc8b14b4f"
if __name__ == "__main__":
    receipt = checks()
    print(json.dumps(receipt, indent=2, allow_nan=False))
    if receipt["aff15_passed"] != 16 or receipt["aff01_threshold_checks"] != 6:
        raise SystemExit(1)
