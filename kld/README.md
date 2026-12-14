# Metin üzerinde KLD

Türkçe Vikipedi'den alınan 8 makalede (40 × 512 token) her dosyanın token olasılıklarının Q8_0 referanstan ortalama sapması (`llama-perplexity --kl-divergence`).

| Dosya | Görev |
|---|---|
| `metin_indir.py` | Kalibrasyon (`calib.txt`, 15 makale) ve test (`eval.txt`, 8 makale) metinlerini indirir. İki set örtüşmez. |
| `kld.sh` | Referans olasılıklarını bir kez hesaplar, ardından verilen dosyaları ölçer. |
| `sonuclar/` | Ölçüm kayıtları. |
| `grafik.py` | `sonuclar/` kayıtlarından `kld.png` ve `kld_kucuk.png` grafiklerini çizer (matplotlib gerekir). |

Referansın token'ları kullanıldığı için sonuçlar kelime bölücü farkını değil, yalnızca ağırlıklardaki farkı gösterir.
