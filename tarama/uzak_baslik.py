# Hugging Face'teki GGUF dosyalarının üst verisini ve tensör türlerini, dosyanın yalnızca başını
# HTTP aralık isteğiyle (8 MB'lık parçalar hâlinde) indirerek okur. Sonuçlar: basliklar.json
# Kullanım: python3 uzak_baslik.py 'depo/adi::dosya.gguf' ['depo/adi::dosya.gguf' ...]
import collections
import json
import struct
import sys

import requests
from huggingface_hub import get_token, hf_hub_url

PARCA_BOYUTU = 8 << 20

# GGML tensör türü numaraları (ggml.h)
TENSOR_TURLERI = {0: "F32", 1: "F16", 2: "Q4_0", 3: "Q4_1", 6: "Q5_0", 7: "Q5_1", 8: "Q8_0", 9: "Q8_1",
                  10: "Q2_K", 11: "Q3_K", 12: "Q4_K", 13: "Q5_K", 14: "Q6_K", 15: "Q8_K", 16: "IQ2_XXS",
                  17: "IQ2_XS", 18: "IQ3_XXS", 19: "IQ1_S", 20: "IQ4_NL", 21: "IQ3_S", 22: "IQ2_S",
                  23: "IQ4_XS", 24: "I8", 25: "I16", 26: "I32", 27: "I64", 28: "F64", 29: "IQ1_M", 30: "BF16"}

# GGUF değer türleri: sabit boyutlu olanların struct biçimleri. 8 = metin, 9 = dizi.
SABIT_BICIMLER = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?",
                  10: "<Q", 11: "<q", 12: "<d"}
METIN, DIZI = 8, 9


class UzakOkuyucu:
    """Uzak dosyayı baştan sırayla okur; gerektikçe yeni bir parça indirir."""

    def __init__(self, url):
        self.url = url
        self.tampon = b""
        self.konum = 0
        token = get_token()
        self.basliklar = {"Authorization": f"Bearer {token}"} if token else {}

    def _yeterince_indir(self, bayt_sayisi):
        while self.konum + bayt_sayisi > len(self.tampon):
            baslangic = len(self.tampon)
            bitis = baslangic + max(PARCA_BOYUTU, bayt_sayisi) - 1
            yanit = requests.get(self.url, headers={**self.basliklar, "Range": f"bytes={baslangic}-{bitis}"}, timeout=120)
            yanit.raise_for_status()
            if not yanit.content:
                raise EOFError("dosya beklenenden kısa")
            self.tampon += yanit.content

    def oku(self, bayt_sayisi):
        self._yeterince_indir(bayt_sayisi)
        veri = self.tampon[self.konum:self.konum + bayt_sayisi]
        self.konum += bayt_sayisi
        return veri

    def u32(self):
        return struct.unpack("<I", self.oku(4))[0]

    def u64(self):
        return struct.unpack("<Q", self.oku(8))[0]

    def metin(self):
        return self.oku(self.u64()).decode("utf-8", "replace")

    def deger(self, tur):
        if tur in SABIT_BICIMLER:
            bicim = SABIT_BICIMLER[tur]
            return struct.unpack(bicim, self.oku(struct.calcsize(bicim)))[0]
        if tur == METIN:
            return self.metin()
        if tur == DIZI:
            eleman_turu, eleman_sayisi = self.u32(), self.u64()
            if eleman_turu in SABIT_BICIMLER:
                # Sayı dizileri (ör. token puanları) atlanır; yalnızca uzunlukları kaydedilir.
                self.oku(eleman_sayisi * struct.calcsize(SABIT_BICIMLER[eleman_turu]))
                return f"<dizi {eleman_sayisi}>"
            elemanlar = [self.deger(eleman_turu) for _ in range(eleman_sayisi)]
            return elemanlar if eleman_sayisi <= 8 else f"<dizi {eleman_sayisi}>"
        raise ValueError(f"bilinmeyen GGUF değer türü: {tur}")


def gguf_basligi(depo, dosya):
    okuyucu = UzakOkuyucu(hf_hub_url(depo, dosya))
    if okuyucu.oku(4) != b"GGUF":
        raise ValueError("GGUF dosyası değil")
    okuyucu.u32()  # sürüm
    tensor_sayisi, anahtar_sayisi = okuyucu.u64(), okuyucu.u64()

    ust_veri = {}
    for _ in range(anahtar_sayisi):
        anahtar = okuyucu.metin()
        ust_veri[anahtar] = okuyucu.deger(okuyucu.u32())

    tensor_turleri = collections.Counter()
    for _ in range(tensor_sayisi):
        okuyucu.metin()  # tensör adı
        boyut_sayisi = okuyucu.u32()
        for _ in range(boyut_sayisi):
            okuyucu.u64()
        tur = okuyucu.u32()
        okuyucu.u64()  # veri konumu
        tensor_turleri[TENSOR_TURLERI.get(tur, tur)] += 1

    # Kelime listesi gibi büyük alanlar atılır; kelime bölücüden yalnızca özet alanlar tutulur.
    tutulan_bolucu_alanlari = ("tokenizer.ggml.pre", "tokenizer.ggml.model", "tokenizer.ggml.add_bos_token")
    sonuc = {k: v for k, v in ust_veri.items()
             if not k.startswith("tokenizer.ggml.") or k in tutulan_bolucu_alanlari}
    sonuc.pop("general.license", None)
    sonuc.pop("general.tags", None)
    sonuc["_tensor_types"] = dict(tensor_turleri)
    sonuc["_ntok"] = ust_veri.get("tokenizer.ggml.tokens")
    return sonuc


if __name__ == "__main__":
    sonuclar = {}
    for arguman in sys.argv[1:]:
        depo, dosya = arguman.split("::")
        try:
            sonuclar[arguman] = gguf_basligi(depo, dosya)
        except Exception as hata:
            sonuclar[arguman] = {"error": str(hata)}
        b = sonuclar[arguman]
        print(arguman, "| pre:", b.get("tokenizer.ggml.pre"), "| imatrix:", b.get("quantize.imatrix.dataset"),
              "| tekrar cezası:", b.get("general.sampling.penalty_repeat"), "|", b.get("_tensor_types"),
              b.get("error", ""), flush=True)
    with open("basliklar.json", "w", encoding="utf-8") as cikti:
        json.dump(sonuclar, cikti, ensure_ascii=False, indent=1, default=str)
