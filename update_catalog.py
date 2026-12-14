#!/usr/bin/env python3
"""Refresh the top-100 abliterated model catalog from Hugging Face.

Definition: union of (a) models tagged `abliterated` and (b) models with
`abliterated` in the repo name, ranked by downloads in the last 30 days
(Hugging Face `downloads` field). No API key needed for public models.

Writes models.csv, models.json, models-deduped.csv (best-ranked entry per
base model) and regenerates the top-25 table in README.md between the
<!-- TOP25:START --> / <!-- TOP25:END --> markers when present.
"""
import csv
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOP_N = 100
API = "https://huggingface.co/api/models"


def fetch(params):
    qs = urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(
        f"{API}?{qs}",
        headers={"User-Agent": "abliterated-models-library/1.0 (catalog refresh)"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect():
    expand = [
        "author", "cardData", "createdAt", "downloads", "downloadsAllTime",
        "gated", "lastModified", "library_name", "likes", "pipeline_tag",
        "private", "tags",
    ]
    base = [("sort", "downloads"), ("direction", "-1"), ("limit", "1000")]
    base += [("expand[]", e) for e in expand]

    by_id, sources = {}, {}
    for label, extra in [
        ("tag:abliterated", [("filter", "abliterated")]),
        ("name:abliterated", [("search", "abliterated")]),
    ]:
        rows = fetch(base + extra)
        print(f"{label}: {len(rows)} rows")
        for r in rows:
            mid = r.get("id") or r.get("modelId")
            if not mid:
                continue
            sources.setdefault(mid, []).append(label)
            if mid not in by_id or (r.get("downloads") or 0) > (by_id[mid].get("downloads") or 0):
                by_id[mid] = r

    by_id = {
        mid: r for mid, r in by_id.items()
        if "abliterated" in mid.lower() or "abliterated" in (r.get("tags") or [])
    }
    models = sorted(by_id.values(), key=lambda r: r.get("downloads") or 0, reverse=True)[:TOP_N]
    if len(models) != TOP_N:
        raise SystemExit(f"expected {TOP_N} models, got {len(models)}; catalog left unchanged")

    records = []
    for i, r in enumerate(models, 1):
        mid = r.get("id") or r.get("modelId")
        tags = r.get("tags") or []
        card = r.get("cardData") or {}
        license_ = card.get("license") or next(
            (t.split(":", 1)[1] for t in tags if t.startswith("license:")), ""
        )
        seen = []
        for t in tags:
            if t.startswith("base_model:"):
                b = t.split(":", 2)[-1]
                if b not in seen and "/" in b:
                    seen.append(b)
        records.append({
            "rank": i,
            "model_id": mid,
            "author": r.get("author") or (mid.split("/")[0] if "/" in mid else ""),
            "url": f"https://huggingface.co/{mid}",
            "downloads_30d": r.get("downloads"),
            "downloads_all_time": r.get("downloadsAllTime"),
            "likes": r.get("likes"),
            "pipeline_tag": r.get("pipeline_tag") or "",
            "library": r.get("library_name") or "",
            "license": license_ if isinstance(license_, str) else ",".join(map(str, license_)),
            "base_models": ";".join(seen),
            "gated": r.get("gated"),
            "last_modified": r.get("lastModified") or "",
            "created_at": r.get("createdAt") or "",
            "found_via": ";".join(sources.get(mid, [])),
            "tags": ";".join(tags),
            "repo_size_gb": "",
        })
    add_sizes(records)
    return records


def add_sizes(records):
    """Fill repo_size_gb from each repo's usedStorage (one request per model).

    Falls back to the size in the existing models.csv when a request fails.
    """
    from concurrent.futures import ThreadPoolExecutor

    previous = {}
    old = ROOT / "models.csv"
    if old.exists():
        for row in csv.DictReader(old.open(encoding="utf-8")):
            if row.get("repo_size_gb"):
                previous[row["model_id"]] = row["repo_size_gb"]

    def size_of(model_id):
        url = f"{API}/{urllib.parse.quote(model_id)}?blobs=true"
        req = urllib.request.Request(
            url, headers={"User-Agent": "abliterated-models-library/1.0 (catalog refresh)"}
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                used = json.loads(resp.read().decode("utf-8")).get("usedStorage")
            return round(used / 1e9, 2) if isinstance(used, (int, float)) else ""
        except Exception:
            return previous.get(model_id, "")

    with ThreadPoolExecutor(max_workers=8) as pool:
        for record, size in zip(records, pool.map(size_of, [r["model_id"] for r in records])):
            record["repo_size_gb"] = size


def deduped(records):
    """Best-ranked entry per primary base model (falls back to model id)."""
    out, seen = [], set()
    for r in records:
        key = (r["base_models"].split(";")[0] or r["model_id"]).lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def write_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)


def update_readme(records, stamp):
    readme = ROOT / "README.md"
    if not readme.exists():
        return
    rows = [
        "| # | Model | Downloads (30d) | Repo size | License |",
        "|---|---|---:|---:|---|",
    ]
    for r in records[:25]:
        size = f"{r['repo_size_gb']} GB" if r["repo_size_gb"] != "" else "—"
        rows.append(
            f"| {r['rank']} | [{r['model_id']}]({r['url']}) | "
            f"{r['downloads_30d']:,} | {size} | {r['license']} |"
        )
    block = "\n".join(rows)
    text = readme.read_text(encoding="utf-8")
    if "<!-- TOP25:START -->" in text and "<!-- TOP25:END -->" in text:
        text = re.sub(
            r"<!-- TOP25:START -->.*?<!-- TOP25:END -->",
            f"<!-- TOP25:START -->\n{block}\n<!-- TOP25:END -->",
            text, flags=re.S,
        )
    text = re.sub(r"collected \d{4}-\d{2}-\d{2}", f"collected {stamp}", text)
    readme.write_text(text, encoding="utf-8")


def main():
    records = collect()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    write_csv(ROOT / "models.csv", records)
    ded = deduped(records)
    write_csv(ROOT / "models-deduped.csv", ded)
    (ROOT / "models.json").write_text(json.dumps({
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "Hugging Face public Hub API (https://huggingface.co/api/models)",
        "definition": "Union of models tagged 'abliterated' and models with 'abliterated' in the repo name, ranked by downloads in the last 30 days.",
        "count": len(records),
        "deduped_count": len(ded),
        "models": records,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    update_readme(records, stamp)
    total_tb = sum(float(r["repo_size_gb"]) for r in records if r["repo_size_gb"] != "") / 1000
    print(f"saved {len(records)} models ({len(ded)} after base-model dedupe), "
          f"combined repo size ~{total_tb:.1f} TB")


if __name__ == "__main__":
    main()
