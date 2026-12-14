# قائمة الذهب — بيان الأرشيف (2026-12-14)

هذا البيان يربط قائمة "الذهب" بالملفات الفعلية: كل معرّف ونسخة (revision)
وحجم هنا تم التحقق منه مباشرة من Hugging Face API بتاريخ 2026-12-14،
إلا ما ذُكر أنه تقريبي. الطبقات القديمة (`essential` / `extended`) باقية
في السكربت للمرجع فقط — لا تحمّلها، فهي قبل التقييم.

## ١. النواة الذهبية الجاهزة للتشغيل — 68.4 GB

```bash
pip install -U huggingface_hub
python archive_download.py --tier gold --out ~/abliterated-archive
```

| النموذج | الحجم | الدليل |
|---|---|---|
| huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF | 17.5 GB | امتثال 98%، القدرات محفوظة (مستقل) |
| mradermacher/gemma-4-31B-it-ARA-heretic-GGUF | 19.9 GB | رفض 0.6% على مجموعة محجوبة |
| Abiray/Inkling-2-Mini-Uncensored-GGUF | 18.1 GB | رفض 0.17%، أفضل امتثال نظيف |
| HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive | 6.3 GB | الرفض 98/100 ← 0/100 (مستقل) |
| HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive @ `0a41c688` | 6.6 GB | بديل Huihui: ضرر قدرات أقل |

## ٢. ملفات إعادة الاشتقاق (LoRA) — 0.4 GB فقط، حمّلها أولاً

```bash
python archive_download.py --tier adapters --out ~/abliterated-archive
```

- `putao886/DeepSeek-V4-Flash-0731-heretic-abliterated-v2-GGUF-lora`
  @ `9bf8acfe` — 4 ملفات، 0.27 GB، رفض 3.57–8.57% (محجوب، من الناشر).
- `MorinoNushi/GLM-5.3-Flash-Heretic-Abliterated-LoRA-V2-GGUF`
  @ `1ab13071` — 0.086 GB، مؤقت (الدراسة لم تكتمل).
  ملاحظة: ظهرت نسخة V3 أحدث (`c5623df0`، 0.068 GB) لم تُقيَّم بعد —
  لم أستبدلها بصمت؛ القرار لك بعد قياسها.

هذه أثمن ما في الأرشيف لكل بايت: تعيد إنتاج نسخ غير خاضعة للرقابة من
نماذج عملاقة (284–320B) بدون حفظ أوزانها، وناشروها أفراد صغار —
خطر الحذف/الاختفاء عندهم أعلى، فهي الأولوية الأولى.

## ٣. النسخ الأصلية BF16 (للحفظ الطويل، ليست في طبقة gold)

- `OpenUncensored/Qwen4-35B-A3B-Uncensored` @ `0b86787a` — 113.7 GB.
  أولوية قصوى: رفض نسخة GGUF المضغوطة غير مقاس، فالأصل هو الضمان.
- `coder3101/gemma-4-31B-it-heretic` @ `9a1c7f5d` — 62.6 GB
  (ملفا safetensors + tokenizer + chat template). كانت ناقصة من خطتنا.
- `HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive` — ملف
  BF16.gguf بحجم 17.9 GB داخل نفس المستودع.
- بقية خطة BF16 في `archive-database/catalog.sqlite` (جدول
  `archive_plan`) ما زالت كما هي، مع تنبيه: نسخة AEON من Qwen3.6-27B
  نزلت من الذهب بعد أن كذّب التقييم المستقل تسويقها.

## ٤. ما حُذف أو نُزّل ولماذا

- **حذف:** mradermacher/Ornith-1.5-9B "uncensored" — يرفض 94/100 فعلياً.
- **حذف من الأساسي:** Qwen2.5-7B — تاريخي فقط.
- **تنزيل لفضي:** Huihui Qwen3.5-9B (أكبر ضرر قدرات)، Huihui
  Qwen3.6-35B وculturerevolt Gemma-4-12B (لا بنچمارك للنسخة نفسها).

## ٥. الحساب على جهازك الحالي

gold (68.4) + adapters (0.4) = **~68.8 GB** من 264 GiB فاضية على
MacBook M1 — يبقى ~195 GiB. النسخ الأصلية BF16 (~430–480 GB للقائمة
الكاملة) تنتظر قرصاً خارجياً؛ الفهرس وحده على GitHub Private.
