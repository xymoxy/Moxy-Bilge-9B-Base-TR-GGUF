# Kalibrasyon (imatrix) ve test (KLD) metinlerini Türkçe Vikipedi API'sinden indirir: metin/calib.txt, metin/eval.txt.
# Vikipedi sayfaları zamanla değişir; sonuçlarımızda kullanılan dosyaların SHA-256 değerleri ana README'dedir.
# Kullanım: python3 metin_indir.py
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "metin")

CALIBRATION_TITLES = ["Osmanlı İmparatorluğu", "Fotosentez", "Yapay zekâ", "Türk mutfağı", "Mustafa Kemal Atatürk",
                      "Kuantum mekaniği", "İstanbul", "Futbol", "Ekonomi", "Türk edebiyatı", "İnternet", "Deprem",
                      "Matematik", "Anadolu", "Hukuk"]
EVAL_TITLES = ["Karadeniz", "Mimar Sinan", "Elektrik", "Nazım Hikmet", "Kapadokya", "Bilgisayar",
               "İklim değişikliği", "Ankara"]


def article_text(title):
    query = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1,
                                    "titles": title, "format": "json", "formatversion": 2})
    request = urllib.request.Request("https://tr.wikipedia.org/w/api.php?" + query,
                                     headers={"User-Agent": "bilge-gguf-olcum/1.0"})
    for attempt in range(6):
        try:
            page = json.load(urllib.request.urlopen(request))["query"]["pages"][0]
            break
        except urllib.error.HTTPError as error:
            # Yalnızca istek sınırı (429) beklenip yeniden denenir.
            if error.code != 429:
                raise
            time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError(f"Vikipedi isteği başarısız: {title}")
    time.sleep(2)
    return page.get("extract", "")


os.makedirs(KLASOR, exist_ok=True)
for name, titles in [("calib", CALIBRATION_TITLES), ("eval", EVAL_TITLES)]:
    with open(os.path.join(KLASOR, f"{name}.txt"), "w") as output:
        for title in titles:
            output.write(article_text(title) + "\n\n")
