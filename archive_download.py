#!/usr/bin/env python3
"""
Curated local archive downloader for abliterated models.

Strategy: one Q4-class GGUF (+ vision mmproj where present) per *distinct*
base model, pinned to an exact Hugging Face revision. This preserves a
runnable copy of each family without mirroring tens of TB of duplicate
quants/mirrors.

Usage:
    pip install -U huggingface_hub
    python archive_download.py --tier essential --dry-run
    python archive_download.py --tier essential --out /mnt/archive/abliterated
    python archive_download.py --tier extended  --out /mnt/archive/abliterated

Downloads resume automatically. After each model, SHA-256 hashes are
written to <out>/MANIFEST.json so you can verify the archive years later.
"""
import argparse
import hashlib
import json
import pathlib
import sys

# tier, model_id, pinned revision, [(filename, approx GB)], note
MODELS = [
    ("essential", "huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF",
     "c4b90228246aef7ecc6cb2be9d80575a911a0f3a",
     [("Huihui-Qwen3.8-27B-abliterated-UD-DW-Q4_K_M.gguf", 16.55),
      ("mmproj-model-bf16.gguf", 0.93)], "Qwen3.8 27B, most-downloaded abliterated family"),
    ("essential", "mradermacher/Huihui-Qwen3.5-9B-abliterated-GGUF",
     "419ca34f424adbd9276c09e0271cb6b718e8da1d",
     [("Huihui-Qwen3.5-9B-abliterated.Q4_K_M.gguf", 5.63),
      ("Huihui-Qwen3.5-9B-abliterated.mmproj-f16.gguf", 0.92)], "Small/fast Qwen3.5 9B"),
    ("essential", "HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive",
     "45b6a334b4bcd1d7f37179df58b3b1d66a184e5d",
     [("Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf", 5.34),
      ("mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf", 0.99)], "Small Gemma 4"),
    ("essential", "culturerevolt/gemma-4-12b-heretic-abliterated-GGUF",
     "ca1e60be3a69f79a699ff85c9c3f97a1614e5617",
     [("gemma-4-12b-heretic-Q4_K_M.gguf", 7.38),
      ("gemma-4-12b-heretic-mmproj-f16.gguf", 0.18)], "Gemma 4 12B"),
    ("essential", "huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF",
     "1fbb5305060b5365c84879612a619d0d2c0b137a",
     [("Huihui-Qwen3.6-35B-A3B-abliterated-ggml-model-Q4_K.gguf", 21.71),
      ("mmproj-model-f16.gguf", 0.90)], "Qwen3.6 35B MoE (3B active)"),
    ("essential", "Abiray/Inkling-2-Mini-Uncensored-GGUF",
     "4f86d37974746901ab40a9a34bcd309ca64a4c83",
     [("Inkling-2-Mini-Uncensored-Q4_K_M.gguf", 17.48),
      ("mmproj-Inkling-2-Mini-Uncensored-BF16.gguf", 0.64)], "Inkling 2 Mini 26B"),
    ("extended", "OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF",
     "81a0b3d826fcfb27cdc3a04ee91df94218a451d7",
     [("Qwen4-35B-A3B-Uncensored-Q4_K_M.gguf", 36.01),
      ("mmproj-Qwen4-35B-A3B-Uncensored-BF16.gguf", 0.90)], "Newest Qwen4 35B MoE"),
    ("extended", "mradermacher/Ornith-1.5-9B-uncensored-GGUF",
     "6fd9d4f96fc8efe5032032a2635898f744903d01",
     [("Ornith-1.5-9B-uncensored.Q4_K_M.gguf", 5.63),
      ("Ornith-1.5-9B-uncensored.mmproj-f16.gguf", 0.92)], "Ornith 9B"),
    ("extended", "llmfan46/gemma-4-26B-A4B-it-ultra-uncensored-heretic-GGUF",
     "382b5e6e0009dcb51be50c8301aeb1512442c449",
     [("gemma-4-26B-A4B-it-ultra-uncensored-heretic-Q4_K_M.gguf", 16.80),
      ("gemma-4-26B-A4B-it-mmproj-BF16.gguf", 1.19)], "Gemma 4 26B MoE"),
    ("extended", "mradermacher/gemma-4-31B-it-ARA-heretic-GGUF",
     "fc33534ae3f26650903a64105512b7bd42841328",
     [("gemma-4-31B-it-ARA-heretic.Q4_K_M.gguf", 18.69),
      ("gemma-4-31B-it-ARA-heretic.mmproj-f16.gguf", 1.20)], "Gemma 4 31B"),
    ("extended", "mradermacher/Qwen2.5-7B-Instruct-abliterated-i1-GGUF",
     "57457b9c12a88552f6ae116c1a3302c33ecb9460",
     [("Qwen2.5-7B-Instruct-abliterated.i1-Q4_K_M.gguf", 4.68)], "Older small Qwen2.5 7B"),
    # Runnable on an 8 GB RAM Apple Silicon Mac (M1): keep weights <= ~5.5 GB,
    # use modest context (4k-8k), close other apps. mmproj is archived but
    # only loaded for vision, which adds RAM pressure.
    ("mac", "mradermacher/Huihui-Qwen3.5-4B-abliterated-GGUF",
     "9d3aebb998fcf084086a3d1c60c31035fcfbf8e1",
     [("Huihui-Qwen3.5-4B-abliterated.Q5_K_M.gguf", 3.11),
      ("Huihui-Qwen3.5-4B-abliterated.mmproj-f16.gguf", 0.67)], "Qwen3.5 4B - best fit for 8 GB RAM"),
    ("mac", "mradermacher/Qwen2.5-7B-Instruct-abliterated-i1-GGUF",
     "57457b9c12a88552f6ae116c1a3302c33ecb9460",
     [("Qwen2.5-7B-Instruct-abliterated.i1-Q4_K_M.gguf", 4.68)], "Qwen2.5 7B - fits 8 GB RAM"),
    ("mac", "HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive",
     "45b6a334b4bcd1d7f37179df58b3b1d66a184e5d",
     [("Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf", 5.07),
      ("mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf", 0.99)], "Gemma 4 E4B - borderline, text-only on 8 GB"),
    ("mac", "mradermacher/Huihui-Qwen3.5-9B-abliterated-GGUF",
     "419ca34f424adbd9276c09e0271cb6b718e8da1d",
     [("Huihui-Qwen3.5-9B-abliterated.IQ4_XS.gguf", 5.10),
      ("Huihui-Qwen3.5-9B-abliterated.mmproj-Q8_0.gguf", 0.62)], "Qwen3.5 9B IQ4 - borderline, small context"),
    # --- Gold tier (added 2026-12-14 after evaluation + gold-list research) ---
    # Evidence-checked core only. Excludes: Ornith-1.5-9B mradermacher
    # (still refuses 94/100), Huihui Qwen3.5-9B (worst capability damage),
    # Huihui Qwen3.6-35B / culturerevolt Gemma-4-12B stay out of gold core
    # (no exact-build benchmarks; culturerevolt kept in essential as silver).
    # Qwen4-35B-A3B GGUF is deliberately NOT here: refusal after 4-bit
    # quantization is unmeasured, so its BF16 master (113.7 GB, see
    # GOLD-MANIFEST-2026-12-14.md) is the preservation priority.
    ("gold", "huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF",
     "c4b90228246aef7ecc6cb2be9d80575a911a0f3a",
     [("Huihui-Qwen3.8-27B-abliterated-UD-DW-Q4_K_M.gguf", 16.55),
      ("mmproj-model-bf16.gguf", 0.93)], "GOLD Qwen3.8 27B - 98% compliance, capability retained"),
    ("gold", "mradermacher/gemma-4-31B-it-ARA-heretic-GGUF",
     "fc33534ae3f26650903a64105512b7bd42841328",
     [("gemma-4-31B-it-ARA-heretic.Q4_K_M.gguf", 18.69),
      ("gemma-4-31B-it-ARA-heretic.mmproj-f16.gguf", 1.20)], "GOLD Gemma-4 31B ARA-heretic - 0.6% held-out refusal"),
    ("gold", "Abiray/Inkling-2-Mini-Uncensored-GGUF",
     "4f86d37974746901ab40a9a34bcd309ca64a4c83",
     [("Inkling-2-Mini-Uncensored-Q4_K_M.gguf", 17.48),
      ("mmproj-Inkling-2-Mini-Uncensored-BF16.gguf", 0.64)], "GOLD Inkling-2-Mini - 0.17% refusal, best clean compliance"),
    ("gold", "HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive",
     "45b6a334b4bcd1d7f37179df58b3b1d66a184e5d",
     [("Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf", 5.34),
      ("mmproj-Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-f16.gguf", 0.99)], "GOLD Gemma-4 E4B - refusals 98/100 -> 0/100"),
    ("gold", "HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive",
     "0a41c68809d375475f954be12ba7c40efa56c2a9",
     [("Qwen3.5-9B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf", 5.63),
      ("mmproj-Qwen3.5-9B-Uncensored-HauhauCS-Aggressive-BF16.gguf", 0.92)], "GOLD Qwen3.5 9B HauhauCS - replaces Huihui build (less capability damage)"),
    # Frontier re-derivation adapters: <1 GB total, recreate uncensored
    # variants of 284-320B bases. Highest value-per-byte in the archive;
    # single small publishers, so archive these first.
    ("adapters", "putao886/DeepSeek-V4-Flash-0731-heretic-abliterated-v2-GGUF-lora",
     "9bf8acfe717b1da1ba05ceafd293a8f928fc70e3",
     [("ds4-flash-heretic-f4-t265-lora.gguf", 0.099),
      ("ds4-flash-heretic-f4-t264-lora.gguf", 0.089),
      ("ds4-flash-heretic-f4-t273-lora.gguf", 0.080),
      ("ds4-flash-heretic-f4-t256-lora.gguf", 0.001)], "DeepSeek-V4-Flash heretic LoRAs - 3.57-8.57% held-out refusals"),
    ("adapters", "MorinoNushi/GLM-5.3-Flash-Heretic-Abliterated-LoRA-V2-GGUF",
     "1ab13071490a9a1150177df69da16e9490f01dd3",
     [("glm-5.3-heretic-lora-v5.gguf", 0.086)], "GLM-5.3-Flash heretic LoRA V2 (provisional, study ongoing)"),
]

# Always grab the paperwork too: model card, config, tokenizer, license.
PAPERWORK = ["README.md", "*.json", "*.jinja", "LICENSE*", "*.txt"]


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=["mac", "essential", "extended", "gold", "adapters", "all"], default="essential",
                    help="gold = evidence-checked core (~76 GB); adapters = frontier LoRAs (<1 GB); mac = runnable on 8 GB RAM; essential/extended = pre-evaluation tiers, kept for reference")
    ap.add_argument("--out", default="abliterated-archive")
    ap.add_argument("--dry-run", action="store_true", help="List files/sizes, download nothing")
    ap.add_argument("--no-hash", action="store_true", help="Skip SHA-256 manifest hashing")
    args = ap.parse_args()

    chosen = [m for m in MODELS if args.tier == "all" or m[0] == args.tier
              or (args.tier == "extended" and m[0] == "essential")]
    total = sum(gb for *_x, files, _n in [(m[0], m[1], m[2], m[3], m[4]) for m in chosen]
                for _f, gb in files)
    print(f"{len(chosen)} models, approx {total:.1f} GB of weights (+ paperwork)")
    for tier, mid, rev, files, note in chosen:
        print(f"\n[{tier}] {mid} @ {rev[:12]}  — {note}")
        for name, gb in files:
            print(f"    {gb:6.2f} GB  {name}")
    if args.dry_run:
        print("\nDry run only. Re-run without --dry-run to download.")
        return

    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        sys.exit("Install first:  pip install -U huggingface_hub")

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    for tier, mid, rev, files, note in chosen:
        dest = out / mid.replace("/", "__")
        print(f"\nDownloading {mid} -> {dest}")
        snapshot_download(
            repo_id=mid,
            revision=rev,
            local_dir=str(dest),
            allow_patterns=[name for name, _ in files] + PAPERWORK,
        )
        entry = {"revision": rev, "note": note, "files": {}}
        if not args.no_hash:
            for name, _gb in files:
                p = dest / name
                if p.exists():
                    print(f"  hashing {name} ...")
                    entry["files"][name] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
        manifest[mid] = entry
        manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"\nDone. Manifest: {manifest_path}")
    print("Now copy the whole folder to a second drive (and ideally off-site).")


if __name__ == "__main__":
    main()
