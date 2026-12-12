# Çalışan bir llama-server'a karşı görevleri puanlar; soru bazında sonuçları yazar.
#
# Log-olasılık nasıl alınıyor: llama-server istemdeki parçaların olasılığını döndürmüyor.
# Bu yüzden her seçeneğin parçaları (token) dilbilgisi kısıtıyla ("root ::= <[id]> <[id]> ...")
# tek tek "üretilmeye" zorlanır ve n_probs ile her adımın HAM (örnekleme öncesi softmax)
# log-olasılığı okunur. Bu, istemi bağlam + devam olarak tek geçişte puanlamakla matematiksel
# olarak aynı şeyi verir (aynı koşullu olasılıklar).
import argparse, json, os, re, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:18080")
ap.add_argument("--model", required=True, help="sonuç klasörü adı")
ap.add_argument("--gorevler", default="tmmlu_tr,bele_tr,arc_tr,xcopa_tr,hs_tr,gsm_tr,mmlu_en,bele_en,arc_en,hs_en,gsm_en")
ap.add_argument("--paralel", type=int, default=8)
ap.add_argument("--limit", type=int, default=0)
args = ap.parse_args()

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIKTI = f"{KOK}/ham/{args.model}"
os.makedirs(CIKTI, exist_ok=True)

# Bütün modeller için aynı, açıkça verilen çözümleme ayarları (dosyaya gömülü ayarlar yok sayılır).
ORNEKLEME = dict(temperature=0.0, top_k=1, top_p=1.0, min_p=0.0, repeat_penalty=1.0,
                 presence_penalty=0.0, frequency_penalty=0.0, dry_multiplier=0.0,
                 xtc_probability=0.0, typical_p=1.0, seed=1234, cache_prompt=True)


def post(yol, veri, deneme=3):
    for d in range(deneme):
        try:
            req = urllib.request.Request(args.url + yol, data=json.dumps(veri).encode(),
                                         headers={"Content-Type": "application/json"})
            return json.loads(urllib.request.urlopen(req, timeout=600).read())
        except Exception:
            if d == deneme - 1:
                raise
            time.sleep(2)


def tokenize(metin, ozel):
    return post("/tokenize", {"content": metin, "add_special": ozel})["tokens"]


yerel = threading.local()
sayac = iter(range(10 ** 6))
kilit = threading.Lock()


def slot_id():
    # Her iş parçacığı hep aynı sunucu yuvasını kullanır: aynı bağlamın önbelleği yeniden kullanılır.
    if not hasattr(yerel, "slot"):
        with kilit:
            yerel.slot = next(sayac) % args.paralel
    return yerel.slot


def zorla_logprob(baglam_tok, devam_tok):
    """baglam verildiğinde devam parçalarının log-olasılıklarını döndürür."""
    gramer = "root ::= " + " ".join(f"<[{t}]>" for t in devam_tok)
    r = post("/completion", {**ORNEKLEME, "prompt": baglam_tok, "n_predict": len(devam_tok),
                             "n_probs": 1, "grammar": gramer, "return_tokens": True,
                             "id_slot": slot_id()})
    if r.get("tokens") != devam_tok:
        raise RuntimeError(f"zorlanan parçalar tutmadı: {r.get('tokens')} != {devam_tok}")
    return [p["logprob"] for p in r["completion_probabilities"]]


HARF_TOK = {}


def harf_puanla(k):
    ist = tokenize(k["istem"], True)
    harfler = "ABCDE"[:k["n"]]
    ids = []
    for h in harfler:
        if h not in HARF_TOK:
            t = tokenize(" " + h, False)
            assert len(t) == 1, (h, t)
            HARF_TOK[h] = t[0]
        ids.append(HARF_TOK[h])
    r = post("/completion", {**ORNEKLEME, "prompt": ist, "n_predict": 1, "n_probs": 200, "id_slot": slot_id()})
    tops = {p["id"]: p["logprob"] for p in r["completion_probabilities"][0]["top_logprobs"]}
    lps = [tops[t] if t in tops else zorla_logprob(ist, [t])[0] for t in ids]
    tahmin = max(range(len(lps)), key=lambda i: lps[i])
    return dict(id=k["id"], lp=lps, tahmin=tahmin, acc=int(tahmin == k["dogru"]), acc_norm=int(tahmin == k["dogru"]),
                n_istem=len(ist))


def devam_puanla(k):
    bag = tokenize(k["baglam"], True)
    lps, uz = [], []
    for s in k["secenekler"]:
        dev = tokenize(s, False)
        lps.append(sum(zorla_logprob(bag, dev)))
        uz.append(len(s))  # lm-eval acc_norm: karakter uzunluğuna böl
    t_acc = max(range(len(lps)), key=lambda i: lps[i])
    t_norm = max(range(len(lps)), key=lambda i: lps[i] / uz[i])
    return dict(id=k["id"], lp=lps, tahmin=t_acc, tahmin_norm=t_norm,
                acc=int(t_acc == k["dogru"]), acc_norm=int(t_norm == k["dogru"]), n_istem=len(bag))


def sayi_normal(s):
    s = s.strip().replace("$", "").replace(",", "").rstrip(".")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):  # Türkçe binlik ayırıcı (1.000)
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def uret_puanla(k):
    ist = tokenize(k["istem"], True)
    r = post("/completion", {**ORNEKLEME, "prompt": ist, "n_predict": 320, "stop": k["dur"], "id_slot": slot_id()})
    metin = r["content"]
    altin = sayi_normal(k["dogru"])
    m = re.search(r"#### (\-?[0-9\.\,]+)", metin)
    kati = sayi_normal(m.group(1)) if m else None
    hepsi = re.findall(r"(-?[$0-9.,]{2,})|(-?[0-9]+)", metin)  # lm-eval "flexible-extract"
    esnek = None
    if hepsi:
        son = [x for x in hepsi[-1] if x][0]
        esnek = sayi_normal(son)
    return dict(id=k["id"], cikti=metin, kati=kati, esnek=esnek, altin=altin,
                acc=int(esnek is not None and altin is not None and abs(esnek - altin) < 1e-6),
                acc_strict=int(kati is not None and altin is not None and abs(kati - altin) < 1e-6),
                n_uretilen=r.get("tokens_predicted"), n_istem=len(ist))


PUANLA = {"harf": harf_puanla, "devam": devam_puanla, "uret": uret_puanla}

props = json.loads(urllib.request.urlopen(args.url + "/props").read())
json.dump({"model_path": props.get("model_path"), "n_ctx": props.get("default_generation_settings", {}).get("n_ctx"),
           "build": props.get("build_info"), "ornekleme": ORNEKLEME},
          open(f"{CIKTI}/_sunucu.json", "w"), ensure_ascii=False, indent=1)

for g in args.gorevler.split(","):
    kayitlar = [json.loads(l) for l in open(f"{KOK}/veri/{g}.jsonl")]
    if args.limit:
        kayitlar = kayitlar[:args.limit]
    yol = f"{CIKTI}/{g}.jsonl"
    bitti = set()
    if os.path.exists(yol):
        bitti = {json.loads(l)["id"] for l in open(yol)}
    kalan = [k for k in kayitlar if k["id"] not in bitti]
    if not kalan:
        print(f"[{args.model}] {g}: zaten tamam", flush=True)
        continue
    t0 = time.time()
    with open(yol, "a") as f, ThreadPoolExecutor(args.paralel) as ex:
        for s in ex.map(lambda k: PUANLA[k["tip"]](k), kalan):
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
            f.flush()
    sonuc = [json.loads(l) for l in open(yol)]
    acc = sum(s["acc"] for s in sonuc) / len(sonuc)
    print(f"[{args.model}] {g}: n={len(sonuc)} acc={acc:.3f} acc_norm={sum(s.get('acc_norm', s['acc']) for s in sonuc)/len(sonuc):.3f} "
          f"süre={time.time()-t0:.0f}s", flush=True)
