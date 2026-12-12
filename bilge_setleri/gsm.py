# GSM8K-TR doğrudan cevap (Asinh tarifi): açgözlü, 16 token, tekrar cezası yok; ilk sayı okunur.
# Kullanım: python3 gsm.py <port> <cikis.jsonl>
import json, re, sys, os, concurrent.futures, urllib.request

port, out_path = sys.argv[1], sys.argv[2]
tasks = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gorevler/gsm.jsonl"))]


def normalize_number(text):
    # Türkçe ve İngilizce biçimler: "1.234" binlik, "1,5" ondalık, "1,234" binlik olabilir.
    match = re.search(r"-?\d[\d.,]*", text)
    if not match:
        return None
    s = match.group(0).rstrip(".,")
    if re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", ".")
    try:
        value = float(s)
    except ValueError:
        return None
    return value


def ask(task):
    body = json.dumps({"prompt": task["prompt"], "n_predict": 16, "temperature": 0, "top_k": 1,
                       "repeat_penalty": 1.0, "cache_prompt": True, "stop": ["\n"]}).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}/completion", body, {"Content-Type": "application/json"})
    text = json.load(urllib.request.urlopen(request, timeout=600))["content"]
    predicted = normalize_number(text)
    gold = normalize_number(task["gold"])
    return {"i": task["i"], "out": text, "ok": predicted is not None and abs(predicted - gold) < 1e-6}


with concurrent.futures.ThreadPoolExecutor(4) as pool, open(out_path, "w") as f:
    results = sorted(pool.map(ask, tasks), key=lambda r: r["i"])
    for r in results:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"gsm n={len(results)} acc={100*sum(r['ok'] for r in results)/len(results):.2f}")
