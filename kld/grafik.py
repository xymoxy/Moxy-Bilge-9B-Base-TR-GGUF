# sonuclar/*.kld kayıtlarındaki ortalama KLD değerlerinden kld.png grafiğini çizer.
# Kullanım: python3 grafik.py   (matplotlib gerekir)
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

KLASOR = os.path.dirname(os.path.abspath(__file__))

# (etiket, kayıt dosyası, Hugging Face'teki dosya boyutu GB). imatrix'siz dört dosya
# aynı sonucu verdiği için tek çubukta gösterilir.
DOSYALAR = [
    ("Moxy 6G", "Moxy-Bilge-9B-Base-TR-6G.kld", 6.07),
    ("risorc Dyn-Q4_K", "risorc-Bilge-9B-Dyn-Q4_K.kld", 6.07),
    ("Moxy Q4", "Moxy-Bilge-9B-Base-TR-Q4.kld", 5.51),
    ("BEG19 Q4_K_M", "BEG19-Bilge-9B-Base-Q4_K_M.kld", 5.67),
    ("Yimila Q4_K_M", "yimila-Bilge-9B-Base-Q4_K_M.kld", 5.53),
    ("imatrix'siz Q4_K_M (4 depo)", "Orkhon-Bilge-9B-base-Q4_K_M.kld", 5.53),
    ("Kagan Q4_K_M (LoRA ile eğitilmiş)", "Kagan-Bilge-9B-Q4_K_M.kld", 5.53),
]


def ortalama_kld(dosya_adi):
    metin = open(os.path.join(KLASOR, "sonuclar", dosya_adi), encoding="utf-8").read()
    eslesme = re.search(r"Mean\s+KLD:\s+([0-9.]+)", metin)
    if eslesme is None:
        raise ValueError(f"{dosya_adi}: 'Mean KLD' satırı bulunamadı")
    return float(eslesme.group(1))


satirlar = sorted(((etiket, ortalama_kld(kayit), boyut) for etiket, kayit, boyut in DOSYALAR),
                  key=lambda satir: satir[1], reverse=True)
etiketler = [f"{etiket}  ·  {boyut:.2f} GB".replace(".", ",") for etiket, _, boyut in satirlar]
degerler = [kld for _, kld, _ in satirlar]
renkler = ["#2f6fb0" if etiket.startswith("Moxy") else "#b8bec6" for etiket, _, _ in satirlar]

fig, eksen = plt.subplots(figsize=(8, 3.6), dpi=150)
cubuklar = eksen.barh(etiketler, degerler, color=renkler, height=0.62)
for cubuk, deger in zip(cubuklar, degerler):
    eksen.text(cubuk.get_width() + 0.0004, cubuk.get_y() + cubuk.get_height() / 2,
               f"{deger:.4f}".replace(".", ","), va="center", fontsize=8.5)
eksen.set_xlabel("Q8_0'a göre ortalama KLD (küçük = orijinale daha yakın)", fontsize=9)
eksen.set_title("Bilge-9B-Base GGUF dosyaları: Türkçe Vikipedi metninde sapma", fontsize=10, loc="left")
eksen.set_xlim(0, max(degerler) * 1.18)
eksen.tick_params(axis="both", labelsize=8.5)
eksen.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:.3f}".replace(".", ",")))
for kenar in ("top", "right"):
    eksen.spines[kenar].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(KLASOR, "kld.png"))
print("kld.png yazıldı")
