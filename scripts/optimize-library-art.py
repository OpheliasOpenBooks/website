"""Convert large library PNG artwork to validated, smaller WebP files.
Run from repository root. Original artwork remains on the backup branch.
Only run in an isolated optimization branch; review changes before merging.
"""
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from urllib.parse import quote
from PIL import Image, ImageChops, ImageStat, features

if not features.check("webp"):
    raise SystemExit("Pillow has no WebP support")
tracked = [Path(p.decode("utf-8")) for p in subprocess.check_output(
    ["git", "ls-files", "-z"]).split(b"\0") if p]
candidates = [
    p for p in tracked
    if p.is_file() and p.suffix.lower() == ".png"
    and (p.is_relative_to("public/art") or p.as_posix() == "public/alice-riverbank.png")
    and not p.name.startswith("ophelia-app-icon")
    and p.stat().st_size >= 1_000_000
]
if not candidates:
    raise SystemExit("No large artwork PNGs found")
mapping, report = {}, []
for src in sorted(candidates):
    dst = src.with_suffix(".webp")
    if dst.exists():
        raise SystemExit(f"Destination already exists: {dst}")
    before = src.stat().st_size
    with Image.open(src) as original:
        original.load()
        if getattr(original, "is_animated", False):
            raise SystemExit(f"Unexpected animated PNG: {src}")
        rgba = original.convert("RGBA")
        has_alpha = rgba.getchannel("A").getextrema()[0] < 255
        image = rgba if has_alpha else rgba.convert("RGB")
        profile = original.info.get("icc_profile")
        opts = {"method": 6}
        if profile:
            opts["icc_profile"] = profile
        for quality in (90, 93, 96, "lossless"):
            if quality == "lossless":
                image.save(dst, "WEBP", lossless=True, exact=True, **opts)
            else:
                image.save(dst, "WEBP", quality=quality, exact=True, **opts)
            with Image.open(dst) as check:
                check.load()
                if check.size != image.size:
                    raise SystemExit(f"Size mismatch: {src}")
                decoded = check.convert(image.mode)
                if has_alpha and ImageChops.difference(image.getchannel("A"), decoded.getchannel("A")).getbbox():
                    raise SystemExit(f"Alpha mismatch: {src}")
                diff = ImageChops.difference(image.convert("RGB"), decoded.convert("RGB"))
                mse = sum(v*v for v in ImageStat.Stat(diff).rms)/3
                psnr = 100.0 if mse == 0 else 10*math.log10(255**2/mse)
            if psnr >= 36:
                break
        else:
            raise SystemExit(f"Quality check failed: {src}")
    after = dst.stat().st_size
    if after >= before * 0.90:
        dst.unlink()
        report.append({"source":str(src),"status":"kept_png","before":before,"after":before})
        continue
    mapping[src.as_posix()] = dst.as_posix()
    report.append({"source":str(src),"webp":str(dst),"status":"converted",
                   "before":before,"after":after,"width":image.width,"height":image.height,
                   "quality":quality,"psnr_db":round(psnr,2),
                   "original_sha256":hashlib.sha256(src.read_bytes()).hexdigest()})

# Rewrite only exact known artwork names, including URL-encoded forms.
# Name-only forms also occur in tests and asset lists. Verify uniqueness first.
from collections import Counter
names = Counter(p.name for p in tracked)
replacements = {}
for old, new in mapping.items():
    for a,b in ((old,new),(quote(old),quote(new))):
        replacements[a] = b
    if names[Path(old).name] == 1:
        a,b = Path(old).name,Path(new).name
        replacements[a] = b
        replacements[quote(a)] = quote(b)
pattern = re.compile("|".join(re.escape(k) for k in sorted(replacements,key=len,reverse=True)))
text_exts = {".html",".htm",".js",".mjs",".cjs",".json",".css",".md",".txt",".xml",".svg",
             ".yml",".yaml",".py",".ts",".jsx",".tsx",".webmanifest",".csv",".toml",".sh",".xhtml"}
edited = []
for p in tracked:
    if p.suffix.lower() not in text_exts or not p.is_file() or p.as_posix() == "scripts/optimize-library-art.py":
        continue
    try:
        raw = p.read_bytes()
        s = raw.decode("utf-8")
    except UnicodeError:
        continue
    t = pattern.sub(lambda m: replacements[m.group()], s)
    # These readers construct filenames at runtime, rather than storing full paths.
    if p.as_posix() == "reader.html":
        group = [x for x in candidates if re.fullmatch(r"alice-\d\d-\d\d\.png",x.name)]
        if group and all(x.as_posix() in mapping for x in group):
            t,n = re.subn(r'(\x60public/art/alice-\$\{[^}]+\}-\$\{[^}]+\})\.png(\x60)',r'\1.webp\2',t)
            if n != 1:
                raise SystemExit("Alice dynamic filename rule changed unexpectedly")
        elif any(x.as_posix() in mapping for x in group):
            raise SystemExit("Mixed Alice formats would break dynamic paths")
    if p.as_posix() == "pride-and-prejudice.html":
        scene_names = ["pride-longbourn","pride-ballroom","pride-letter","pride-pemberley"]
        if all(f"public/art/{x}.png" in mapping for x in scene_names):
            before = "'public/art/pride-'+scene.file+'.png'"
            if t.count(before) != 1:
                raise SystemExit("Pride dynamic filename rule changed unexpectedly")
            t = t.replace(before,"'public/art/pride-'+scene.file+'.webp'")
        else:
            raise SystemExit("Pride scene conversion incomplete")
    if p.as_posix() == "sw.js":
        t,n = re.subn(r"(const CACHE_NAME\s*=\s*['\"][^'\"]+)(['\"])",r"\1-webp-20261210\2",t,count=1)
        if n != 1:
            raise SystemExit("Service-worker cache version not found")
    # Bump existing script query versions where the shelf's image references changed.
    t = re.sub(r"(ophelia-reading-shelf\.js)\?v=[A-Za-z0-9_.-]+",r"\1?v=webp-20261210",t)
    if t != s:
        p.write_bytes(t.encode("utf-8"))
        edited.append(p.as_posix())

# Do not delete the original files until every destination has passed validation
# and every known literal reference has been rewritten.
for p in tracked:
    if not p.is_file() or p.suffix.lower() not in text_exts or p.as_posix() == "scripts/optimize-library-art.py":
        continue
    try:
        s = p.read_bytes().decode("utf-8")
    except UnicodeError:
        continue
    m = pattern.search(s)
    if m:
        raise SystemExit(f"Unchanged reference in {p}: {m.group()}")
for old, new in mapping.items():
    if not Path(new).is_file():
        raise SystemExit(f"Missing WebP: {new}")
    Path(old).unlink()

converted = [x for x in report if x["status"] == "converted"]
saved = sum(x["before"]-x["after"] for x in converted)
if saved < 100_000_000:
    raise SystemExit(f"Unexpectedly small storage savings: {saved}")
summary = {"converted":len(converted),"kept_png":len(report)-len(converted),
           "original_bytes":sum(x["before"] for x in report),
           "optimized_bytes":sum(x["after"] for x in report),
           "saved_bytes":saved,"edited_files":edited,"images":report}
Path("artwork-optimization-report.json").write_text(json.dumps(summary,indent=2)+"\n")
print(json.dumps({k:v for k,v in summary.items() if k not in {"images","edited_files"}},indent=2))
