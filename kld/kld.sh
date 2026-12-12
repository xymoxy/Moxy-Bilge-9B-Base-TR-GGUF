#!/bin/bash
# Q8_0 referansa göre KLD ölçer (metin/eval.txt'nin ilk 40 × 512 token'ı). Sonuçlar: sonuclar/
# Kullanım: LLAMA_BIN=/yol/llama.cpp/build/bin ./kld.sh referans-Q8_0.gguf dosya1.gguf [dosya2.gguf ...]
set -eu
: "${LLAMA_BIN:?LLAMA_BIN ortam değişkenini llama.cpp bin klasörüne ayarlayın}"
abs() { echo "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; }
REF=$(abs "$1"); shift
DOSYALAR=(); for f in "$@"; do DOSYALAR+=("$(abs "$f")"); done
cd "$(dirname "$0")"
mkdir -p sonuclar
[ -f sonuclar/q8-logits.bin ] || "$LLAMA_BIN/llama-perplexity" -m "$REF" -f metin/eval.txt -c 512 -ngl 99 --chunks 40 \
  --kl-divergence-base sonuclar/q8-logits.bin > sonuclar/referans.log 2>&1
for F in "${DOSYALAR[@]}"; do
  AD=$(basename "$F" .gguf)
  "$LLAMA_BIN/llama-perplexity" -m "$F" -c 512 -ngl 99 --chunks 40 --kl-divergence-base sonuclar/q8-logits.bin \
    --kl-divergence > "sonuclar/$AD.kld" 2>&1
  echo "$AD $(grep -E '^Mean    KLD' "sonuclar/$AD.kld" | awk '{print "KLD", $3}') $(grep -E '^Same top p' "sonuclar/$AD.kld" | awk '{print "aynı-ilk", $4, "%"}')"
done
