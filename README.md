# Bilge-9B-Base için GGUF ölçümleri

> **Built with Bilge** — https://bilge.gov.tr/license
>
> Bu çalışmada TÜBİTAK BİLGEM tarafından geliştirilen Bilge-9B-Base modeli kullanılmıştır.

Bu depo, TÜBİTAK BİLGEM'in Bilge-9B-Base modelinin GGUF sürümlerini aynı koşullarda ölçmek için kullanılan betikleri ve ölçüm sonuçlarını içerir. Ölçümler, [Moxy-Bilge-9B-Base-TR-GGUF](https://huggingface.co/xymoxy/Moxy-Bilge-9B-Base-TR-GGUF) dosyalarını hazırlarken ve Hugging Face'teki diğer topluluk dosyalarıyla karşılaştırırken yapıldı. Bağımsız bir çalışmadır; TÜBİTAK veya TÜBİTAK BİLGEM ile bağlantısı yoktur.

Model ağırlıkları ve veri setleri bu depoda bulunmaz; betikler bunları kaynaklarından indirir.

## Bulgular

1. **Tekrar cezası sayı yazımını bozar.** Bilge'nin kelime bölücüsü, sayının önündeki boşluğu ayrı bir token olarak yazar. Tekrar cezası bu token'ı cezalandırdığı için model sayı yazmaktan kaçınır. Orijinal modelin önerdiği 1,1 değeri GGUF dosyalarına da aktarılır ve llama.cpp bunu sıcaklık 0'da bile uygular. BİLGEM'in GSM8K-TR test setinin ilk 100 sorusunda, çözümü modelin kendisi yazdığı ölçümde, 6G dosyası ceza 1,0 ile 62, 1,1 ile 2 soruyu doğru çözdü (`bilge_setleri/gsm_ceza.py`). Ollama ve LM Studio dosyadaki değeri okumaz ve kendi varsayılanları olan 1,1'i uygular.
2. **Kelime bölücü.** Bilge'nin kuralı llama.cpp'ye 11 Aralık 2026'da eklendi. Denediğimiz Ollama (0.40.19) ve LM Studio (0.4.26) sürümleri bu kuralı tanımıyor. Bu programlarda bulunan `zonos3` kuralı, Türkçe test metnimizde Bilge'nin kuralından token'ların yalnızca %0,04'ünde ayrıldı. Yaygın kullanılan `llama-bpe` kuralı ise `Türkiye'de` gibi kesme işaretli ekleri farklı böler.
3. **Bu iki dosyada sıkıştırmanın doğruluğa etkisi küçüktür.** BİLGEM'in dört test setinin tamamında, 5,5 ve 6,1 GB'lık iki Moxy dosyasının Q8_0'a göre farkı her görevde 1,3 puanın altında kaldı. Dosyalar arasındaki fark doğrulukta değil, olasılık dağılımının orijinale yakınlığında görülür (aşağıdaki sapma ve KLD tabloları).
4. **Orijinale en yakın dosyalar aynı yöntemi paylaşıyor.** Ölçtüğümüz dosyalar arasında önem matrisi (imatrix) kullanan ve çıkış katmanını Q8_0'da tutanlar, aynı boyutta orijinale en yakın çıkanlardı.

Hugging Face'teki 48 türev deponun taraması: [`tarama/`](tarama/).

## Sonuçlar

### BİLGEM test setleri

ARC-Challenge-TR (1.172), HellaSwag-TR (1.554), PIQA-TR (1.838) ve GSM8K-TR (1.319) setlerinin tamamı. Ayrıntılar ve ham kayıtlar: [`bilge_setleri/`](bilge_setleri/).

| Görev | Q8_0 | Moxy 6G | Moxy Q4 |
|---|---:|---:|---:|
| ARC-Challenge-TR (harf) | 72,95 | 72,78 | 71,67 |
| HellaSwag-TR (metin) | 70,59 | 70,53 | 70,53 |
| HellaSwag-TR (harf) | 71,43 | 71,62 | 71,43 |
| PIQA-TR (metin) | 74,32 | 74,76 | 74,37 |
| PIQA-TR (harf) | 65,18 | 64,36 | 64,47 |
| GSM8K-TR (doğrudan cevap) | 14,10 | 13,42 | 13,87 |

Çoktan seçmeli görevler örneksiz ve olasılıkla puanlandı ("harf": şık harfinin olasılığı; "metin": cevap metninin token başına ortalama olasılığı). GSM8K-TR'de beş eğitim örneği verildi ve sayı çözüm yazdırılmadan istendi. Q8_0'a göre tek anlamlı fark, Moxy Q4'ün ARC-Challenge-TR'deki −1,28 puanıdır (kesin McNemar, p = 0,04). BİLGEM'in istemleri yayımlanmadığı için sayılar resmî model kartıyla doğrudan karşılaştırılamaz.

### Herkese açık 11 görev

TurkishMMLU, ARC-TR, HellaSwag-TR, GSM8K-TR, Belebele (TR), XCOPA (TR), MMLU, ARC-Challenge, HellaSwag, GSM8K ve Belebele (EN) setlerinden sabit alt kümeler; her dosyaya aynı 2.600 soru. GSM8K'de model çözümü kendisi yazdı (beş örnek, en olası seçim, tekrar cezası 1.0). Ayrıntılar ve ham kayıtlar: [`acik_gorevler/`](acik_gorevler/), tam tablolar: [`acik_gorevler/tablolar.md`](acik_gorevler/tablolar.md).

| Dosya | Boyut | Genel doğruluk | Q8_0'a göre fark [%95 GA] | Sapma TR / EN |
|---|---:|---:|---|---:|
| Q8_0 (referans) | 9,60 GB | 59,2 | — | — |
| Moxy 6G | 6,07 GB | 58,9 | −0,2 [−1,2, +0,7] | 4,3 / 6,4 |
| risorc Dyn-Q4_K | 6,07 GB | 58,7 | −0,5 [−1,5, +0,5] | 5,8 / 6,8 |
| BEG19 Q4_K_M | 5,67 GB | 59,9 | +0,7 [−0,3, +1,7] | 6,1 / 7,5 |
| Yimila Q4_K_M | 5,53 GB | 59,2 | −0,0 [−1,2, +1,1] | 10,7 / 11,3 |
| SBC Q4_K_M | 5,53 GB | 57,7 | −1,5 [−2,8, −0,2] | 15,8 / 21,6 |
| rabitrabi uyumlu Q4_K_M ¹ | 5,53 GB | 57,8 | −1,4 [−2,7, −0,1] | 59,5 / 21,4 |
| Kagan Q4_K_M ² | 5,53 GB | 59,3 | +0,2 [−1,2, +1,5] | 26,1 / 27,3 |
| Moxy Q4 | 5,51 GB | 58,4 | −0,8 [−1,8, +0,3] | 6,8 / 9,4 |
| risorc Q4_0 | 5,25 GB | 58,0 | −1,2 [−2,5, +0,1] | 19,4 / 21,2 |
| Yimila IQ4_XS | 5,00 GB | 59,6 | +0,4 [−0,8, +1,6] | 12,1 / 13,0 |

- "Sapma", her soruda şıklara verilen olasılıkların Q8_0'dan ortalama ayrılmasıdır (KL ×1000; küçük olan orijinale daha yakın). Doğruluk yalnızca en olası şık değiştiğinde fark görür; bu ölçü olasılıklardaki her kaymayı gösterir.
- Alt kümeler küçük olduğundan (görev başına 100–300 soru) doğruluk farklarının çoğu anlamlı değildir.
- Moxy Q4 ve Kagan dışındaki dosyalar, dosyaların kaynağı söylenmeden yürütülen ayrı bir oturumda ölçüldü. Moxy Q4 ve Kagan sonradan aynı düzenekle ölçüldü.

¹ `llama-bpe` kelime bölücüsünü kullanır; Türkçedeki yüksek sapmanın kaynağı budur.
² LoRA ile eğitilmiş bir sohbet modelidir; sapma, sıkıştırmadan değil eğitimden gelir.

### Metin üzerinde KLD

Türkçe Vikipedi'den 8 makalenin ilk 40 × 512 token'ı, Q8_0'a göre. Ayrıntılar: [`kld/`](kld/).

| Dosya | Boyut | Ortalama KLD | En olası token'da aynılık |
|---|---:|---:|---:|
| Moxy 6G | 6,07 GB | 0,0053 | %95,6 |
| risorc Dyn-Q4_K | 6,07 GB | 0,0068 | %95,4 |
| Moxy Q4 | 5,51 GB | 0,0073 | %95,1 |
| BEG19 Q4_K_M | 5,67 GB | 0,0075 | %95,0 |
| Yimila Q4_K_M | 5,53 GB | 0,0156 | %91,8 |
| imatrix'siz Q4_K_M (Orkhon, Aybars, rabitrabi, Ulku) | 5,53 GB | 0,0223 | %90,0 |
| Kagan Q4_K_M ² | 5,53 GB | 0,0319 | %88,9 |

![Q8_0'a göre ortalama KLD](kld/kld.png)

KLD ölçümünde her dosyaya referansın token'ları verilir; bu yüzden tablo yalnızca ağırlıklardaki farkı gösterir, kelime bölücü farkını göstermez.

## Çalıştırma

Gerekenler: Bilge kelime bölücü desteği olan bir llama.cpp derlemesi (`master`, 11 Aralık 2026 ve sonrası), Python 3, `huggingface_hub`, `pandas`, `pyarrow`, `numpy`, `requests`; grafik için `matplotlib`. Orijinal modeli indirmek için Hugging Face'te erişim onayı gerekir.

```bash
# BİLGEM test setleri (etiketler: Q8 referans, 6G, Q4)
LLAMA_BIN=/yol/llama.cpp/build/bin bilge_setleri/calistir.sh Q8 /yol/referans-Q8_0.gguf
LLAMA_BIN=/yol/llama.cpp/build/bin bilge_setleri/calistir.sh Q4 /yol/model.gguf
python3 bilge_setleri/analiz.py > bilge_setleri/sonuc.md

# Herkese açık 11 görev
python3 acik_gorevler/betikler/veri_indir.py
python3 acik_gorevler/betikler/hazirla.py
LLAMA_SERVER=/yol/llama.cpp/build/bin/llama-server acik_gorevler/betikler/hepsini_calistir.sh
python3 acik_gorevler/betikler/analiz.py

# KLD
python3 kld/metin_indir.py
LLAMA_BIN=/yol/llama.cpp/build/bin kld/kld.sh /yol/referans-Q8_0.gguf /yol/model.gguf
```

`acik_gorevler/modeller.tsv` ölçülecek dosyaları listeler; `yerel` satırlarında üçüncü sütuna dosyanın mutlak yolunu yazın. Diğer satırlardaki dosyalar Hugging Face'ten indirilir. `hazirla.py`'nin ürettiği görev dosyaları, bu depodaki sonuçlarda kullanılanlarla bayt düzeyinde aynıdır (12 Aralık 2026'da kontrol edildi). Vikipedi sayfaları zamanla değiştiği için `metin_indir.py` farklı metin indirebilir; sonuçlarda kullanılan metinlerin SHA-256 değerleri:

```
d5814de0d1cc7cbf428968017b8245b91674f0c95fe8cea9bf9b15d20a9eb4af  calib.txt
dd421238d4c6bdda33186976e4cca72ab364c58651aefe0a1ea914eaa91ba763  eval.txt
```

## Ortam

MacBook Pro M5, 16 GB bellek, macOS, Metal. llama.cpp `3118aea`. 16 GB belleğe BF16 model sığmadığı için bütün ölçümlerde referans, aynı llama.cpp sürümüyle üretilen Q8_0 dosyasıdır.

## Sınırlar

- Ölçümler tek bir makinede ve tek bir llama.cpp sürümüyle yapıldı.
- Topluluk dosyaları 11–12 Aralık 2026'da indirildi; depolar sonradan güncellenmiş olabilir.
- KLD metni yalnızca Vikipedi'den alındı; farklı türde metinlerde sonuçlar değişebilir.

## Lisans

Bu depodaki betikler Apache License 2.0 ile yayımlanır (`LICENSE`). Bilge-9B-Base ve türevleri TÜBİTAK Bilge Community License (`bilge-community-1.0`) kapsamındadır: https://bilge.gov.tr/license. Kullanılan veri setleri kendi lisanslarına tabidir.
