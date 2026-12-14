#!/usr/bin/env python3
"""Download a model from the catalog by rank or Hugging Face model id."""
import argparse, csv, pathlib, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rank", type=int, help="Rank in models.csv (1-100)")
    ap.add_argument("--model", help="Hugging Face model id, e.g. org/name")
    ap.add_argument("--include", help="Only download files matching this pattern, e.g. '*Q4_K_M*'")
    ap.add_argument("--out", default="downloads", help="Output directory")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    rows = list(csv.DictReader((pathlib.Path(__file__).parent / "models.csv").open()))
    if args.rank:
        row = next((r for r in rows if int(r["rank"]) == args.rank), None)
        if not row:
            sys.exit(f"No model at rank {args.rank}")
        model_id, size = row["model_id"], row["repo_size_gb"]
    elif args.model:
        model_id, size = args.model, "unknown"
    else:
        sys.exit("Pass --rank or --model")

    print(f"Model: {model_id}  (full repo size: {size} GB, license check required)")
    if args.dry_run:
        print("Dry run only. Re-run without --dry-run to download.")
        return
    from huggingface_hub import snapshot_download
    path = snapshot_download(
        repo_id=model_id,
        local_dir=str(pathlib.Path(args.out) / model_id.replace("/", "__")),
        allow_patterns=[args.include] if args.include else None,
    )
    print(f"Saved to {path}")

if __name__ == "__main__":
    main()
