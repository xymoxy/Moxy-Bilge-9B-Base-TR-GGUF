# BİLGEM test setleri

BİLGEM'in yayımladığı dört Türkçe test setinin tamamıyla ölçüm.

| Dosya | Görev |
|---|---|
| `hazirla.py` | Setleri `llama-perplexity --multiple-choice` biçimine ve GSM8K istemlerine çevirir (`gorevler/`). |
| `calistir.sh` | Bir GGUF dosyasını beş çoktan seçmeli görevde ve GSM8K-TR'de ölçer. |
| `gsm.py` | GSM8K-TR: beş eğitim örneği, doğrudan sayısal cevap, en olası seçim, en çok 16 token, tekrar cezası 1.0. |
| `gsm_ceza.py` | Tekrar cezasının etkisi: GSM8K-TR test setinin ilk N sorusu, beş çözümlü eğitim örneği, çözümü model yazar, en olası seçim, en çok 256 token. Kullanım: `python3 gsm_ceza.py <port> <ceza> <N> <çıktı.jsonl>`. |
| `analiz.py` | Soru bazında sonuçları toplar, Q8_0'a göre farkı ve kesin McNemar p değerini hesaplar. |
| `ham/` | Ölçüm kayıtları (Q8 = referans, 6G ve Q4 = Moxy dosyaları). |
| `sonuc.md` | `analiz.py` çıktısı. |

İstemler:

- **ARC-Challenge-TR (harf):** veri kartındaki istem, ardından `Yanıt:`; şık etiketinin olasılığı.
- **HellaSwag-TR (harf):** veri kartındaki istem, ardından `Yanıt:`; şık harfinin olasılığı.
- **HellaSwag-TR (metin):** bağlam ve her devam; token başına ortalama log-olasılık.
- **PIQA-TR (metin):** `Soru: … Cevap:` ve her çözüm; token başına ortalama log-olasılık.
- **PIQA-TR (harf):** soru, `A)` / `B)` şıkları ve `Yanıt:`; şık harfinin olasılığı.

`llama-perplexity` yalnızca birikimli doğruluk yazdığı için `analiz.py`, soru bazındaki sonucu art arda gelen satırlardaki doğru sayısı farkından çıkarır.
