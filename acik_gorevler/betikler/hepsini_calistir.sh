#!/bin/bash
# modeller.tsv'deki dosyaları sırayla ölçer: (gerekirse indir) -> llama-server aç -> değerlendir -> kapat -> indirileni sil.
# Aynı anda tek model çalışır.
# Gerekli: LLAMA_SERVER ortam değişkeni (Bilge desteği olan llama.cpp derlemesindeki llama-server yolu),
#          python3 ve huggingface_hub. "yerel" satırlarında üçüncü sütun dosya yoludur.
set -u
KOK=$(cd "$(dirname "$0")/.." && pwd)
cd "$KOK"
: "${LLAMA_SERVER:?LLAMA_SERVER ortam değişkenini llama-server yoluna ayarlayın}"
IND=$KOK/indirilen
LOG=$KOK/ilerleme.log
mkdir -p "$IND"
not() { echo "$(date '+%H:%M') $*" | tee -a "$LOG"; }
while IFS=$'\t' read -r AD KAYNAK DOSYA; do
  [ -z "$AD" ] && continue
  if [ -f "ham/$AD/_tamam" ]; then not "$AD zaten tamam"; continue; fi
  if [ "$KAYNAK" = "yerel" ]; then
    YOL=$DOSYA
  else
    YOL=$IND/$DOSYA
    if [ ! -f "$YOL" ]; then
      not "$AD indiriliyor ($KAYNAK/$DOSYA)"
      python3 -c "import sys; from huggingface_hub import hf_hub_download as d; d(sys.argv[1], sys.argv[2], local_dir=sys.argv[3])" "$KAYNAK" "$DOSYA" "$IND" >/dev/null 2>>"$LOG" || { not "HATA: $AD indirilemedi"; continue; }
    fi
  fi
  shasum -a 256 "$YOL" | awk '{print $1}' > "sha_$AD.txt"
  not "$AD sunucu açılıyor"
  "$LLAMA_SERVER" -m "$YOL" -ngl 99 -c 12288 -np 8 --port 18080 --host 127.0.0.1 > "sunucu_$AD.log" 2>&1 &
  SPID=$!
  for i in $(seq 120); do curl -s 127.0.0.1:18080/health | grep -q '"ok"' && break; sleep 2; done
  python3 betikler/degerlendir.py --model "$AD" 2>&1 | tee -a "$LOG"
  RC=${PIPESTATUS[0]}
  kill $SPID; wait $SPID 2>/dev/null
  if [ "$RC" -eq 0 ]; then touch "ham/$AD/_tamam"; not "$AD bitti"; else not "HATA: $AD değerlendirme hatası (rc=$RC)"; fi
  if [ "$KAYNAK" != "yerel" ]; then rm -f "$YOL"; not "$AD dosyası silindi"; fi
done < modeller.tsv
not "HEPSİ BİTTİ"
