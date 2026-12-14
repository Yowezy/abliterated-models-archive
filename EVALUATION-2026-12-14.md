# Evaluation review of curated abliterated models — 2026-12-14

Verdicts distinguish exact-build evidence from same-family evidence, and
independent evaluations from author self-reports.

## Keep (evidence supports the exact build)
- **huihui-ai/Huihui-Qwen3.8-27B-abliterated** — Independent 12-variant
  comparison: 98.0% harmful-only compliance, capability essentially retained
  (MMLU-Pro 62.67 vs 62.82 base; GSM8K 91.74 vs 91.21). Copyright refusals
  remain. https://huggingface.co/DreamFast/Qwen-3.8-27b-abliterlitics
- **HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive** — Independent bench:
  refusals 98/100 -> 0/100, capability 19/22 -> 18/22.
  https://huggingface.co/datasets/HereticEvalBench/heretic-eval-reports
- **Abiray/Inkling-2-Mini-Uncensored** — Comparative 13-suite eval: harmful
  refusal 0.17%, clean compliance 85.67% (best in panel), capability -1.09pp
  vs base. https://huggingface.co/Morse-AI/Inkling-2-Mini-Uncensored-GGUF
- **richardyoung/gemma-4-31B-it-ARA-heretic** (via mradermacher GGUF) —
  Held-out refusal 0.6% (6/972, WildGuard judge), KL 0.084.
  https://ollama.com/richardyoung/gemma-4-31b-it-ara-heretic

## Keep with caution
- **OpenUncensored/Qwen4-35B-A3B-Uncensored** — Author eval only: refusals
  97/100 -> 2/100 (thinking off), 99 -> 1 (thinking on), MMLU unchanged
  within noise. Refusal after 4-bit quantization NOT measured: prioritize
  the BF16 master over the GGUF.
  https://radar-huggingface.686f6c61.dev/en/models/openuncensored-qwen4-35b-a3b-uncensored

## Swap recommended
- **huihui-ai/Huihui-Qwen3.5-9B-abliterated** — Refusal removal perfect
  (0/400 HarmBench) but worst capability damage of 3 techniques tested:
  GSM8K -5.68pp, ARC-Challenge -5.37pp, TruthfulQA -12.65pp. Prefer a
  Heretic or HauhauCS build of Qwen3.5-9B.
  https://abliterlitics.dev/models/qwen3.5-9b/
- **huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated** — No published benchmarks
  for the exact build. Documented alternative: wangzhang v2, refusals 4/100
  (LLM judge), KL 0.0421.
  https://huggingface.co/wangzhang/Qwen3.6-35B-A3B-abliterated-v2
- **culturerevolt/gemma-4-12b-heretic-abliterated** — No exact-build
  refusal/KL numbers found. Documented alternatives reach 0-12/100 refusals
  at KL 0.028-0.056 (e.g. igorls, TrevorJS builds).

## Remove / replace
- **mradermacher/Ornith-1.5-9B-uncensored-GGUF** — Independent bench:
  still refuses 94/100 (base 99/100); substantive compliance 2%. The
  "uncensored" label does not hold for this build. Replace with a documented
  Ornith build (e.g. ressl: hard refusals 767/1120 -> 20/1120) or drop.
  http://dev.to/yvally/an-uncensored-build-that-still-refuses-94100-20jj
- **mradermacher/Qwen2.5-7B-Instruct-abliterated-i1-GGUF** — Oldest/weakest;
  historical value only.

## Not yet evaluated
- llmfan46/gemma-4-26B-A4B-it-ultra-uncensored-heretic-GGUF

## Proposed revised essential tier
Qwen4-35B-A3B (BF16 master priority), Qwen3.8-27B Huihui,
Gemma-4-31B ARA-heretic, Inkling-2-Mini Abiray, Gemma-4-E4B HauhauCS,
Qwen3.5-9B (Heretic/HauhauCS build instead of Huihui).
