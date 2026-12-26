"""Check the public package and optionally build its reproducible directory archive."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

REPO = Path(__file__).resolve().parents[1]
NAME = "resonance-checks"
PLUGIN = REPO / "plugins" / NAME
SKILL = "skills/resonance-replay"
FILES = (".codex-plugin/plugin.json", "assets/ring.png", "plugin.json",
         SKILL + "/SKILL.md", SKILL + "/scripts/replay.py", SKILL + "/scripts/vectors.json")
VECTORS = "de8b3174b98192387de44c9a1d1fa70e7f412e8caaa463b8e0b561ffc8b14b4f"
ROWS = {
    "canonical-c24": "93d0bcc563adc8d06037ee9fa937fd8c9b0503049a898977052d2370bd3697a8",
    "canonical-c05": "f8719ed79900dd3002b30e4643088e63a8453a34e15384a74dbc924454687217",
    "canonical-c40": "cc9870779a7b5e1335904af8a291a241685a612e581ab1a4ad5a7c2baddfbc6e",
    "zero-traits-max-lift": "1a18d37fe9909c12dc7d1a64a68e9fb2c27987eb087a86d1611db533f981ed7d",
    "one-perfect-trait-max-lift": "f5b6bae38a1d3c847c93a7cfd56ca317fe68adee8f5a9a1334e62cc5fc55828d",
    "two-perfect-traits-max-lift": "23d9d991f83f2e0c0bc970a77d9e3f0b60107cee561c93ba1a8474acb397c738",
    "rms-concentrated-gap": "c4d426b0427d1d62b71054552115625344844426104e3f876ff0772b00f36bc0",
    "rms-uniform-same-mean": "e1846577ad3b39c59a180b60c62a26f4e19e18939cd0f034d0b619321ad42c40",
    "three-traits-positive-cap": "9291b93c68fb634cd47ee8023e00a2fd49d8fc2bc6b41817acc1f64104dd592f",
    "four-traits-positive-cap": "af32cda5df5532af453cfa1a3db1392811147e7b4b0478641dcf43a8f422266e",
    "five-traits-no-cap-reduction": "243aa89b28413dd3a2173bcec14cfb83cb82b9a20e8327878ba810ffd16d6305",
    "three-traits-negative-cap": "768f76599677500d132cd11c7edb8d1ee53c1b11de9b8fdcd641f2f564568f6a",
    "neutral-invariance-low-confidence": "a7d86a3c31162a27ea67a09f22442660fa9d307256bd0e35be7aa1808366f32e",
    "below-neutral-shrink": "00cf015b0b1ed277cb86a2f40a92a708b5d7450bf6fa954908a50ea9ab99f519",
    "midpoint-placeholder-only": "2c93ae118a1799ab74e1d4f871a7a7e8dac688e772c99ca0bd53e6c10c1e5d62",
    "midpoint-placeholder-plus-real": "5837ccfe1cbaf412a7850937b47dce1f76a12056a8fac36274417eb40edc9385"
}


def require(condition, note):
    if not condition:
        raise ValueError(note)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def check_files(root):
    for rel in FILES:
        p = root / rel
        require(p.is_file() and not p.is_symlink() and root in p.resolve().parents, rel)
    primary = load(root / "plugin.json")
    compat = load(root / ".codex-plugin/plugin.json")
    ext = primary["extensions"]["com.openai"]
    info = ext["interface"]
    require(primary["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", "schema")
    require(primary["name"] == NAME and primary["version"] == "0.1.1", "version or name")
    for key in ("version", "name", "author", "description"):
        require(primary[key] == compat[key], "mismatched " + key)
    require(primary["author"] == {"name": "Igor Holt"}, "publisher")
    require(compat["interface"] == info, "presentation")
    require(ext["review"]["commerce"] is False and ext["publication"]["countries"] == [], "scope")
    require(compat["extensions"]["com.openai"] == {k:ext[k] for k in ("review","publication")}, "metadata")
    require(not (root / ".app.json").exists() and not (root / "mcp.json").exists(), "unexpected service")
    for obj in (primary, compat):
        require("apps" not in obj and "apps" not in obj["extensions"]["com.openai"], "unexpected binding")
    for key, limit in (("displayName",30), ("shortDescription",30), ("developerName",80),
                       ("longDescription",4000)):
        require(0 < len(info[key].strip()) <= limit, key)
    require(info["developerName"] == primary["author"]["name"] and info["category"]=="Developer Tools", "listing")
    require(1 <= len(info["defaultPrompt"]) <= 3, "prompt count")
    require(len({s.strip() for s in info["defaultPrompt"]}) == len(info["defaultPrompt"]), "duplicate prompt")
    for prompt in info["defaultPrompt"]:
        require(0 < len(prompt) <= 128 and "\n" not in prompt and "@" not in prompt, "invalid prompt")
    require(1 <= len(ext["review"]["prompts"]) <= 20 and all(
        0 < len(prompt.strip()) <= 4000 for prompt in ext["review"]["prompts"]), "review prompts")
    for key in ("supportURL","websiteURL","privacyPolicyURL","termsOfServiceURL"):
        require(info[key].startswith("https://github.com/igor-holt/resonance-checks") and
                len(info[key]) <= 1024, "listing URL " + key)
    require(info["logo"] == info["composerIcon"] == "./assets/ring.png", "icon path")
    icon = (root / info["logo"]).read_bytes()
    require(icon[:8] == b"\x89PNG\r\n\x1a\n" and len(icon) <= 5*1024*1024, "PNG")
    require(struct.unpack(">II",icon[16:24]) == (512,512), "icon size")
    skill = (root / SKILL / "SKILL.md").read_text(encoding="utf-8")
    require(re.match(r"^---\nname: resonance-replay\ndescription: [^\n]+\n---\n",skill), "skill header")
    require(digest((root / SKILL / "scripts/vectors.json").read_bytes()) == VECTORS, "fixture hash")


def invoke(root):
    return subprocess.run([sys.executable, "-I", "-B", "scripts/replay.py"], cwd=root / SKILL,
                          check=False, capture_output=True, timeout=20)


def check_replay(root):
    proc = invoke(root)
    require(proc.returncode == 0, proc.stderr.decode(errors="replace"))
    result = json.loads(proc.stdout)
    require(result["aff01_threshold_checks"] == 6 and result["aff15_passed"] == 16, "suite")
    require(result["vectors_sha256"] == VECTORS and result["synthetic_only"] is True, "inputs")
    require(result["live_matching"] is False and result["outcome_validation"] is False, "scope")
    require(len(result["rows"]) == len(ROWS) == 16, "size")
    require(all(row["pass"] is True for row in result["rows"]), "vector failure")
    require({r["id"]:r["sha256"] for r in result["rows"]} == ROWS, "row digests")
    return result


def check_boundaries():
    evaluate = runpy.run_path(str(PLUGIN / SKILL / "scripts/replay.py"))["evaluate"]
    base = dict(pairs=[[0,0,False]]*3, confidence=[0.2,1], tie=100, diffusion=100)
    below = evaluate(dict(base, confidence=[1,0.1999]))
    at = evaluate(base)
    require(below["status"] == "scored_low_confidence" and at["status"] == "scored", "confidence boundary")
    require(at["score"] == below["score"] == 58.8 and at["label"] is below["label"] is None, "rounding")
    require(evaluate(dict(base,confidence=[1,0.2])) == at, "asymmetry")
    for bad in (dict(confidence=[True,1]), dict(tie=-0.1), dict(diffusion=100.1),
                dict(pairs=[[0,0,0]]*3), dict(pairs=base["pairs"]*2)):
        try:
            evaluate(dict(base, **bad))
        except ValueError:
            continue
        raise ValueError("malformed case accepted")
    with tempfile.TemporaryDirectory() as dest:
        tmp = Path(dest)
        scripts = tmp / SKILL / "scripts"
        scripts.mkdir(parents=True)
        for name in ("replay.py", "vectors.json"):
            shutil.copyfile(PLUGIN / SKILL / "scripts" / name, scripts / name)
        with (scripts / "vectors.json").open("ab") as f:
            f.write(b"\n")
        proc = invoke(tmp)
        require(proc.returncode != 0 and b"unexpected vector file" in proc.stderr, "modified fixture accepted")


def build():
    dest = REPO / "dist"
    dest.mkdir(exist_ok=True)
    path = dest / (NAME + "-" + load(PLUGIN/"plugin.json")["version"] + ".zip")
    with ZipFile(path, "w", compression=ZIP_STORED) as zipfile:
        for rel in sorted(FILES):
            info = ZipInfo(rel, date_time=(2026,12,26,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zipfile.writestr(info, (PLUGIN / rel).read_bytes())
    with ZipFile(path) as z, tempfile.TemporaryDirectory() as dest:
        require(z.namelist() == sorted(FILES) and z.testzip() is None, "archive")
        for rel in FILES:
            require(z.read(rel) == (PLUGIN / rel).read_bytes(), rel)
        z.extractall(dest)
        check_files(Path(dest).resolve())
        check_replay(Path(dest).resolve())
    print(digest(path.read_bytes()), path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Write a checked plugin ZIP")
    args = parser.parse_args()
    market = load(REPO / ".agents/plugins/marketplace.json")
    require(market["name"] == "resonance-tools" and len(market["plugins"]) == 1, "marketplace")
    entry = market["plugins"][0]
    require(entry["name"] == NAME and (REPO/entry["source"]["path"]).resolve() == PLUGIN, "source")
    check_files(PLUGIN)
    check_replay(PLUGIN)
    check_boundaries()
    print("PASS   AFF-01 6/6   AFF-15 16/16   row digests 16/16   boundary and tamper checks")
    if args.build:
        build()


if __name__ == "__main__":
    main()
