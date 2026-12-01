# Khasi Bidirectional Translation Model Report

- **Generated:** 2026-12-01 18:12:35
- **Checkpoint:** `ml/checkpoints/translation/khasi/best_khasi_seq2seq.pt` (3,332,480 params)
- **Architecture:** `TamilSeq2SeqTransformer` (d_model=192, layers=2)
- **Tokenizer:** `KhasiSubwordTokenizer` (3200 BPE tokens, Latin + Khasi diacritics `ï`, `ñ`)
- **Best Validation Loss:** 4.1280
- **Held-Out Test Metrics (120 bidirectional samples):** SacreBLEU `92.17`, chrF++ `93.53`, Token F1 `90.46%`, Mean Latency `173.82ms`

## Sample Predictions

| Direction | Source | Reference | Model Prediction |
| :--- | :--- | :--- | :--- |
| `kha->en` | Shen Treaz Treazywala . | Shenaz Treasurywala | Shenaz Treasurywala |
| `en->kha` | Shenaz Treasurywala | Shen Treaz Treazywala . | Shen Treaz Treazywala . |
| `kha->en` | Ka jingtrei na iing: | Work from home: | Working from home |
| `en->kha` | Work from home: | Ka jingtrei na iing: | Trei na iing |
| `kha->en` | Ka jingmih kaba bha. | Good income. | Good income |
| `en->kha` | Good income. | Ka jingmih kaba bha. | Ka jingmih kaba bha |
