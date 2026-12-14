# sonuclar/*.kld kayıtlarındaki ortalama KLD değerlerinden kld.png ve kld_kucuk.png grafiklerini çizer.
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

# 4–5 GB aralığı. Boyutlar Hugging Face'teki dosya boyutlarıdır.
KUCUK_DOSYALAR = [
    ("5G (yayımlanmadı)", "Moxy-Bilge-9B-Base-TR-5G.kld", 5.00),
    ("risorc Dyn-Q3_K", "risorc-Bilge-9B-Dyn-Q3_K.kld", 5.00),
    ("Yimila IQ4_XS", "yimila-Bilge-9B-Base-IQ4_XS.kld", 5.00),
    ("Kaiwen IQ4_XS", "Kaiwen-Bilge-9B-base-IQ4_XS-IMAT-TR.kld", 5.00),
    ("Pinn IQ4_XS", "Pinn-Bilge-9B-IQ4_XS.kld", 5.00),
    ("risorc IQ4_XS", "risorc-Bilge-9B-IQ4_XS.kld", 5.00),
    ("Kaiwen Q3_K_L", "Kaiwen-Bilge-9B-base-Q3_K_L-IMAT-TR.kld", 4.86),
    ("Pinn Q3_K_L", "Pinn-Bilge-9B-Q3_K_L.kld", 4.86),
    ("Kaiwen Q3_K_M", "Kaiwen-Bilge-9B-base-Q3_K_M-IMAT-TR.kld", 4.51),
    ("Pinn Q3_K_M", "Pinn-Bilge-9B-Q3_K_M.kld", 4.51),
    ("Yimila Q3_K_M", "yimila-Bilge-9B-Base-Q3_K_M.kld", 4.51),
    ("Moxy 4G", "Moxy-Bilge-9B-Base-TR-4G.kld", 4.25),
    ("Pinn IQ3_M", "Pinn-Bilge-9B-IQ3_M.kld", 4.25),
    ("kompakt IQ3_M", "kompakt-Bilge-9B-IQ3_M.kld", 4.25),
    ("Kaiwen IQ3_S", "Kaiwen-Bilge-9B-base-IQ3_S-IMAT-TR.kld", 4.14),
]


def ortalama_kld(dosya_adi):
    metin = open(os.path.join(KLASOR, "sonuclar", dosya_adi), encoding="utf-8").read()
    eslesme = re.search(r"Mean\s+KLD:\s+([0-9.]+)", metin)
    if eslesme is None:
        raise ValueError(f"{dosya_adi}: 'Mean KLD' satırı bulunamadı")
    return float(eslesme.group(1))


def ciz(dosyalar, baslik, cikti, boyuta_gore=False):
    # boyuta_gore: aynı boydaki dosyalar yan yana dursun diye önce boyuta, sonra KLD'ye göre sıralar.
    satirlar = sorted(((etiket, ortalama_kld(kayit), boyut) for etiket, kayit, boyut in dosyalar),
                      key=lambda satir: (satir[2], -satir[1]) if boyuta_gore else satir[1], reverse=not boyuta_gore)
    etiketler = [f"{etiket}  ·  {boyut:.2f} GB".replace(".", ",") for etiket, _, boyut in satirlar]
    degerler = [kld for _, kld, _ in satirlar]
    renkler = ["#2f6fb0" if etiket.startswith("Moxy") else "#b8bec6" for etiket, _, _ in satirlar]

    fig, eksen = plt.subplots(figsize=(8, max(3.6, 1.2 + 0.34 * len(satirlar))), dpi=150)
    cubuklar = eksen.barh(etiketler, degerler, color=renkler, height=0.62)
    for cubuk, deger in zip(cubuklar, degerler):
        eksen.text(cubuk.get_width() + 0.0004, cubuk.get_y() + cubuk.get_height() / 2,
                   f"{deger:.4f}".replace(".", ","), va="center", fontsize=8.5)
    eksen.set_xlabel("Q8_0'a göre ortalama KLD (küçük = orijinale daha yakın)", fontsize=9)
    eksen.set_title(baslik, fontsize=10, loc="left")
    eksen.set_xlim(0, max(degerler) * 1.18)
    eksen.tick_params(axis="both", labelsize=8.5)
    eksen.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:.3f}".replace(".", ",")))
    for kenar in ("top", "right"):
        eksen.spines[kenar].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(KLASOR, cikti))
    print(f"{cikti} yazıldı")


ciz(DOSYALAR, "Bilge-9B-Base GGUF dosyaları: Türkçe Vikipedi metninde sapma", "kld.png")
ciz(KUCUK_DOSYALAR, "4–5 GB arası dosyalar: Türkçe Vikipedi metninde sapma", "kld_kucuk.png", boyuta_gore=True)
