# Tam set sonuçlarını toplar: her görevde soru başına doğru/yanlış, Q8'e göre fark ve kesin McNemar p değeri.
# llama-perplexity yalnız birikimli doğruluk yazdığı için soru başına sonuç, art arda gelen satırlardaki doğru sayısı farkından çıkarılır.
import json, math, os, re, sys

HAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ham")
TASKS = [("arc_label", "ARC-TR (harf)", 1172), ("hs_cloze", "HellaSwag-TR (metin)", 1554),
         ("hs_label", "HellaSwag-TR (harf)", 1554), ("piqa_cloze", "PIQA-TR (metin)", 1838),
         ("piqa_label", "PIQA-TR (harf)", 1838), ("gsm", "GSM8K-TR (doğrudan)", 1319)]
MODELS = ["Q8", "6G", "Q4", "5G", "4G"]
COMPARED = MODELS[1:]  # Q8 referansa göre fark sütunları


def per_item(model, task):
    if task == "gsm":
        path = os.path.join(HAM, f"{model}_gsm.jsonl")
        if not os.path.exists(path):
            return None
        return [bool(json.loads(l)["ok"]) for l in open(path)]
    path = os.path.join(HAM, f"{model}_{task}.log")
    if not os.path.exists(path):
        return None
    results, previous_correct = [], 0
    for line in open(path):
        m = re.fullmatch(r"(\d+)\t([\d.]+)\n?", line)
        if not m:
            continue
        n, accuracy = int(m.group(1)), float(m.group(2))
        correct = round(accuracy * n / 100)
        results.append(correct > previous_correct)
        previous_correct = correct
    return results


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


rows = ["| Görev | Soru | " + " | ".join(MODELS) + " | " + " | ".join(f"{m} − Q8 (p)" for m in COMPARED) + " |", "|---|---:|" + "---:|" * len(MODELS) + "---|" * len(COMPARED)]
averages = {m: [] for m in MODELS}
for task, label, expected in TASKS:
    data = {m: per_item(m, task) for m in MODELS}
    cells = []
    for m in MODELS:
        d = data[m]
        if d is None or len(d) != expected:
            cells.append("eksik" if d is None else f"{len(d)}/{expected}")
        else:
            cells.append(f"{100 * sum(d) / len(d):.2f}")
            averages[m].append((task, 100 * sum(d) / len(d)))
    diffs = []
    for m in COMPARED:
        a, ref = data[m], data["Q8"]
        if a is None or ref is None or len(a) != expected or len(ref) != expected:
            diffs.append("—")
            continue
        lost = sum(r and not x for r, x in zip(ref, a))
        gained = sum(x and not r for r, x in zip(ref, a))
        diffs.append(f"{100 * (sum(a) - sum(ref)) / expected:+.2f} (p={mcnemar_exact(lost, gained):.2f})")
    rows.append(f"| {label} | {expected} | " + " | ".join(cells) + " | " + " | ".join(diffs) + " |")

print("\n".join(rows))
# Dört görevlik ortalamalar: risorc tarifi (ARC harf, HS metin, PIQA metin, GSM) ve Asinh tarifi (ARC, HS, PIQA harf, GSM doğrudan).
for name, keys in [("risorc tarzı ort. (ARC harf, HS metin, PIQA metin, GSM)", ["arc_label", "hs_cloze", "piqa_cloze", "gsm"]),
                   ("Asinh tarzı ort. (ARC, HS, PIQA harf, GSM doğrudan)", ["arc_label", "hs_label", "piqa_label", "gsm"])]:
    line = []
    for m in MODELS:
        got = dict(averages[m])
        line.append(f"{m} {sum(got[k] for k in keys) / 4:.2f}" if all(k in got for k in keys) else f"{m} eksik")
    print(f"\n{name}: " + " · ".join(line))
