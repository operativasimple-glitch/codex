#!/usr/bin/env bash
# Compila los .mq5 reales con el emulador y ejecuta todas las pruebas.
set -euo pipefail
cd "$(dirname "$0")"; B=${1:-$(mktemp -d)}; mkdir -p "$B"
python3 montar.py --comprobar
python3 traducir.py ../TresNiveles_Bot.mq5 > "$B/bot.cpp"; python3 traducir.py ../TresNiveles_Indicador.mq5 > "$B/ind.cpp"; python3 traducir.py ../Noche_Indicador.mq5 > "$B/noche.cpp"; python3 traducir.py ../ICT_Indicador.mq5 > "$B/ict.cpp"; python3 traducir.py ../Oro_Indicador.mq5 > "$B/oro.cpp"; python3 traducir.py ../Judas_Indicador.mq5 > "$B/judas.cpp"; python3 traducir.py ../Apertura_Indicador.mq5 > "$B/apertura.cpp"
g++ -std=c++20 -O2 -w -I. -DBOT_CPP="\"$B/bot.cpp\"" bot_main.cpp -o "$B/bot" & p1=$!
g++ -std=c++20 -O2 -w -I. -DIND_CPP="\"$B/ind.cpp\"" ind_main.cpp -o "$B/ind" & p2=$!
g++ -std=c++20 -O2 -w -I. -DBOT_CPP="\"$B/bot.cpp\"" dos_main.cpp -o "$B/dos" & p3=$!
g++ -std=c++20 -O2 -w -I. -DNOCHE_CPP="\"$B/noche.cpp\"" noche_main.cpp -o "$B/noche" & p4=$!
g++ -std=c++20 -O2 -w -I. -DICT_CPP="\"$B/ict.cpp\"" ict_main.cpp -o "$B/ict" & p5=$!
g++ -std=c++20 -O2 -w -I. -DORO_CPP="\"$B/oro.cpp\"" oro_main.cpp -o "$B/oro" & p6=$!
g++ -std=c++20 -O2 -w -I. -DJUDAS_CPP="\"$B/judas.cpp\"" judas_main.cpp -o "$B/judas" & p7=$!
g++ -std=c++20 -O2 -w -I. -DAPERTURA_CPP="\"$B/apertura.cpp\"" apertura_main.cpp -o "$B/apertura" & p8=$!
wait $p1; wait $p2; wait $p3; wait $p4; wait $p5; wait $p6; wait $p7; wait $p8
mal=0; "$B/bot" escenarios > "$B/esc.txt" & pe=$!; "$B/dos" pruebas 0 12 > "$B/dos.txt" & pd=$!; python3 noche.py "$B/noche" > "$B/noche.txt" & pn=$!; python3 ict.py "$B/ict" > "$B/ict.txt" & pc=$!; python3 oro.py "$B/oro" > "$B/oro.txt" & po=$!; python3 judas.py "$B/judas" > "$B/judas.txt" & pj=$!; python3 apertura.py "$B/apertura" > "$B/apertura.txt" & pa=$!
CASOS="1:0 2:0 3:0 1:1 2:1 3:1"   # semilla:estrategia (0 rotura, 1 rebote)
for x in $CASOS; do ( "$B/ind" ${x/:/ } > "$B/i$x" 2> "$B/ie$x" ) & "$B/bot" senales ${x/:/ } > "$B/b$x" & done
wait $pe || mal=1; wait $pd || mal=1; wait $pn || mal=1; wait $pc || mal=1; wait $po || mal=1; wait $pj || mal=1; wait $pa || mal=1; wait || true
cat "$B/esc.txt" "$B/dos.txt" "$B/noche.txt" "$B/ict.txt" "$B/oro.txt" "$B/judas.txt" "$B/apertura.txt"
for x in $CASOS; do cat "$B/ie$x"; grep -q '^OK' "$B/ie$x" || mal=1
  if cmp -s "$B/i$x" "$B/b$x" && [ -s "$B/b$x" ]; then echo "OK     caso $x: flechas del indicador = señales del bot ($(wc -l < "$B/b$x"))"; else echo "FALLA  caso $x: indicador y bot difieren"; diff "$B/i$x" "$B/b$x" | head -5; mal=1; fi; done
exit $mal
