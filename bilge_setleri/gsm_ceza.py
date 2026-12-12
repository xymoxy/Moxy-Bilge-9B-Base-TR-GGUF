# Tekrar cezasının matematik cevaplarına etkisi: BİLGEM GSM8K-TR test setinin ilk N sorusu.
# Beş eğitim örneği çözümleriyle verilir (hesap işaretleri <<…>> çıkarılır), model çözümü kendisi yazar.
# En olası seçim, en çok 256 token; "####" sonrasındaki, yoksa son sayı okunur.
# Kullanım: python3 gsm_ceza.py <port> <tekrar_cezasi> <soru_sayisi> <cikis.jsonl>
import json, os, re, sys, concurrent.futures, urllib.request

port, penalty, count, out_path = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
VERI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "veri", "GSM8K-TR")
train = json.load(open(os.path.join(VERI, "train_translated.json")))["data"]
test = json.load(open(os.path.join(VERI, "test_translated.json")))["data"][:count]


def clean_solution(text):
    return re.sub(r"<<[^>]*>>", "", text).strip()


shots = "".join(f"Soru: {r['question translated']}\nÇözüm: {clean_solution(r['answer translated'])}\n\n" for r in train[:5])


def to_number(text):
    if text is None:
        return None
    s = text.strip().rstrip(".,")
    if re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def final_number(text):
    marked = re.search(r"####\s*(-?[\d.,]+)", text)
    if marked:
        return to_number(marked.group(1))
    numbers = re.findall(r"-?\d[\d.,]*", text)
    return to_number(numbers[-1]) if numbers else None


def ask(item):
    index, row = item
    body = json.dumps({"prompt": shots + f"Soru: {row['question translated']}\nÇözüm:", "n_predict": 256,
                       "temperature": 0, "top_k": 1, "repeat_penalty": penalty, "cache_prompt": True,
                       "stop": ["\nSoru:", "\n\n"]}).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}/completion", body, {"Content-Type": "application/json"})
    text = json.load(urllib.request.urlopen(request, timeout=900))["content"]
    predicted, gold = final_number(text), to_number(row["gold_answer"])
    return {"i": index, "out": text, "ok": predicted is not None and abs(predicted - gold) < 1e-6}


with concurrent.futures.ThreadPoolExecutor(4) as pool:
    results = sorted(pool.map(ask, enumerate(test)), key=lambda r: r["i"])
with open(out_path, "w") as f:
    for r in results:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"tekrar_cezasi={penalty} n={len(results)} dogru={100 * sum(r['ok'] for r in results) / len(results):.1f}")
