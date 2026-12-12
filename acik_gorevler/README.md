# Herkese açık 11 görev

Türkçe ve İngilizce açık veri setlerinden sabit alt kümelerle (seed 1234) ölçüm. Her dosyaya aynı 2.600 soru sorulur.

| Görev | Kaynak | Soru |
|---|---|---:|
| TurkishMMLU | AYueksel/TurkishMMLU | 300 |
| ARC-TR | malhajar/arc-tr-v0.2 | 300 |
| HellaSwag-TR | malhajar/hellaswag_tr-v0.2 | 150 |
| GSM8K-TR | malhajar/gsm8k_tr-v0.2 | 100 |
| Belebele (TR) | facebook/belebele, tur_Latn | 300 |
| XCOPA (TR) | cambridgeltl/xcopa, tr | 300 |
| MMLU | cais/mmlu | 300 |
| ARC-Challenge | allenai/ai2_arc | 300 |
| HellaSwag | Rowan/hellaswag | 150 |
| GSM8K | openai/gsm8k | 100 |
| Belebele (EN) | facebook/belebele, eng_Latn | 300 |

- **Harfli görevler** (MMLU, TurkishMMLU, Belebele): örneksiz; soru ve şıklar istemde, ` A` / ` B` … token'larının olasılığı.
- **Devam görevleri** (ARC, HellaSwag, XCOPA): örneksiz; her seçeneğin toplam log-olasılığı (acc) ve karakter uzunluğuna bölünmüş hali (acc_norm).
- **GSM8K:** beş örnek, açgözlü üretim, en çok 320 token, tekrar cezası 1.0; son sayı karşılaştırılır. GSM8K-TR'nin eğitim bölümü olmadığı için örnekler test bölümünün ilk beş sorusundan alınmış ve ölçümden çıkarılmıştır.
- **İstatistik:** Q8_0 ile soru soru eşleştirme; görevlerde kesin McNemar testi, ortalamalarda 10.000 tekrarlı eşleştirilmiş bootstrap.
- **Sapma (KL):** Her soruda şıklara verilen olasılıklar dağılıma çevrilir ve KL(Q8_0‖dosya) ortalaması alınır (×1000).

`llama-server` istemdeki token'ların olasılığını döndürmediği için `degerlendir.py`, her seçeneğin token'larını dilbilgisi kısıtıyla üretmeye zorlar ve her adımın ham olasılığını okur. Bu, istemi tek geçişte puanlamakla aynı koşullu olasılıkları verir.

| Dosya | Görev |
|---|---|
| `betikler/veri_indir.py` | Veri setlerini `veri_ham/` klasörüne indirir. |
| `betikler/hazirla.py` | Alt kümeleri üretir (`veri/`). |
| `betikler/degerlendir.py` | Çalışan bir `llama-server`'a karşı görevleri puanlar. |
| `betikler/hepsini_calistir.sh` | `modeller.tsv`'deki dosyaları sırayla ölçer. |
| `betikler/analiz.py` | `tablolar.md` ve `ozet.json` dosyalarını üretir. |
| `ham/` | Her dosya için soru bazında sonuçlar. |
