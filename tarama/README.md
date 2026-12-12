# Hugging Face'teki Bilge-9B-Base türevleri: tarama (12 Aralık 2026)

Hugging Face'te `base_model:quantized:BILGEM-AI/Bilge-9B-base` etiketini taşıyan 48 depo tarandı (liste: `hf_liste_2026-12-12.json`). Bütün model kartları okundu. GGUF depolarında, dosyanın yalnızca başındaki üst veri HTTP aralık isteğiyle okundu (`uzak_baslik.py`; sonuçlar: `gguf_basliklari_2026-12-12.json`). Depolar bu tarihten sonra güncellenmiş olabilir.

```bash
# gerekli: huggingface_hub, requests
python3 tarama/uzak_baslik.py 'BEG19/BEG19-Bilge-9B-Base-GGUF::BEG19-Bilge-9B-Base-Q4_K_M.gguf'   # çıktı: basliklar.json
```

## Dağılım

| Biçim | Depo sayısı |
|---|---:|
| GGUF | 20 |
| MLX | 13 |
| vLLM ve diğer GPU biçimleri (FP8, INT8, AWQ, GPTQ, NVFP4, bitsandbytes) | 9 |
| EXL3 | 2 |
| ONNX, OpenVINO | 2 |
| Özel CUDA biçimi | 2 |

## GGUF dosyalarının üst verisi

Erişilebilen her depodan bir Q4 sınıfı dosya okundu (mergisi'de tek dosya olan Q3_K_S). "—" değerin dosyada bulunmadığını gösterir; bu durumda llama.cpp kendi varsayılanını (1.0) kullanır.

| Depo | `tokenizer.ggml.pre` | `penalty_repeat` | imatrix |
|---|---|---|---|
| risorc/risorc-Bilge-9B-GGUF | bilge | 1.1 | var |
| risorc/risorc-Bilge-9B-GGUF-stock | llama-bpe | 1.1 | var |
| BEG19/BEG19-Bilge-9B-Base-GGUF | bilge | 1.1 | var |
| kmyildiz/Yultuz-Bilge-9B-base-GGUF | bilge | 1.1 | var |
| Yimila/yimila-Bilge-9B-Base-GGUF | bilge | 1.1 | var |
| salihyesil59/Kagan-Bilge-9B-GGUF ¹ | bilge | 1.0 | var |
| UlkuTuncerKucuktas/Bilge-9B-base-GGUF | dbrx | 1.0 | yok |
| OrkhonAI/Orkhon-Bilge-9B-base-GGUF | bilge | 1.1 | yok |
| semihbceylan/SBC-Bilge-9B-GGUF | bilge | 1.1 | yok |
| rabitrabi/rabitrabi-Bilge-9B-GGUF | bilge | — | yok |
| rabitrabi/rabitrabi-Bilge-9B-GGUF (`uyumlu`) | llama-bpe | — | yok |
| AKYWorks/AKYWorks-Bilge-9B-Base-GGUF | llama-bpe | 1.1 | yok |
| bugraakdemir/kompakt-Bilge-9B-GGUF | llama-bpe | 1.1 | yok |
| mergisi/mergisi-Bilge-9B-GGUF | ufakzeka | 1.1 | yok |
| aybarsayan/Aybars-Bilge-9B-Base-GGUF | bilge | 1.1 | yok |
| emreseyhan/es-Bilge-9B-Base-GGUF | bilge | 1.1 | yok |
| xceptn/xceptn-Bilge-9B-base-GGUF | bilge | 1.1 | yok |
| kaiwen-technologies/Kaiwen-Bilge-9B-base-GGUF | bilge | 1.1 | yok |
| Mustafa5645344/Caliskan-Bilge-9B-TR-GGUF | bilge | 1.1 | yok |
| karabunar/karabunar-Bilge-9B-GGUF | bilge | 1.1 | yok |
| salihdeg/Salih-Bilge-9B-Base-GGUF | erişim kısıtlı | — | — |

¹ Kagan, LoRA ile eğitilmiş bir sohbet modelidir; yalnızca sıkıştırılmış bir sürüm değildir.

**Kelime bölücü kuralları.** `bilge`, modelin kendi kuralıdır ve llama.cpp'ye 11 Aralık 2026'da eklenmiştir. Diğer kurallar, Bilge desteği olmayan programlarda dosyanın açılması için kullanılmıştır. Bilge'nin kuralına göre farkları:

- `llama-bpe` ve `dbrx`: İngilizce kısaltma kuralı nedeniyle kesme işaretinden sonraki bazı ekleri ayırır (`Türkiye'de` → `Türkiye` + `'d` + `e`).
- `ufakzeka`: Sayıları rakam rakam böler (Bilge üçerli gruplar kullanır).
- `zonos3`: Bizim Türkçe test metnimizde token'ların %0,04'ünde fark verdi (yalnızca satır sonu boşlukları). Taranan depoların hiçbiri bu kuralı kullanmıyordu.

**Tekrar cezası.** Orijinal modelin önerdiği 1.1 değeri çoğu dosyada üst veride bulunur ve llama.cpp tarafından varsayılan olarak uygulanır. Bu değer sayı yazımını bozar (bkz. ana README). Birçok depo kartında bu konuda uyarı vardır. Değer dosyada yalnızca iki depoda 1.0'dır, rabitrabi dosyalarında ise hiç bulunmaz.
