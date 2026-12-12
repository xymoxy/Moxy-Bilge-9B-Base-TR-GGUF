# BİLGEM'in dört Türkçe test setinin tamamını llama-perplexity --multiple-choice ikili biçimine çevirir.
# Protokoller risorc ve Asinh kartlarındaki tariflere göre seçildi (birebir istemleri yayımlanmadığı için yakın kopya):
#   arc_label  : veri kartındaki istem + "Yanıt:" → şık harfinin olasılığı (risorc, Asinh)
#   hs_cloze   : bağlam + her devam → token başına ortalama log-olasılık (risorc)
#   hs_label   : veri kartındaki istem + "Yanıt:" → harf olasılığı (Asinh)
#   piqa_cloze : "Soru: … Cevap:" + çözüm, uzunluğa göre normalize (risorc)
#   piqa_label : soru + A)/B) şıkları + "Yanıt:" → harf olasılığı (Asinh)
#   gsm        : 5 eğitim örneği, doğrudan sayısal cevap, açgözlü, 16 token (Asinh)
import json, struct, sys, os

VERI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "veri")
CIKIS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gorevler")
os.makedirs(CIKIS, exist_ok=True)


def string_bytes(text):
    encoded = text.encode("utf-8")
    return struct.pack("<I", len(encoded)) + encoded


def task_bytes(question, answers, correct_index):
    out = string_bytes(question) + struct.pack("<I", len(answers))
    for answer in answers:
        out += string_bytes(answer)
    out += struct.pack(f"<{len(answers)}i", *[1 if i == correct_index else 0 for i in range(len(answers))])
    out += struct.pack("<I", 0)  # mc2: boş
    return out


def write_tasks(name, tasks):
    bodies = [task_bytes(*t) for t in tasks]
    header_size = 4 + 4 * len(bodies)
    positions, offset = [], header_size
    for body in bodies:
        positions.append(offset)
        offset += len(body)
    with open(os.path.join(CIKIS, name + ".bin"), "wb") as f:
        f.write(struct.pack("<I", len(bodies)))
        f.write(struct.pack(f"<{len(bodies)}I", *positions))
        for body in bodies:
            f.write(body)
    print(name, len(tasks))


arc = json.load(open(os.path.join(VERI, "ARC-Challenge-TR/ARC-Challenge-TR.json")))
arc_tasks = []
for row in arc:
    choices = row["choices translated"]
    lines = [row["question translated"]]
    lines += [f"{label}) {text}" for label, text in zip(choices["label"], choices["text"])]
    lines += ["Yanıt olarak yalnızca doğru seçeneğin etiketini yazın.", "Yanıt:"]
    arc_tasks.append(("\n".join(lines), list(choices["label"]), choices["label"].index(row["answerKey"])))
write_tasks("arc_label", arc_tasks)

hs = json.load(open(os.path.join(VERI, "Hellaswag-TR/HellaSwag-TR.json")))
hs_cloze, hs_label = [], []
for row in hs:
    labels = [c["label"] for c in row["choices"]]
    gold = labels.index(row["answer"])
    hs_cloze.append((row["question"], [c["text"] for c in row["choices"]], gold))
    lines = [row["question"], "", "Bu metnin en uygun devamı hangisidir?"]
    lines += [f"{c['label']}) {c['text']}" for c in row["choices"]]
    lines += ["Yalnızca seçeneğin harfini yazın.", "Yanıt:"]
    hs_label.append(("\n".join(lines), labels, gold))
write_tasks("hs_cloze", hs_cloze)
write_tasks("hs_label", hs_label)

piqa = [json.loads(l) for l in open(os.path.join(VERI, "PIQA-TR/data/validation.jsonl")) if l.strip()]
piqa_cloze, piqa_label = [], []
for row in piqa:
    piqa_cloze.append((f"Soru: {row['goal_tr']}\nCevap:", [row["sol1_tr"], row["sol2_tr"]], int(row["label"])))
    lines = [row["goal_tr"], f"A) {row['sol1_tr']}", f"B) {row['sol2_tr']}",
             "Yanıt olarak yalnızca doğru seçeneğin etiketini yazın.", "Yanıt:"]
    piqa_label.append(("\n".join(lines), ["A", "B"], int(row["label"])))
write_tasks("piqa_cloze", piqa_cloze)
write_tasks("piqa_label", piqa_label)

train = json.load(open(os.path.join(VERI, "GSM8K-TR/train_translated.json")))["data"]
test = json.load(open(os.path.join(VERI, "GSM8K-TR/test_translated.json")))["data"]
shots = "".join(f"Soru: {r['question translated']}\nCevap: {r['gold_answer']}\n\n" for r in train[:5])
with open(os.path.join(CIKIS, "gsm.jsonl"), "w") as f:
    for i, r in enumerate(test):
        f.write(json.dumps({"i": i, "prompt": shots + f"Soru: {r['question translated']}\nCevap:",
                            "gold": r["gold_answer"]}, ensure_ascii=False) + "\n")
print("gsm", len(test))
