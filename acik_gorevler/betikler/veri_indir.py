# Açık görevlerin veri setlerini indirir (veri_ham/). Hiçbir veri bu depoda dağıtılmaz.
# Kullanım: python3 betikler/veri_indir.py
import os
from huggingface_hub import hf_hub_download, snapshot_download

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = f"{KOK}/veri_ham"
DOSYALAR = {
    "arc_tr": ("malhajar/arc-tr-v0.2", "data/test-00000-of-00001.parquet"),
    "hs_tr": ("malhajar/hellaswag_tr-v0.2", "data/validation-00000-of-00001.parquet"),
    "gsm_tr": ("malhajar/gsm8k_tr-v0.2", "data/test-00000-of-00001.parquet"),
    "xcopa_tr": ("cambridgeltl/xcopa", "tr/test-00000-of-00001.parquet"),
    "bele_tr": ("facebook/belebele", "data/tur_Latn.jsonl"),
    "bele_en": ("facebook/belebele", "data/eng_Latn.jsonl"),
    "arc_en": ("allenai/ai2_arc", "ARC-Challenge/test-00000-of-00001.parquet"),
    "hs_en": ("Rowan/hellaswag", "data/validation-00000-of-00001.parquet"),
    "gsm_en": ("openai/gsm8k", "main/test-00000-of-00001.parquet"),
    "gsm_en_train": ("openai/gsm8k", "main/train-00000-of-00001.parquet"),
    "mmlu_en": ("cais/mmlu", "all/test-00000-of-00001.parquet"),
    "mmlu_en_dev": ("cais/mmlu", "all/dev-00000-of-00001.parquet"),
}
for ad, (depo, dosya) in DOSYALAR.items():
    hf_hub_download(depo, dosya, repo_type="dataset", local_dir=f"{D}/{ad}")
    print(ad, depo, dosya)
snapshot_download("AYueksel/TurkishMMLU", repo_type="dataset", local_dir=f"{D}/tmmlu", allow_patterns=["test/*"])
print("tmmlu AYueksel/TurkishMMLU test/*")
