# Bilge-9B-Base için GGUF ölçümleri

> **Built with Bilge** — https://bilge.gov.tr/license
>
> Bu çalışmada TÜBİTAK BİLGEM tarafından geliştirilen Bilge-9B-Base modeli kullanılmıştır.

Bu depo, TÜBİTAK BİLGEM'in Bilge-9B-Base modelinin GGUF sürümlerini aynı koşullarda ölçmek için kullanılan betikleri ve ölçüm sonuçlarını içerir. Ölçümler, [Moxy-Bilge-9B-Base-TR-GGUF](https://huggingface.co/xymoxy/Moxy-Bilge-9B-Base-TR-GGUF) dosyalarını hazırlarken ve Hugging Face'teki diğer topluluk dosyalarıyla karşılaştırırken yapıldı. Bağımsız bir çalışmadır; TÜBİTAK veya TÜBİTAK BİLGEM ile bağlantısı yoktur.

Model ağırlıkları ve veri setleri bu depoda bulunmaz; betikler bunları kaynaklarından indirir.

## Bulgular

1. **Tekrar cezası sayı yazımını bozar.** Bilge'nin kelime bölücüsü, sayının önündeki boşluğu ayrı bir token olarak yazar. Tekrar cezası bu token'ı cezalandırdığı için model sayı yazmaktan kaçınır. Orijinal modelin önerdiği 1,1 değeri GGUF dosyalarına da aktarılır ve llama.cpp bunu sıcaklık 0'da bile uygular. BİLGEM'in GSM8K-TR test setinin ilk 100 sorusunda, çözümü modelin kendisi yazdığı ölçümde, 6G dosyası ceza 1,0 ile 62, 1,1 ile 2 soruyu doğru çözdü (`bilge_setleri/gsm_ceza.py`). Ollama ve LM Studio dosyadaki değeri okumaz ve kendi varsayılanları olan 1,1'i uygular.
2. **Kelime bölücü.** Bilge'nin kuralı llama.cpp'ye 11 Aralık 2026'da eklendi. Denediğimiz Ollama (0.40.19) ve LM Studio (0.4.26) sürümleri bu kuralı tanımıyor. Bu programlarda bulunan `zonos3` kuralı, Türkçe test metnimizde Bilge'nin kuralından token'ların yalnızca %0,04'ünde ayrıldı. Yaygın kullanılan `llama-bpe` kuralı ise `Türkiye'de` gibi kesme işaretli ekleri farklı böler.
3. **6G ve Q4'te sıkıştırmanın doğruluğa etkisi küçüktür.** BİLGEM'in dört test setinin tamamında, 5,5 ve 6,1 GB'lık iki Moxy dosyasının Q8_0'a göre farkı her görevde 1,3 puanın altında kaldı. Daha küçük dosyalarda kayıp, en çok şık harfiyle puanlanan görevlerde görülür: 5G'de en çok 1,6, 4G'de en çok 3,5 puan. Dosyalar arasındaki fark doğrulukta değil, olasılık dağılımının orijinale yakınlığında görülür (aşağıdaki sapma ve KLD tabloları).
4. **Orijinale en yakın dosyalar aynı yöntemi paylaşıyor.** Ölçtüğümüz dosyalar arasında önem matrisi (imatrix) kullanan ve çıkış katmanını Q8_0'da tutanlar, aynı boyutta orijinale en yakın çıkanlardı.
5. **Tek ölçüme güvenmek yanıltabilir.** 5,00 GB'lık 5G denememiz Türkçe Vikipedi metninde aynı boydaki IQ4_XS dosyalarından daha düşük KLD verdi (0,0164'e karşı 0,0180), ama 11 görevlik testte şık olasılıklarında IQ4_XS'ten anlamlı olarak daha uzak çıktı. Önem matrisimiz de Vikipedi metninden hesaplandığı için metin ölçümü bu dosyayı kayırmış olabilir. 4,25 GB'lık 4G ise iki ölçümde de aynı boydaki Pinn IQ3_M'den daha düşük sapma verdi; 11 görevlik testte fark yalnızca İngilizcede anlamlıdır.

Hugging Face'teki 48 türev deponun taraması: [`tarama/`](tarama/).

## Sonuçlar

### BİLGEM test setleri

ARC-Challenge-TR (1.172), HellaSwag-TR (1.554), PIQA-TR (1.838) ve GSM8K-TR (1.319) setlerinin tamamı. Ayrıntılar ve ham kayıtlar: [`bilge_setleri/`](bilge_setleri/).

| Görev | Q8_0 | Moxy 6G | Moxy Q4 | 5G (yayımlanmadı) | Moxy 4G |
|---|---:|---:|---:|---:|---:|
| ARC-Challenge-TR (harf) | 72,95 | 72,78 | 71,67 | 71,50 | 70,48 |
| HellaSwag-TR (metin) | 70,59 | 70,53 | 70,53 | 70,40 | 69,76 |
| HellaSwag-TR (harf) | 71,43 | 71,62 | 71,43 | 71,69 | 69,82 |
| PIQA-TR (metin) | 74,32 | 74,76 | 74,37 | 74,16 | 74,21 |
| PIQA-TR (harf) | 65,18 | 64,36 | 64,47 | 63,55 | 61,64 |
| GSM8K-TR (doğrudan cevap) | 14,10 | 13,42 | 13,87 | 13,80 | 13,65 |

Çoktan seçmeli görevler örneksiz ve olasılıkla puanlandı ("harf": şık harfinin olasılığı; "metin": cevap metninin token başına ortalama olasılığı). GSM8K-TR'de beş eğitim örneği verildi ve sayı çözüm yazdırılmadan istendi. Q8_0'a göre farklar kesin McNemar testiyle sınandı. 6G'de anlamlı fark yoktur; Q4'te yalnızca ARC-Challenge-TR'deki −1,28 puan anlamlıdır (p = 0,04). 5G'de ARC-Challenge-TR (−1,45, p = 0,03) ve PIQA-TR harf (−1,63, p = 0,003), 4G'de ARC-Challenge-TR (−2,47), PIQA-TR harf (−3,54) (ikisinde de p < 0,01) ve HellaSwag-TR harf (−1,61, p = 0,05) farkları anlamlıdır. BİLGEM'in istemleri yayımlanmadığı için sayılar resmî model kartıyla doğrudan karşılaştırılamaz.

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
| 5G (yayımlanmadı) | 5,00 GB | 58,9 | −0,3 [−1,5, +0,9] | 15,2 / 20,5 |
| Moxy 4G | 4,25 GB | 57,6 | −1,5 [−2,9, −0,2] | 40,1 / 43,2 |
| Pinn IQ3_M | 4,25 GB | 58,1 | −1,1 [−2,6, +0,4] | 45,8 / 52,7 |

- "Sapma", her soruda şıklara verilen olasılıkların Q8_0'dan ortalama ayrılmasıdır (KL ×1000; küçük olan orijinale daha yakın). Doğruluk yalnızca en olası şık değiştiğinde fark görür; bu ölçü olasılıklardaki her kaymayı gösterir.
- Alt kümeler küçük olduğundan (görev başına 100–300 soru) doğruluk farklarının çoğu anlamlı değildir.
- Moxy Q4, Kagan, 5G, Moxy 4G ve Pinn IQ3_M dışındaki dosyalar, dosyaların kaynağı söylenmeden yürütülen ayrı bir oturumda ölçüldü. Bu beş dosya sonradan aynı düzenekle ölçüldü.
- Aynı boydaki dosyaların eşleştirilmiş karşılaştırması (`tablolar.md` sonu): Moxy 4G, Pinn IQ3_M'ye göre İngilizcede anlamlı olarak daha yakın (−9,4 [−17,2, −2,2]), Türkçede fark anlamlı değil (−5,8 [−13,8, +3,0]). 5G ise Yimila IQ4_XS'ten anlamlı olarak daha uzak (TR +3,1 [+0,7, +5,7], EN +7,5 [+4,6, +11,2]); bu yüzden yayımlanmadı.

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

#### 4–5 GB arası

Aynı ölçüm, daha küçük dosyalarda:

| Dosya | Boyut | Ortalama KLD | En olası token'da aynılık |
|---|---:|---:|---:|
| 5G (yayımlanmadı) | 5,00 GB | 0,0164 | %92,1 |
| IQ4_XS (Yimila, Kaiwen, Pinn, risorc) | 5,00 GB | 0,0180–0,0181 | %91,3–91,5 |
| risorc Dyn-Q3_K | 5,00 GB | 0,0250 | %91,3 |
| Q3_K_L (Kaiwen, Pinn) | 4,86 GB | 0,0327–0,0328 | %88,8–89,0 |
| Q3_K_M (Kaiwen, Yimila, Pinn) | 4,51 GB | 0,0363–0,0365 | %88,3–88,6 |
| Moxy 4G | 4,25 GB | 0,0393 | %88,6 |
| Pinn IQ3_M | 4,25 GB | 0,0498 | %87,1 |
| kompakt IQ3_M | 4,25 GB | 0,1196 | %80,9 |
| Kaiwen IQ3_S | 4,14 GB | 0,0475 | %87,6 |

![4–5 GB arası dosyalarda Q8_0'a göre ortalama KLD](kld/kld_kucuk.png)

## Çalıştırma

Gerekenler: Bilge kelime bölücü desteği olan bir llama.cpp derlemesi (`master`, 11 Aralık 2026 ve sonrası), Python 3, `huggingface_hub`, `pandas`, `pyarrow`, `numpy`, `requests`; grafik için `matplotlib`. Orijinal modeli indirmek için Hugging Face'te erişim onayı gerekir.

```bash
# BİLGEM test setleri (etiketler: Q8 referans, 6G, Q4, 5G, 4G)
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
- Topluluk dosyaları 11–13 Aralık 2026'da indirildi; depolar sonradan güncellenmiş olabilir.
- KLD metni yalnızca Vikipedi'den alındı; farklı türde metinlerde sonuçlar değişebilir.

## Lisans

Bu depodaki betikler Apache License 2.0 ile yayımlanır (`LICENSE`). Bilge-9B-Base ve türevleri TÜBİTAK Bilge Community License (`bilge-community-1.0`) kapsamındadır: https://bilge.gov.tr/license. Kullanılan veri setleri kendi lisanslarına tabidir.
