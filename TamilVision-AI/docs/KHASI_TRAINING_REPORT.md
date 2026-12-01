# Khasi Bidirectional Translation Model Report

- **Generated:** 2026-12-01 17:14:07
- **Checkpoint:** `ml/checkpoints/translation/khasi/best_khasi_seq2seq.pt` (3,332,480 params)
- **Architecture:** `TamilSeq2SeqTransformer` (d_model=192, layers=2)
- **Tokenizer:** `KhasiSubwordTokenizer` (3200 BPE tokens, Latin + Khasi diacritics `ï`, `ñ`)
- **Best Validation Loss:** 4.1280
- **Held-Out Test Metrics (120 bidirectional samples):** SacreBLEU `1.88`, chrF++ `15.41`, Token F1 `17.71%`, Mean Latency `70.11ms`

## Sample Predictions

| Direction | Source | Reference | Model Prediction |
| :--- | :--- | :--- | :--- |
| `kha->en` | Shen Treaz Treazywala . | Shenaz Treasurywala | U BDDDDDI. |
| `en->kha` | Shenaz Treasurywala | Shen Treaz Treazywala . | Ka Jingpynthoh ia ka ri |
| `kha->en` | Ka jingtrei na iing: | Work from home: | The: Pale: |
| `en->kha` | Work from home: | Ka jingtrei na iing: | Ka jingsngewsih: |
| `kha->en` | Ka jingmih kaba bha. | Good income. | The situation is the situation. |
| `en->kha` | Good income. | Ka jingmih kaba bha. | Ka long kaba la shah pyniap. |
