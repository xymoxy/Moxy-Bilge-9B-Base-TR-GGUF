# Herkese açık veri setlerinden sabit alt kümeler üretir (seed=1234).
# Girdi: veri_ham/ (veri_indir.py indirir). Çıktı: veri/<gorev>.jsonl  — tüm modeller aynı dosyaları kullanır.
#
# Kayıt tipleri:
#   "harf":  istem + harf seçenekleri (" A", " B", ...); tek parça log-olasılık (MMLU tarzı)
#   "devam": bağlam + seçenek devamları; toplam log-olasılık (acc) ve karakter uzunluğuna
#            bölünmüş log-olasılık (acc_norm), lm-eval ile aynı tanım
#   "uret":  few-shot istem, açgözlü üretim, sayısal cevap karşılaştırması (GSM8K)
import json, random, re, glob, os
import numpy as np, pandas as pd

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAM = f"{KOK}/veri_ham"
CIKTI = f"{KOK}/veri"
os.makedirs(CIKTI, exist_ok=True)
SEED = 1234
N_HARF, N_ARC, N_HS, N_XCOPA, N_GSM = 300, 300, 150, 300, 100


def pq(p):
    return pd.read_parquet(glob.glob(p, recursive=True)[0])


def sample_indices(n_total, n, seed=SEED):
    return sorted(random.Random(seed).sample(range(n_total), n))


def yaz(ad, kayitlar):
    with open(f"{CIKTI}/{ad}.jsonl", "w") as f:
        for k in kayitlar:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")
    print(ad, len(kayitlar))


def hs_preprocess(text):
    # lm-eval hellaswag ön işlemesi
    text = text.strip().replace(" [title]", ". ")
    text = re.sub(r"\[.*?\]", "", text)
    return text.replace("  ", " ").strip()


HARFLER = "ABCDE"

# ---------- MMLU (EN), 0-shot, harf ----------
df = pq(f"{HAM}/mmlu_en/**/test-*.parquet")
k = []
for i in sample_indices(len(df), N_HARF):
    r = df.iloc[i]
    konu = r.subject.replace("_", " ")
    secenekler = list(r.choices)
    istem = f"The following are multiple choice questions (with answers) about {konu}.\n\n{r.question.strip()}\n"
    istem += "".join(f"{HARFLER[j]}. {c}\n" for j, c in enumerate(secenekler)) + "Answer:"
    k.append(dict(id=f"mmlu_en/{i}", tip="harf", istem=istem, n=len(secenekler), dogru=int(r.answer)))
yaz("mmlu_en", k)

# ---------- TurkishMMLU, 0-shot, harf (5 seçenek), 9 dersten eşit ----------
k = []
dosyalar = sorted(glob.glob(f"{HAM}/tmmlu/test/*.json"))
tum = []
for f in dosyalar:
    ders = os.path.basename(f).replace("TurkishMMLU_", "").replace(".json", "")
    for j, r in enumerate(json.load(open(f))):
        tum.append((ders, j, r))
for i in sample_indices(len(tum), N_HARF):
    ders, j, r = tum[i]
    istem = f"Aşağıda {ders} dersi hakkında çoktan seçmeli bir soru (cevabıyla) vardır.\n\n{r['question'].strip()}\n"
    istem += "".join(f"{HARFLER[x]}. {c}\n" for x, c in enumerate(r["choices"])) + "Cevap:"
    k.append(dict(id=f"tmmlu/{ders}/{j}", tip="harf", istem=istem, n=len(r["choices"]), dogru=HARFLER.index(r["answer"])))
yaz("tmmlu_tr", k)

# ---------- Belebele (tur_Latn, eng_Latn), 0-shot, harf; aynı soru numaraları ----------
idx = sample_indices(900, N_HARF)
for dil, ad, P, Q, A in [("tr", "bele_tr", "Metin", "Soru", "Cevap"), ("en", "bele_en", "P", "Q", "Answer")]:
    df = pd.read_json(glob.glob(f"{HAM}/{ad}/**/*.jsonl", recursive=True)[0], lines=True)
    k = []
    for i in idx:
        r = df.iloc[i]
        istem = f"{P}: {r.flores_passage}\n{Q}: {r.question}\n"
        istem += "".join(f"{HARFLER[j]}: {r[f'mc_answer{j+1}']}\n" for j in range(4)) + f"{A}:"
        k.append(dict(id=f"{ad}/{i}", tip="harf", istem=istem, n=4, dogru=int(r.correct_answer_num) - 1))
    yaz(ad, k)

# ---------- ARC-Challenge (EN) ve ARC-TR (aynı soru kimlikleri), 0-shot, devam ----------
df_en = pq(f"{HAM}/arc_en/**/*.parquet")
df_tr = pq(f"{HAM}/arc_tr/**/*.parquet")
ortak = sorted(set(df_en.id) & set(df_tr.id))
secilen = [ortak[i] for i in sample_indices(len(ortak), N_ARC)]
for ad, df, S, C in [("arc_en", df_en, "Question", "Answer"), ("arc_tr", df_tr, "Soru", "Cevap")]:
    dfi = df.set_index("id")
    k = []
    for qid in secilen:
        r = dfi.loc[qid]
        etiketler = [str(x) for x in r.choices["label"]]
        metinler = [str(x) for x in r.choices["text"]]
        k.append(dict(id=f"{ad}/{qid}", tip="devam", baglam=f"{S}: {r.question.strip()}\n{C}:",
                      secenekler=[" " + t for t in metinler], dogru=etiketler.index(str(r.answerKey))))
    yaz(ad, k)

# ---------- HellaSwag (EN, TR), 0-shot, devam ----------
df = pq(f"{HAM}/hs_en/**/*.parquet")
k = []
for i in sample_indices(len(df), N_HS):
    r = df.iloc[i]
    ctx = r.ctx_a + " " + r.ctx_b.capitalize()
    k.append(dict(id=f"hs_en/{r.ind}", tip="devam", baglam=hs_preprocess(r.activity_label + ": " + ctx),
                  secenekler=[" " + hs_preprocess(e) for e in r.endings], dogru=int(r.label)))
yaz("hs_en", k)
df = pq(f"{HAM}/hs_tr/**/*.parquet")
k = []
for i in sample_indices(len(df), N_HS):
    r = df.iloc[i]
    k.append(dict(id=f"hs_tr/{i}", tip="devam", baglam=hs_preprocess(r.ctx),
                  secenekler=[" " + hs_preprocess(str(e)) for e in r.endings], dogru=int(r.label)))
yaz("hs_tr", k)

# ---------- XCOPA-tr, 0-shot, devam (lm-eval xcopa_tr bağlaçları) ----------
df = pq(f"{HAM}/xcopa_tr/**/*.parquet")
k = []
for i in sample_indices(len(df), N_XCOPA):
    r = df.iloc[i]
    baglac = {"cause": "çünkü", "effect": "bu yüzden"}[r.question]
    cv = lambda c: " " + c[0].lower() + c[1:]
    k.append(dict(id=f"xcopa_tr/{r.idx}", tip="devam", baglam=r.premise.strip()[:-1] + f" {baglac}",
                  secenekler=[cv(r.choice1), cv(r.choice2)], dogru=int(r.label)))
yaz("xcopa_tr", k)


# ---------- GSM8K (EN, TR), 5-shot, açgözlü üretim ----------
def cevap_sayi(a):
    return a.split("####")[-1].strip().replace(",", "").replace("$", "")


df = pq(f"{HAM}/gsm_en_train/**/*.parquet")
ornek_en = "".join(f"Question: {df.iloc[j].question}\nAnswer: {df.iloc[j].answer}\n\n" for j in range(5))
df = pq(f"{HAM}/gsm_en/**/test-*.parquet")
k = []
for i in sample_indices(len(df), N_GSM):
    r = df.iloc[i]
    k.append(dict(id=f"gsm_en/{i}", tip="uret", istem=ornek_en + f"Question: {r.question}\nAnswer:",
                  dogru=cevap_sayi(r.answer), dur=["Question:", "\n\n"]))
yaz("gsm_en", k)
# Türkçe çevirinin eğitim bölümü yok: test bölümünün ilk 5 sorusu örnek olarak kullanılır ve örneklemden çıkarılır.
df = pq(f"{HAM}/gsm_tr/**/*.parquet")
ornek_tr = "".join(f"Soru: {df.iloc[j].question}\nCevap: {df.iloc[j].answer}\n\n" for j in range(5))
k = []
for i in [x + 5 for x in sample_indices(len(df) - 5, N_GSM)]:
    r = df.iloc[i]
    k.append(dict(id=f"gsm_tr/{i}", tip="uret", istem=ornek_tr + f"Soru: {r.question}\nCevap:",
                  dogru=cevap_sayi(r.answer), dur=["Soru:", "\n\n"]))
yaz("gsm_tr", k)
