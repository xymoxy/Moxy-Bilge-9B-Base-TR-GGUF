# Soru bazındaki ham sonuçlardan tabloları ve istatistikleri üretir.
# - Her görev için ana ölçüt: harf görevleri acc, ARC/HellaSwag acc_norm, XCOPA acc, GSM8K esnek eşleşme.
# - Base ile eşleştirilmiş karşılaştırma: fark, %95 eşleştirilmiş bootstrap güven aralığı, kesin McNemar p.
# - Ortalamalar (TR, EN, genel): görev skorlarının eşit ağırlıklı ortalaması; GA ve p, her görevde
#   soruları (model ve base için aynı indekslerle) yeniden örnekleyen bootstrap ile.
import json, os, sys
import numpy as np
from math import comb


def mcnemar_kesin(k, n):
    # İki yönlü kesin binom testi (p=0,5): McNemar'ın kesin hali.
    if n == 0:
        return 1.0
    kuyruk = sum(comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * kuyruk)

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAM = f"{KOK}/ham"
B = 10000
rng = np.random.default_rng(1234)

TR = ["tmmlu_tr", "arc_tr", "hs_tr", "gsm_tr", "bele_tr", "xcopa_tr"]
EN = ["mmlu_en", "arc_en", "hs_en", "gsm_en", "bele_en"]
AD = {"tmmlu_tr": "TurkishMMLU", "arc_tr": "ARC-TR", "hs_tr": "HellaSwag-TR", "gsm_tr": "GSM8K-TR",
      "bele_tr": "Belebele-TR", "xcopa_tr": "XCOPA-TR", "mmlu_en": "MMLU", "arc_en": "ARC-C",
      "hs_en": "HellaSwag", "gsm_en": "GSM8K", "bele_en": "Belebele-EN"}
ANA = {g: ("acc_norm" if g.startswith(("arc", "hs")) else "acc") for g in TR + EN}

modeller = [l.split("\t")[0] for l in open(f"{KOK}/modeller.tsv") if l.strip()]
modeller = [m for m in modeller if os.path.exists(f"{HAM}/{m}/_tamam") or "--yarim" in sys.argv and os.path.isdir(f"{HAM}/{m}")]
BASE = "Q8_0_referans"


def yukle(m, g):
    yol = f"{HAM}/{m}/{g}.jsonl"
    if not os.path.exists(yol):
        return None
    return {json.loads(l)["id"]: json.loads(l) for l in open(yol)}


veri = {m: {g: yukle(m, g) for g in TR + EN} for m in modeller}
ids = {g: sorted(veri[BASE][g].keys()) for g in TR + EN}


def vektor(m, g, olcut=None):
    olcut = olcut or ANA[g]
    d = veri[m][g]
    if d is None or len(d) < len(ids[g]):
        return None
    return np.array([d[i].get(olcut, d[i]["acc"]) for i in ids[g]], dtype=float)


# Her görev için ortak bootstrap indeksleri (tüm modellerde aynı)
BI = {g: rng.integers(0, len(ids[g]), size=(B, len(ids[g]))) for g in TR + EN}


def isaret(p):
    return "**" if p < 0.01 else ("*" if p < 0.05 else "")


sonuc = {}
for m in modeller:
    sonuc[m] = {}
    for g in TR + EN:
        v, b = vektor(m, g), vektor(BASE, g)
        if v is None:
            continue
        r = dict(skor=v.mean(), n=len(v))
        if m != BASE:
            fark = v - b
            bs = fark[BI[g]].mean(axis=1)
            n01, n10 = int(((b == 1) & (v == 0)).sum()), int(((b == 0) & (v == 1)).sum())
            p = mcnemar_kesin(n10, n01 + n10)
            # base ile aynı tahmin oranı (çoktan seçmeli) / aynı sayısal cevap (GSM)
            if g.startswith("gsm"):
                ayni = np.mean([veri[m][g][i]["esnek"] == veri[BASE][g][i]["esnek"] for i in ids[g]])
            else:
                anahtar = "tahmin_norm" if ANA[g] == "acc_norm" else "tahmin"
                ayni = np.mean([veri[m][g][i][anahtar] == veri[BASE][g][i][anahtar] for i in ids[g]])
            r.update(fark=fark.mean(), ga=(np.percentile(bs, 2.5), np.percentile(bs, 97.5)), p=p,
                     kaybedilen=n01, kazanilan=n10, ayni=ayni)
        sonuc[m][g] = r


def ortalama_boot(m, gorevler):
    vs = [vektor(m, g) for g in gorevler]
    bs_ = [vektor(BASE, g) for g in gorevler]
    if any(v is None for v in vs):
        return None
    skor = np.mean([v.mean() for v in vs])
    if m == BASE:
        dag = np.mean([v[BI[g]].mean(axis=1) for v, g in zip(vs, gorevler)], axis=0)
        return dict(skor=skor, ga_skor=(np.percentile(dag, 2.5), np.percentile(dag, 97.5)))
    fark_dag = np.mean([(v - b)[BI[g]].mean(axis=1) for v, b, g in zip(vs, bs_, gorevler)], axis=0)
    fark = skor - np.mean([b.mean() for b in bs_])
    p = min(1.0, 2 * min((fark_dag <= 0).mean(), (fark_dag >= 0).mean()))
    return dict(skor=skor, fark=fark, ga=(np.percentile(fark_dag, 2.5), np.percentile(fark_dag, 97.5)), p=max(p, 1 / B))


ort = {m: {k: ortalama_boot(m, gs) for k, gs in [("TR", TR), ("EN", EN), ("Genel", TR + EN)]} for m in modeller}

# ---------- Markdown çıktıları ----------
L = []
pct = lambda x: f"{100*x:.1f}"
sgn = lambda x: f"{100*x:+.1f}"

L.append("### Ana tablo (skor %, parantez içinde base'e göre fark, puan)\n")
bas = "| Model | " + " | ".join(AD[g] for g in TR) + " | **TR ort.** | " + " | ".join(AD[g] for g in EN) + " | **EN ort.** | **Genel** |"
L.append(bas)
L.append("|" + "---|" * (len(TR) + len(EN) + 4))
for m in modeller:
    hucre = [m]
    for grup, gorevler in [("TR", TR), ("EN", EN)]:
        for g in gorevler:
            r = sonuc[m].get(g)
            if r is None:
                hucre.append("–"); continue
            hucre.append(pct(r["skor"]) if m == BASE else f"{pct(r['skor'])} ({sgn(r['fark'])}{isaret(r['p'])})")
        o = ort[m][grup]
        hucre.append("–" if o is None else (f"**{pct(o['skor'])}**" if m == BASE else f"**{pct(o['skor'])}** ({sgn(o['fark'])}{isaret(o['p'])})"))
    o = ort[m]["Genel"]
    hucre.append("–" if o is None else (f"**{pct(o['skor'])}**" if m == BASE else f"**{pct(o['skor'])}** ({sgn(o['fark'])}{isaret(o['p'])})"))
    L.append("| " + " | ".join(hucre) + " |")
L.append("\n`*` p<0,05, `**` p<0,01 (görevlerde kesin McNemar, ortalamalarda eşleştirilmiş bootstrap). Çoklu karşılaştırma düzeltmesi yapılmadı.\n")

L.append("### Ortalamalarda base'e göre fark ve %95 güven aralığı (puan)\n")
L.append("| Model | TR ort. farkı [GA] | EN ort. farkı [GA] | Genel fark [GA] |")
L.append("|---|---|---|---|")
for m in modeller:
    if m == BASE:
        o = ort[m]
        L.append(f"| {m} (base) | {pct(o['TR']['skor'])} [{pct(o['TR']['ga_skor'][0])}, {pct(o['TR']['ga_skor'][1])}] | "
                 f"{pct(o['EN']['skor'])} [{pct(o['EN']['ga_skor'][0])}, {pct(o['EN']['ga_skor'][1])}] | "
                 f"{pct(o['Genel']['skor'])} [{pct(o['Genel']['ga_skor'][0])}, {pct(o['Genel']['ga_skor'][1])}] |")
        continue
    h = [m]
    for k in ["TR", "EN", "Genel"]:
        o = ort[m][k]
        h.append("–" if o is None else f"{sgn(o['fark'])} [{sgn(o['ga'][0])}, {sgn(o['ga'][1])}] p={o['p']:.3f}")
    L.append("| " + " | ".join(h) + " |")

L.append("\n### Görev bazında ayrıntı (base'e göre)\n")
L.append("| Model | Görev | Skor | Fark | %95 GA | McNemar p | Base doğru→yanlış | Base yanlış→doğru | Base ile aynı cevap |")
L.append("|---|---|---|---|---|---|---|---|---|")
for m in modeller:
    if m == BASE:
        continue
    for g in TR + EN:
        r = sonuc[m].get(g)
        if r is None:
            continue
        L.append(f"| {m} | {AD[g]} | {pct(r['skor'])} | {sgn(r['fark'])} | [{sgn(r['ga'][0])}, {sgn(r['ga'][1])}] | {r['p']:.3f} | "
                 f"{r['kaybedilen']} | {r['kazanilan']} | {pct(r['ayni'])} |")

L.append("\n### İkincil ölçütler (acc ve acc_norm birlikte; GSM8K için katı `####` eşleşmesi)\n")
L.append("| Model | " + " | ".join(f"{AD[g]} acc / norm" for g in ["arc_tr", "hs_tr", "xcopa_tr", "arc_en", "hs_en"]) + " | GSM8K-TR katı | GSM8K katı |")
L.append("|---|" + "---|" * 7)
for m in modeller:
    h = [m]
    for g in ["arc_tr", "hs_tr", "xcopa_tr", "arc_en", "hs_en"]:
        a, n = vektor(m, g, "acc"), vektor(m, g, "acc_norm")
        h.append("–" if a is None else f"{pct(a.mean())} / {pct(n.mean())}")
    for g in ["gsm_tr", "gsm_en"]:
        a = vektor(m, g, "acc_strict")
        h.append("–" if a is None else pct(a.mean()))
    L.append("| " + " | ".join(h) + " |")

# Ortalama base ile aynı cevap oranı (kararlılık)
L.append("\n### Base ile aynı cevabı verme oranı (tüm görevlerin ortalaması, %)\n")
L.append("| Model | TR | EN | Genel |")
L.append("|---|---|---|---|")
for m in modeller:
    if m == BASE:
        continue
    f = lambda gs: np.mean([sonuc[m][g]["ayni"] for g in gs if g in sonuc[m]]) if all(g in sonuc[m] for g in gs) else None
    h = [m] + ["–" if f(gs) is None else pct(f(gs)) for gs in [TR, EN, TR + EN]]
    L.append("| " + " | ".join(h) + " |")

open(f"{KOK}/tablolar.md", "w").write("\n".join(L) + "\n")
json.dump({m: {g: {k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()} for g, r in sonuc[m].items()} for m in modeller},
          open(f"{KOK}/ozet.json", "w"), indent=1, default=float)
print("\n".join(L))

# ---------- Seçenek dağılımı sapması (KL) ----------
# Her çoktan seçmeli soruda seçeneklerin log-olasılıkları softmax ile dağılıma çevrilir;
# KL(base || model) ortalaması alınır. Doğruluktan çok daha hassas bir "base'e sadakat" ölçüsüdür.
MC_TR = [g for g in TR if not g.startswith("gsm")]
MC_EN = [g for g in EN if not g.startswith("gsm")]


def kl_vektor(m, g):
    d, b = veri[m][g], veri[BASE][g]
    if d is None or len(d) < len(ids[g]):
        return None
    out = []
    for i in ids[g]:
        p = np.array(b[i]["lp"]); q = np.array(d[i]["lp"])
        p = np.exp(p - p.max()); p /= p.sum()
        q = np.exp(q - q.max()); q /= q.sum()
        out.append(float(np.sum(p * (np.log(p + 1e-12) - np.log(q + 1e-12)))))
    return np.array(out)


L2 = ["\n### Seçenek dağılımının base'den sapması: ortalama KL(base‖model) ×1000, küçük = base'e daha yakın\n",
      "| Model | " + " | ".join(AD[g] for g in MC_TR + MC_EN) + " | TR ort. [%95 GA] | EN ort. [%95 GA] |",
      "|---|" + "---|" * (len(MC_TR) + len(MC_EN) + 2)]
for m in modeller:
    if m == BASE:
        continue
    kv = {g: kl_vektor(m, g) for g in MC_TR + MC_EN}
    if any(v is None for v in kv.values()):
        continue
    h = [m] + [f"{1000*kv[g].mean():.1f}" for g in MC_TR + MC_EN]
    for gs in [MC_TR, MC_EN]:
        dag = np.mean([kv[g][BI[g]].mean(axis=1) for g in gs], axis=0) * 1000
        h.append(f"{np.mean([kv[g].mean() for g in gs])*1000:.1f} [{np.percentile(dag,2.5):.1f}, {np.percentile(dag,97.5):.1f}]")
    L2.append("| " + " | ".join(h) + " |")
open(f"{KOK}/tablolar.md", "a").write("\n".join(L2) + "\n")
print("\n".join(L2))

# ---------- Benzer boyuttaki dosyaların birbirleriyle eşleştirilmiş karşılaştırması ----------
# Boyutlar (GB): Moxy_6G 6.07, risorc_Dyn_Q4_K 6.07; Moxy_Q4 5.51, Q4_K_M'ler 5.53-5.67, IQ4_XS 5.00, Q4_0 5.25;
# Moxy_5G 5.00, Moxy_4G 4.25, Pinn_IQ3_M 4.25
CIFTLER = [("Moxy_6G", "risorc_Dyn_Q4_K"), ("Moxy_Q4", "Yimila_Q4_K_M"), ("Moxy_Q4", "SBC_Q4_K_M"),
           ("Moxy_Q4", "Yimila_IQ4_XS"), ("Moxy_Q4", "BEG19_Q4_K_M"), ("Moxy_Q4", "risorc_Q4_0"),
           ("Moxy_Q4", "rabitrabi_uyumlu_Q4_K_M"), ("Moxy_6G", "Moxy_Q4"),
           ("Moxy_5G", "Yimila_IQ4_XS"), ("Moxy_4G", "Pinn_IQ3_M"), ("Moxy_Q4", "Moxy_5G"), ("Moxy_5G", "Moxy_4G")]
L3 = ["\n### Benzer boyuttaki dosyalar: A − B (eşleştirilmiş bootstrap, %95 GA)\n",
      "KL farkı negatifse A base'e daha yakın. Doğruluk farkı pozitifse A daha iyi.\n",
      "| A | B | KL TR farkı ×1000 | KL EN farkı ×1000 | Genel doğruluk farkı (puan) |", "|---|---|---|---|---|"]
for a, b in CIFTLER:
    if a not in modeller or b not in modeller:
        continue
    h = [a, b]
    for gs in [MC_TR, MC_EN]:
        ka = {g: kl_vektor(a, g) for g in gs}; kb = {g: kl_vektor(b, g) for g in gs}
        dag = np.mean([(ka[g] - kb[g])[BI[g]].mean(axis=1) for g in gs], axis=0) * 1000
        f = np.mean([(ka[g] - kb[g]).mean() for g in gs]) * 1000
        h.append(f"{f:+.1f} [{np.percentile(dag,2.5):+.1f}, {np.percentile(dag,97.5):+.1f}]")
    gs = TR + EN
    dag = np.mean([(vektor(a, g) - vektor(b, g))[BI[g]].mean(axis=1) for g in gs], axis=0) * 100
    f = np.mean([(vektor(a, g) - vektor(b, g)).mean() for g in gs]) * 100
    h.append(f"{f:+.1f} [{np.percentile(dag,2.5):+.1f}, {np.percentile(dag,97.5):+.1f}]")
    L3.append("| " + " | ".join(h) + " |")
open(f"{KOK}/tablolar.md", "a").write("\n".join(L3) + "\n")
print("\n".join(L3))
