#!/bin/bash
# Copia el prompt del lote N al portapapeles:  bash copiar_lote.sh 3
n=$(printf '%02d' "$1"); wl-copy < "$(dirname "$0")/prompt_lote_$n.md" && echo "Prompt del lote $n copiado ($(wc -w < "$(dirname "$0")/prompt_lote_$n.md") palabras). Pegalo en DeepSeek."
