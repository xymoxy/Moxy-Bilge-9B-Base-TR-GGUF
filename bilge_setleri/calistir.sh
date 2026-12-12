#!/bin/bash
# BİLGEM'in dört Türkçe test setinin tamamıyla bir GGUF dosyasını ölçer.
# Kullanım: LLAMA_BIN=/yol/llama.cpp/build/bin ./calistir.sh ETIKET dosya.gguf
# Sonuç: ham/ETIKET_<gorev>.log ve ham/ETIKET_gsm.jsonl. Tablo için: python3 analiz.py
set -eu
: "${LLAMA_BIN:?LLAMA_BIN ortam değişkenini llama.cpp bin klasörüne ayarlayın}"
M=$1; F=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
cd "$(dirname "$0")"
mkdir -p ham
for d in ARC-Challenge-TR Hellaswag-TR PIQA-TR GSM8K-TR; do
  [ -d "veri/$d" ] || hf download BILGEM-AI/$d --repo-type dataset --local-dir "veri/$d" > /dev/null
done
[ -f gorevler/arc_label.bin ] || python3 hazirla.py
# ARC-TR'de 5 şıklı sorular olduğu için en az 5 paralel dizi gerekir (-np 8).
for t in arc_label piqa_label piqa_cloze hs_label hs_cloze; do
  "$LLAMA_BIN/llama-perplexity" -m "$F" -ngl 99 -c 1536 -np 8 -b 12288 -ub 1536 \
    --multiple-choice -bf gorevler/$t.bin > ham/${M}_$t.log 2>&1
  echo "$M $t $(grep -E '^[0-9]+\s+[0-9.]+$' ham/${M}_$t.log | tail -1)"
done
"$LLAMA_BIN/llama-server" -m "$F" -ngl 99 -c 16384 -np 4 --port 18090 --host 127.0.0.1 > /dev/null 2>&1 &
SP=$!
for i in $(seq 120); do curl -s 127.0.0.1:18090/health | grep -q '"ok"' && break; sleep 2; done
echo "$M $(python3 gsm.py 18090 ham/${M}_gsm.jsonl)"
kill $SP; wait $SP 2>/dev/null || true
