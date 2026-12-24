#!/usr/bin/env bash
# Compila los .mq5 reales con el emulador y ejecuta todas las pruebas.
set -euo pipefail
cd "$(dirname "$0")"; B=${1:-$(mktemp -d)}; mkdir -p "$B"
python3 montar.py --comprobar
python3 traducir.py ../TresNiveles_Bot.mq5 > "$B/bot.cpp"; python3 traducir.py ../TresNiveles_Indicador.mq5 > "$B/ind.cpp"
g++ -std=c++20 -O2 -w -I. -DBOT_CPP="\"$B/bot.cpp\"" bot_main.cpp -o "$B/bot" & p1=$!
g++ -std=c++20 -O2 -w -I. -DIND_CPP="\"$B/ind.cpp\"" ind_main.cpp -o "$B/ind" & p2=$!
wait $p1; wait $p2
mal=0; "$B/bot" escenarios > "$B/esc.txt" & pe=$!
for s in 1 2 3; do ( "$B/ind" $s > "$B/i$s" 2> "$B/ie$s" ) & "$B/bot" senales $s > "$B/b$s" & done
wait $pe || mal=1; wait || true
cat "$B/esc.txt"
for s in 1 2 3; do cat "$B/ie$s"; grep -q '^OK' "$B/ie$s" || mal=1
  if cmp -s "$B/i$s" "$B/b$s" && [ -s "$B/b$s" ]; then echo "OK     semilla $s: flechas del indicador = señales del bot ($(wc -l < "$B/b$s"))"; else echo "FALLA  semilla $s: indicador y bot difieren"; diff "$B/i$s" "$B/b$s" | head -5; mal=1; fi; done
exit $mal
