//+------------------------------------------------------------------+
//| TresNiveles_Bot.mq5                                              |
//| Nasdaq: rotura de la banda de ruido de Nueva York + sistema      |
//| diario. Oro: sistema diario. Control de riesgo para prop firm:   |
//| pérdida diaria y máxima, objetivo, noticias y cierres. Sin       |
//| martingala, sin grid, siempre con stop.                          |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "4.11"
#property description "Ponlo en dos gráficos: Nasdaq y oro. Reglas de prop firm. Prueba siempre en demo antes."

#include <Trade\Trade.mqh>

enum ENUM_CUENTA
  {
   FTMO_2STEP_FASE1,     // FTMO 2-Step - Fase 1 (objetivo 10%, diaria 5%, total 10%)
   FTMO_2STEP_FASE2,     // FTMO 2-Step - Fase 2 (objetivo 5%, diaria 5%, total 10%)
   FTMO_2STEP_FONDEADA,  // FTMO 2-Step - Fondeada (sin objetivo, cierra antes de noticias)
   FTMO_1STEP,           // FTMO 1-Step (objetivo 10%, diaria 3%, total 10% móvil)
   PERSONALIZADA,        // Otra firma: usar los valores de "Personalizada"
   FTMO_1STEP_FONDEADA,  // FTMO 1-Step - Fondeada (sin objetivo, diaria 3%, total 10% móvil)
   FTMO_INSTANT,         // FTMO Instant (sin objetivo, diaria 3%, total 10% móvil al momento)
   E8_PRO,               // E8 Pro - Examen (objetivo 8%, diaria 2,5%, total 8%)
   E8_PRO_FONDEADA,      // E8 Pro - Fondeada (tras el primer cobro no puede bajar del balance inicial)
   THE5ERS_FASE1,        // The5ers Winter Plan - Fase 1 (objetivo 10%, diaria 3%, total 10%)
   THE5ERS_FASE2,        // The5ers Winter Plan - Fase 2 (objetivo 5%, diaria 3%, total 10%)
   THE5ERS_PRO,          // The5ers Winter Plan - Pro, ya fondeada (diaria 3%, total 10%)
   E8_PRO_6,             // E8 Pro de 6% - Examen (objetivo 6%, diaria 2,5%, total 6%)
   E8_PRO_6_FONDEADA,    // E8 Pro de 6% - Fondeada (tras el primer cobro no puede bajar del balance inicial)
   BRIGHT_GRATIS,        // BrightFunded gratis de 1.000 - Examen (objetivo 10%, diaria 3%, total 6% móvil)
   BRIGHT_GRATIS_FONDEADA// BrightFunded gratis de 1.000 - Fondeada (diaria 3%, total 6% móvil)
  };

input group "=== Prop firm ==="
input ENUM_CUENTA InpCuenta          = E8_PRO_6; // Tipo de cuenta
input double      InpBalanceInicial  = 0;     // Balance inicial (0 = detectarlo del historial)
input double      InpCobrar          = 1.1;   // E8 fondeada: al ganar este %, cerrar todo y esperar a que cobres (0 = no parar)
input bool        InpNoche           = true;  // Añadir las compras de noche (Nasdaq y oro; se cierran antes de abrir Nueva York)
input bool        InpDiario          = false; // Añadir el sistema diario (Nasdaq y oro; mantiene posiciones varios días)
input group "=== Personalizada (solo si la eliges arriba) ==="
input double      InpObjetivo        = 8.0;   // Objetivo de beneficio % (0 = sin objetivo)
input double      InpPerdidaDiaria   = 5.0;   // Pérdida diaria máxima de la firma %
input double      InpPerdidaTotal    = 10.0;  // Pérdida total máxima de la firma %
input bool        InpTotalMovil      = false; // La pérdida total sube con el balance (trailing)
input int         InpDiasMinimos     = 3;     // Días mínimos de operativa
input int         InpHoraReinicio    = 0;     // Hora del servidor en que se reinicia el día
input double      InpTopeDia         = 0;     // Parar el día al ganar este % (0 = no). También vale en el examen de E8
input bool        InpCerrarNoticias  = false; // Cerrar posiciones antes de noticias
input group "=== Frenos propios (saltan antes que los de la firma) ==="
input double      InpRiesgo          = 0;     // Riesgo por operación, % del balance inicial (0 = el recomendado para la cuenta)
input bool        InpAgresiva        = true;  // Solo el examen gratis de BrightFunded: ir rápido, 2,5% por operación (false = 1,5%)
input double      InpFrenoDiario     = 0;     // Parar el día al perder este % (0 = el recomendado)
input double      InpFrenoTotal      = 8.0;   // Parar del todo al perder este %
input int         InpMaxOpsDia       = 3;     // Máximo de operaciones al día
input int         InpMaxPerdidasDia  = 2;     // Parar el día tras estas pérdidas
input bool        InpCerrarTodo      = true;  // Si salta un freno, cerrar TODA la cuenta
input bool        InpBorrarBloqueo   = false; // Borrar un bloqueo permanente anterior
input group "=== Noticias (calendario de MT5; no funciona en el probador) ==="
input int         InpMinNoticias     = 5;     // Minutos sin entrar antes y después (0 = no filtrar)
input string      InpMonedas         = "";    // Monedas (vacío = automático), p. ej. USD,EUR
input group "=== Ejecución ==="
input ENUM_TIMEFRAMES InpMarco       = PERIOD_M5; // Marco temporal de la señal
input int         InpHoraCierre      = 22;    // Hora de cierre diario (servidor)
input int         InpMinutoCierre    = 45;    // Minuto de cierre diario
input int         InpMinutoNoche     = 25;    // Minuto de salida de las compras de noche (en la hora de InpHoraNY)
input double      InpBreakEven       = 1.0;   // Solo rebote: stop a la entrada al ganar X veces el riesgo (0 = no)
input double      InpMaxSpread       = 10.0;  // Spread máximo, % de la distancia al stop
input double      InpComisionLote    = 0;     // Comisión ida y vuelta por lote (moneda de la cuenta)
input int         InpDesviacion      = 30;    // Deslizamiento máximo (puntos)
input long        InpMagico          = 330011;// Número mágico (el diario y la noche usan los dos siguientes)

//+------------------------------------------------------------------+
//| >>> MOTOR DE NIVELES (bloque idéntico en el bot y el indicador)  |
//+------------------------------------------------------------------+
enum ENUM_ESTRATEGIA
  {
   ROTURA,               // Rotura: a favor del precio cuando sale de la banda de ruido
   REBOTE                // Rebote: en contra, en L1, L2 y L3 (la primera versión)
  };

input group "=== Estrategia ==="
input ENUM_ESTRATEGIA InpEstrategia = ROTURA; // Qué señales dar
input group "=== Rotura ==="
input int    InpHoraNY     = 16;    // Hora del servidor de la vela H1 en que abre Nueva York (FTMO: 16)
input int    InpDiasRuido  = 14;    // Días para medir la banda de ruido
input double InpMultRuido  = 1.0;   // Ancho de la banda (en ruido medio)
input double InpMinSLRot   = 0.35;  // Stop mínimo (en sigmas)
input double InpMaxSLRot   = 1.0;   // Stop máximo (en sigmas)
input group "=== Niveles ==="
input int    InpDiasSigma  = 20;    // Días para medir la volatilidad (sigma)
input double InpMultSigma  = 1.0;   // Distancia de L1 y L2 a la apertura (en sigmas)
input double InpMediaZona  = 0.04;  // Semiancho de cada zona (en sigmas)
input group "=== Sesgo direccional ==="
input bool   InpUsarSesgo  = true;  // Operar solo a favor del sesgo del nivel
input int    InpEmaD1      = 20;    // EMA de tendencia en D1
input int    InpEmaH1      = 100;   // EMA de tendencia en H1
input group "=== Rebote ==="
input bool   InpOperarL1   = true;  // Dar señales en L1 (apertura + sigma)
input bool   InpOperarL2   = true;  // Dar señales en L2 (apertura - sigma)
input bool   InpOperarL3   = true;  // Dar señales en L3 (apertura, valor justo)
input int    InpMaxSenales = 1;     // Máximo de señales por nivel y día
input double InpEstiron    = 0.5;   // Recorrido previo mínimo para operar L3 (en sigmas)
input double InpColchonSL  = 0.10;  // Colchón del stop más allá de la zona (en sigmas)
input double InpMinRR      = 1.0;   // Beneficio/riesgo mínimo
input int    InpHoraInicio = 3;     // Primera hora para entrar (hora del servidor)
input int    InpHoraFin    = 21;    // No entrar desde esta hora (hora del servidor)

#define HORAS_ROTURA 4          // se decide al cierre de las 4 horas que siguen a la de apertura
#define SENAL_ROTURA 4          // valor de SSenal.nivel para la rotura

struct SDia
  {
   bool              valido;
   datetime          inicio;     // apertura de la vela D1
   double            L1;         // apertura + sigma
   double            L2;         // apertura - sigma
   double            L3;         // apertura (valor justo)
   double            sigma;      // 1 sigma en precio
   double            zona;       // semiancho de zona en precio
   int               tendD1;     // +1 alcista, -1 bajista
   double            estAlza;    // máximo recorrido del día por encima de L3
   double            estBaja;    // máximo recorrido del día por debajo de L3
   int               usadas[4];  // señales ya dadas en cada nivel (índices 1..3)
   bool              rotValida;  // hay historial suficiente para la rotura
   bool              rotUsada;   // ya hubo rotura hoy
   double            apNY;       // precio de apertura de Nueva York (0 = aún no)
   double            cierreNY;   // cierre de Nueva York del día anterior
   double            sigmaNY;    // volatilidad diaria de cierre a cierre, en tanto por uno
   double            ruido[HORAS_ROTURA];  // distancia media a la apertura a cada hora
  };

struct SSenal
  {
   int               nivel;      // 1, 2 o 3; SENAL_ROTURA; 0 = no hay señal
   int               dir;        // +1 compra, -1 venta
   double            sl;
   double            tp;         // 0 = sin objetivo, sale por hora
   int               sesgo;
  };

//--- EMA del último elemento de un array ordenado de antiguo a reciente
double EmaFinal(const double &c[],const int n,const int periodo)
  {
   if(n<=0)
      return(0.0);
   double k=2.0/(periodo+1.0);
   double e=c[0];
   for(int i=1; i<n; i++)
      e+=k*(c[i]-e);
   return(e);
  }

//--- Festivos de EE. UU. y sesiones que acaban a mediodía: ese día no se dan señales
bool FestivoUSA(const datetime t)
  {
   MqlDateTime f;
   TimeToStruct(t,f);
   int m=f.mon,d=f.day,w=f.day_of_week,n=(d-1)/7+1;
   if(w==1 && ((n==3 && (m==1 || m==2)) || (m==5 && d>=25) || (m==9 && n==1)))
      return(true);              // Luther King, Presidentes, Memorial y Labor Day
   if(m==11 && ((w==4 && n==4) || (w==5 && d>=23 && d<=29)))
      return(true);              // Acción de Gracias y el viernes siguiente
   if(m==12 && (d==24 || d==25 || (d==26 && w==1)))
      return(true);
   if(m==1 && (d==1 || (d==2 && w==1)))
      return(true);
   if(m==6 && (d==19 || (d==20 && w==1) || (d==18 && w==5)))
      return(true);
   return(m==7 && (d==3 || d==4 || (d==5 && w==1)));
  }

//--- Banda de ruido con los días anteriores: cuánto se aleja el precio, de media, de la
//--- apertura de Nueva York a cada hora. Solo usa velas H1 de días ya cerrados.
bool PrepararRotura(const string sym,SDia &d)
  {
   d.rotValida=false;
   d.rotUsada=false;
   d.apNY=0.0;
   int s=iBarShift(sym,PERIOD_H1,d.inicio,false);
   int dias=(int)MathMax(InpDiasRuido,21);
   MqlRates r[];
   int n=(s<0 ? -1 : CopyRates(sym,PERIOD_H1,s,(dias+15)*24,r));
   if(n<=0 || InpDiasRuido<2 || InpHoraNY<0 || InpHoraNY+6>23)
      return(false);
   double suma[HORAS_ROTURA],cierres[21];
   ArrayInitialize(suma,0.0);
   int validos=0,i=n-1;
   while(i>=0 && r[i].time>=d.inicio)
      i--;
   while(i>=0 && validos<dias)
     {
      //--- un día completo, de la última vela a la primera
      long dia=(long)r[i].time/86400;
      double ap=0.0,fin=0.0,c[HORAS_ROTURA];
      ArrayInitialize(c,0.0);
      for(; i>=0 && (long)r[i].time/86400==dia; i--)
        {
         int h=(int)((long)r[i].time%86400/3600)-InpHoraNY;
         if(h==0)
            ap=r[i].open;
         if(h==6)
            fin=r[i].close;
         if(h>=1 && h<=HORAS_ROTURA)
            c[h-1]=r[i].close;
        }
      bool completo=(ap>0.0 && fin>0.0);
      for(int k=0; k<HORAS_ROTURA; k++)
         completo=(completo && c[k]>0.0);
      if(!completo)
         continue;                 // festivo, media sesión o hueco en el historial
      if(validos<InpDiasRuido)
         for(int k=0; k<HORAS_ROTURA; k++)
            suma[k]+=MathAbs(c[k]/ap-1.0);
      if(validos<21)
         cierres[validos]=fin;
      validos++;
     }
   if(validos<dias)
      return(false);
   double s1=0.0,s2=0.0;
   for(int k=0; k<20; k++)
     {
      double x=cierres[k]/cierres[k+1]-1.0;
      s1+=x;
      s2+=x*x;
     }
   double varianza=(s2-s1*s1/20.0)/19.0;
   if(varianza<=0.0)
      return(false);
   for(int k=0; k<HORAS_ROTURA; k++)
      d.ruido[k]=suma[k]/InpDiasRuido;
   d.cierreNY=cierres[0];
   d.sigmaNY=MathSqrt(varianza);
   d.rotValida=true;
   return(true);
  }

//--- Niveles de un día usando SOLO velas D1 ya cerradas (no repinta)
bool PrepararDia(const string sym,const int shiftD1,SDia &d)
  {
   d.valido=false;
   if(shiftD1<0)
      return(false);
   int pedir=(int)MathMax(5*InpEmaD1,InpDiasSigma+1);
   pedir+=pedir/4+5;             // margen para descartar velas de domingo
   MqlRates r[];
   int n=CopyRates(sym,PERIOD_D1,shiftD1+1,pedir,r);
   double c[];
   ArrayResize(c,(int)MathMax(n,1));
   int m=0;
   for(int i=0; i<n; i++)
     {
      MqlDateTime f;
      TimeToStruct(r[i].time,f);
      if(f.day_of_week==0 || f.day_of_week==6 || r[i].close<=0.0)
         continue;
      c[m]=r[i].close;
      m++;
     }
   if(InpDiasSigma<2 || m<InpDiasSigma+1)
      return(false);
   double suma=0.0,suma2=0.0;
   for(int i=m-InpDiasSigma; i<m; i++)
     {
      double x=MathLog(c[i]/c[i-1]);
      suma+=x;
      suma2+=x*x;
     }
   double media=suma/InpDiasSigma;
   double varianza=(suma2-InpDiasSigma*media*media)/(InpDiasSigma-1);
   double apertura=iOpen(sym,PERIOD_D1,shiftD1);
   if(varianza<=0.0 || apertura<=0.0)
      return(false);
   d.inicio=iTime(sym,PERIOD_D1,shiftD1);
   d.sigma=apertura*MathSqrt(varianza);
   d.L3=apertura;
   d.L1=apertura+InpMultSigma*d.sigma;
   d.L2=apertura-InpMultSigma*d.sigma;
   d.zona=InpMediaZona*d.sigma;
   d.tendD1=(c[m-1]>=EmaFinal(c,m,InpEmaD1) ? 1 : -1);
   d.estAlza=0.0;
   d.estBaja=0.0;
   for(int k=0; k<4; k++)
      d.usadas[k]=0;
   PrepararRotura(sym,d);
   d.valido=true;
   return(true);
  }

//--- Tendencia H1 con la última vela H1 cerrada en ese momento
int TendenciaH1(const string sym,const datetime momento)
  {
   int s=iBarShift(sym,PERIOD_H1,momento,false);
   if(s<0)
      return(0);
   if(iTime(sym,PERIOD_H1,s)+3600>momento)
      s++;
   double c[];
   int n=CopyClose(sym,PERIOD_H1,s,5*InpEmaH1,c);
   if(n<InpEmaH1)
      return(0);
   return(c[n-1]>=EmaFinal(c,n,InpEmaH1) ? 1 : -1);
  }

//--- Puntuación: L1 tira a la baja, L2 al alza y L3 sigue la tendencia.
//--- >=2 alcista | 1 alcista leve | -1 bajista leve | <=-2 bajista
int SesgoNivel(const SDia &d,const int nivel,const int tendH1)
  {
   int base=(nivel==1 ? -2 : (nivel==2 ? 2 : 0));
   return(base+2*d.tendD1+tendH1);
  }

string TextoSesgo(const int p)
  {
   if(p>=2)
      return("Alcista");
   if(p==1)
      return("Alcista leve");
   if(p==0)
      return("Neutral");
   if(p==-1)
      return("Bajista leve");
   return("Bajista");
  }

string NombreSenal(const int nivel)
  {
   return(nivel==SENAL_ROTURA ? "Rotura" : "L"+IntegerToString(nivel));
  }

//--- Techo y suelo de la banda en la hora k (0 = la que sigue a la de apertura)
bool BandaRotura(const SDia &d,const int k,double &techo,double &suelo)
  {
   techo=0.0;
   suelo=0.0;
   if(!d.rotValida || d.apNY<=0.0 || k<0 || k>=HORAS_ROTURA)
      return(false);
   techo=MathMax(d.apNY,d.cierreNY)*(1.0+InpMultRuido*d.ruido[k]);
   suelo=MathMin(d.apNY,d.cierreNY)*(1.0-InpMultRuido*d.ruido[k]);
   return(true);
  }

string TextoRotura(const SDia &d,const datetime ahora)
  {
   if(FestivoUSA(ahora))
      return("Festivo en EE. UU.: hoy no se opera");
   if(!d.rotValida)
      return("Falta historial H1 para la banda de ruido");
   if(d.rotUsada)
      return("Rotura de hoy: ya dada");
   int h=(int)((long)ahora%86400/3600)-InpHoraNY;
   if(h>HORAS_ROTURA)
      return("Hoy ya no hay más entradas");
   if(d.apNY<=0.0)
      return("Esperando a la apertura de Nueva York");
   double techo,suelo;
   if(!BandaRotura(d,(int)MathMax(h-1,0),techo,suelo))
      return("Sin banda");
   return("Compra si la hora cierra sobre "+DoubleToString(techo,_Digits)+"; venta si cierra bajo "+DoubleToString(suelo,_Digits));
  }

//--- Primera hora del día que cierra fuera de la banda: se entra a favor
bool ProcesarRotura(const int segundos,SDia &d,const MqlRates &b,SSenal &s)
  {
   int h=(int)((long)b.time%86400/3600)-InpHoraNY;
   if(h==0 && d.apNY<=0.0)
      d.apNY=b.open;
   double techo,suelo;
   if(d.rotUsada || ((long)b.time+segundos)%3600!=0 || !BandaRotura(d,h-1,techo,suelo))
      return(false);
   int dir=(b.close>techo ? 1 : (b.close<suelo ? -1 : 0));
   if(dir==0)
      return(false);
   d.rotUsada=true;
   double sg=d.sigmaNY*d.apNY;
   double dist=MathMax(InpMinSLRot*sg,MathMin(InpMaxSLRot*sg,MathAbs(b.close-d.apNY)));
   s.nivel=SENAL_ROTURA;
   s.dir=dir;
   s.sl=b.close-dir*dist;
   s.tp=0.0;
   s.sesgo=2*dir;
   return(true);
  }

//--- Analiza UNA vela cerrada. Hay que pasarlas en orden desde el inicio del día.
bool ProcesarVela(const string sym,const int segundos,SDia &d,const MqlRates &b,SSenal &s)
  {
   s.nivel=0;
   s.dir=0;
   s.sl=0.0;
   s.tp=0.0;
   s.sesgo=0;
   if(!d.valido || FestivoUSA(b.time))
      return(false);
   if(InpEstrategia==ROTURA)
      return(ProcesarRotura(segundos,d,b,s));
   double alza=d.estAlza;        // recorrido ANTES de esta vela
   double baja=d.estBaja;
   d.estAlza=MathMax(d.estAlza,b.high-d.L3);
   d.estBaja=MathMax(d.estBaja,d.L3-b.low);

   double z=d.zona,col=InpColchonSL*d.sigma,minimo=InpEstiron*d.sigma;
   int nivel=0,dir=0;
   double sl=0.0,tp=0.0;
   if(b.high>=d.L1-z && b.close<d.L1-z && b.open<d.L1+z)
     { nivel=1; dir=-1; sl=MathMax(b.high,d.L1+z)+col; tp=d.L3; }
   else if(b.low<=d.L2+z && b.close>d.L2+z && b.open>d.L2-z)
     { nivel=2; dir=1;  sl=MathMin(b.low,d.L2-z)-col;  tp=d.L3; }
   else if(alza>=minimo && b.low<=d.L3+z && b.close>d.L3+z && b.open>d.L3-z)
     { nivel=3; dir=1;  sl=MathMin(b.low,d.L3-z)-col;  tp=d.L1; }
   else if(baja>=minimo && b.high>=d.L3-z && b.close<d.L3-z && b.open<d.L3+z)
     { nivel=3; dir=-1; sl=MathMax(b.high,d.L3+z)+col; tp=d.L2; }
   if(nivel==0 || d.usadas[nivel]>=InpMaxSenales)
      return(false);
   if((nivel==1 && !InpOperarL1) || (nivel==2 && !InpOperarL2) || (nivel==3 && !InpOperarL3))
      return(false);

   datetime cierre=b.time+segundos;
   MqlDateTime f;
   TimeToStruct(cierre,f);
   if(f.hour<InpHoraInicio || f.hour>=InpHoraFin || cierre>=d.inicio+86400)
      return(false);
   double riesgo=MathAbs(b.close-sl),premio=(tp-b.close)*dir;
   if(riesgo<=0.0 || premio<InpMinRR*riesgo)
      return(false);
   int sesgo=SesgoNivel(d,nivel,TendenciaH1(sym,cierre));
   if(InpUsarSesgo && sesgo*dir<=0)
      return(false);

   d.usadas[nivel]++;
   s.nivel=nivel;
   s.dir=dir;
   s.sl=sl;
   s.tp=tp;
   s.sesgo=sesgo;
   return(true);
  }
//+------------------------------------------------------------------+
//| <<< FIN DEL MOTOR DE NIVELES                                     |
//+------------------------------------------------------------------+

//--- Reglas de la firma ya resueltas
struct SReglas
  {
   double            objetivo;
   double            diaria;
   double            total;
   bool              movil;
   bool              movilYa;      // sube con cada cierre, sin esperar al fin del día
   bool              movilVivo;    // sube con el beneficio abierto y se queda fija en el balance inicial
   int               diasMin;
   int               horaReinicio; // -1 = medianoche de Praga (FTMO)
   double            topeDia;
   bool              cerrarNoticias;
   double            cobro;        // % de beneficio en que se para a esperar el cobro (0 = no)
   bool              retiroFija;   // tras el primer cobro, el límite total pasa al balance inicial
   double            riesgo;       // riesgo por operación ya resuelto
   double            freno;        // freno diario propio, ya resuelto
   bool              dosHoras;     // no abrir en las 2 horas previas a un cierre largo (regla de FTMO)
  };

//--- Foto de la cuenta, reconstruida del historial (sobrevive a reinicios)
struct SCuenta
  {
   double            inicial;
   double            base;        // referencia de la pérdida diaria
   double            maxCierre;   // mayor balance a cierre de día
   datetime          inicioDia;
   int               diasOperados;
   int               opsHoy;
   int               perdidasHoy;
   bool              retirado;    // ya hubo un cobro
   double            refCobro;    // balance desde el que se mide el siguiente cobro
  };

#define SENAL_DIARIO 5         // valor de SSenal.nivel para el sistema diario
#define SENAL_NOCHE  6         // y para las compras de noche

enum ENUM_BLOQUEO { LIBRE=0, BLOQ_DIA=1, BLOQ_PERDIDA=2, BLOQ_OBJETIVO=3, BLOQ_COBRO=4 };

CTrade   trade;
SReglas  gR;
SCuenta  gC;
SDia     gDia;
datetime gUltimaCerrada=0;    // última vela analizada
datetime gVelaActual=0;
bool     gArranque=true;      // la primera pasada solo reconstruye el día, no opera
ENUM_BLOQUEO gBloqueo=LIBRE;
string   gMotivo="";
datetime gNoticias[];
datetime gNoticiasLeidas=0;
bool     gNoticiasOk=false;
datetime gProximoCierre=0;    // espera entre intentos de cierre
int      gEsperaCierre=0;
datetime gUltimoPanel=0;
bool     gDiario=false;       // el sistema diario funciona en este gráfico y con esta cuenta
string   gDiarioTexto="";
datetime gDiarioHecho=0;      // día en que ya se decidió
datetime gDiarioProximo=0;    // espera entre intentos
bool     gLoteGrande=false;   // la última señal no se pudo operar: el lote mínimo arriesga demasiado
bool     gNoche=false;        // las compras de noche funcionan en este gráfico
string   gNocheTexto="";
datetime gNocheHecho=0;
datetime gNocheProximo=0;

//+------------------------------------------------------------------+
//| Arranque                                                         |
//+------------------------------------------------------------------+
int OnInit()
  {
   CargarReglas();
   if(PeriodSeconds(InpMarco)>3600 || InpRiesgo<0.0 || gR.riesgo>(ExamenRapido() ? 2.5 : 2.0) ||
      gR.diaria<=0.0 || gR.total<=0.0 || InpFrenoDiario<0.0 || InpCobrar<0.0 || InpFrenoTotal<=0.0 ||
      InpHoraFin>InpHoraCierre || InpMinutoNoche<0 || InpMinutoNoche>29 || gR.horaReinicio<-1 || gR.horaReinicio>23)
     {
      Print("Tres Niveles: parámetros no válidos (marco <= H1, riesgo 0-2%, límites > 0, hora fin <= hora de cierre).");
      return(INIT_PARAMETERS_INCORRECT);
     }
   trade.SetExpertMagicNumber((ulong)InpMagico);
   trade.SetDeviationInPoints((ulong)InpDesviacion);
   trade.SetTypeFillingBySymbol(_Symbol);

   gDia.valido=false;
   gDia.inicio=0;
   gUltimaCerrada=0;
   gVelaActual=0;
   gArranque=true;
   gBloqueo=LIBRE;
   gMotivo="";
   gNoticiasLeidas=0;
   gNoticiasOk=false;
   gProximoCierre=0;
   gEsperaCierre=0;
   gDiarioTexto=PorQueNoDiario();
   gDiario=(gDiarioTexto=="");
   if(gDiario)
      gDiarioTexto=StringFormat("decide cada día a las %d:00",InpHoraNY+7);
   gDiarioHecho=0;
   gDiarioProximo=0;
   gNocheTexto=PorQueNoNoche();
   gNoche=(gNocheTexto=="");
   if(gNoche)
      gNocheTexto=StringFormat("decide cada día a las %02d:%02d",(InpHoraNY+9)%24,EsOro() ? 15 : 5);
   gNocheHecho=0;
   gNocheProximo=0;
   if(InpBorrarBloqueo)
      GlobalVariableDel(Clave("total"));
   gC.inicioDia=0;
   ReconstruirCuenta();
   LeerBloqueos();
   EventSetTimer(1);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   GlobalVariablesFlush();
   Comment("");
  }

void OnTimer()  { Vigilar(); Panel(); }

void OnTick()
  {
   Vigilar();
   Gestionar();
   GestionarDiario();
   GestionarNoche();
   ProcesarNuevasVelas();
   Panel();
  }

//+------------------------------------------------------------------+
//| Reglas de la firma                                               |
//+------------------------------------------------------------------+
bool EsE8()
  {
   return(InpCuenta==E8_PRO || InpCuenta==E8_PRO_FONDEADA || InpCuenta==E8_PRO_6 || InpCuenta==E8_PRO_6_FONDEADA);
  }

//--- examen gratis de BrightFunded: no hay nada que perder y se puede ir más deprisa
bool ExamenRapido()
  {
   return(InpCuenta==BRIGHT_GRATIS && InpAgresiva);
  }

void CargarReglas()
  {
   CargarFirma();
   //--- en el examen de E8 el freno sube un poco para que quepa el 2% por operación; el límite es el 2,5%.
   //--- En el examen gratis rápido sube al 2,7% (límite 3%): cabe una pérdida al día, ninguna más
   if(InpFrenoDiario>0.0)
      gR.freno=MathMin(InpFrenoDiario,0.9*gR.diaria);
   else
      gR.freno=(EsE8() && gR.objetivo>0.0 ? 2.2 : (ExamenRapido() ? 0.9*gR.diaria : MathMin(2.0,0.8*gR.diaria)));
  }

void CargarFirma()
  {
   gR.objetivo=InpObjetivo;
   gR.diaria=InpPerdidaDiaria;
   gR.total=InpPerdidaTotal;
   gR.movil=InpTotalMovil;
   gR.movilYa=false;
   gR.movilVivo=false;
   gR.diasMin=InpDiasMinimos;
   gR.horaReinicio=InpHoraReinicio;
   gR.topeDia=InpTopeDia;
   gR.cerrarNoticias=InpCerrarNoticias;
   gR.retiroFija=false;
   gR.cobro=0.0;
   gR.dosHoras=true;
   gR.riesgo=(InpRiesgo>0.0 ? InpRiesgo : 1.0);
   if(InpCuenta==PERSONALIZADA)
      return;
   gR.objetivo=10.0;
   gR.diaria=5.0;
   gR.total=10.0;
   gR.movil=false;
   gR.diasMin=4;
   gR.horaReinicio=-1;
   gR.topeDia=0.0;
   gR.cerrarNoticias=false;
   if(InpCuenta==FTMO_2STEP_FASE2)
      gR.objetivo=5.0;
   if(InpCuenta==FTMO_2STEP_FONDEADA)
     {
      gR.objetivo=0.0;
      gR.diasMin=0;
      gR.cerrarNoticias=true;
     }
   if(InpCuenta==FTMO_1STEP || InpCuenta==FTMO_1STEP_FONDEADA || InpCuenta==FTMO_INSTANT)
     {
      gR.diaria=3.0;
      gR.movil=true;
      gR.diasMin=0;
      gR.topeDia=3.0;             // regla del mejor día (máx. 50% del beneficio)
     }
   if(InpCuenta==FTMO_1STEP_FONDEADA || InpCuenta==FTMO_INSTANT)
     {
      gR.objetivo=0.0;
      gR.cerrarNoticias=true;
     }
   if(InpCuenta==FTMO_INSTANT)
     {
      gR.movilYa=true;
      gR.topeDia=1.5;             // aquí el mejor día no puede pasar del 30%
     }
   if(EsE8())
     {
      gR.total=(InpCuenta==E8_PRO_6 || InpCuenta==E8_PRO_6_FONDEADA ? 6.0 : 8.0);
      gR.objetivo=(InpCuenta==E8_PRO || InpCuenta==E8_PRO_6 ? gR.total : 0.0);
      gR.diaria=2.5;
      gR.diasMin=0;
      gR.horaReinicio=0;
      //--- en la cuenta fondeada, E8 no cuenta lo que se gane por encima del 2% en un día. En el examen no hay tope,
      //--- salvo que se ponga a mano en InpTopeDia
      gR.topeDia=(gR.objetivo>0.0 ? InpTopeDia : 2.0);
      gR.retiroFija=(gR.objetivo<=0.0);
      if(gR.retiroFija && InpCobrar>0.0)
         gR.cobro=MathMax(1.0,InpCobrar);        // E8 paga desde el 1%, contado desde el cobro anterior
      gR.dosHoras=false;
      if(InpRiesgo<=0.0)
         gR.riesgo=(gR.objetivo>0.0 ? 2.0 : 1.5);   // en el examen prima llegar pronto
     }
   if(InpCuenta==BRIGHT_GRATIS || InpCuenta==BRIGHT_GRATIS_FONDEADA)
     {
      gR.objetivo=(InpCuenta==BRIGHT_GRATIS ? 10.0 : 0.0);
      gR.diaria=3.0;
      gR.total=6.0;
      gR.movil=true;
      gR.movilVivo=true;
      gR.diasMin=(gR.objetivo>0.0 ? 5 : 0);
      gR.dosHoras=false;
      if(InpRiesgo<=0.0)
         gR.riesgo=(gR.objetivo>0.0 ? (InpAgresiva ? 2.5 : 1.5) : 1.0);
     }
   if(InpCuenta==THE5ERS_FASE1 || InpCuenta==THE5ERS_FASE2 || InpCuenta==THE5ERS_PRO)
     {
      gR.objetivo=(InpCuenta==THE5ERS_FASE1 ? 10.0 : (InpCuenta==THE5ERS_FASE2 ? 5.0 : 0.0));
      gR.diaria=3.0;
      gR.diasMin=0;
      gR.horaReinicio=0;
      gR.dosHoras=false;
      gR.cerrarNoticias=true;     // prohíbe ejecutar órdenes 2 minutos antes y después, también en el examen
      if(InpCuenta==THE5ERS_PRO)
         gR.topeDia=3.0;          // el mejor día debe quedar por debajo del 50% del beneficio
     }
  }

//+------------------------------------------------------------------+
//| Cuenta: balance inicial, referencia diaria y contadores          |
//+------------------------------------------------------------------+
string Clave(const string nombre)
  {
   return("TN_"+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+"_"+nombre);
  }

//--- El servidor de FTMO sigue el horario de verano de EE. UU. y la firma cuenta los días en
//--- Praga: su medianoche es la 01:00 del servidor, y las 02:00 si solo EE. UU. está en verano
//--- (del 2º domingo de marzo al último, y del último de octubre al 1º de noviembre)
int HoraReinicio(const datetime t)
  {
   if(gR.horaReinicio>=0)
      return(gR.horaReinicio);
   MqlDateTime f;
   TimeToStruct(t,f);
   int domingo=f.day-f.day_of_week;                    // día del mes del último domingo pasado (u hoy)
   bool soloUSA=(f.mon==3 && domingo>=8 && domingo<25) ||
                (f.mon==10 && domingo>=25) || (f.mon==11 && domingo<1);
   return(soloUSA ? 2 : 1);
  }

//--- Hora del servidor en que abre Nueva York hoy según el reloj, para avisar si InpHoraNY no
//--- corresponde a este bróker. -1 = no se puede saber (en el probador)
int HoraRealNY()
  {
   if((bool)MQLInfoInteger(MQL_TESTER))
      return(-1);
   datetime gmt=TimeGMT();
   MqlDateTime f;
   TimeToStruct(gmt,f);
   int domingo=f.day-f.day_of_week;
   //--- horario de verano de EE. UU.: del 2º domingo de marzo al 1º de noviembre
   bool verano=(f.mon>3 && f.mon<11) || (f.mon==3 && domingo>=8) || (f.mon==11 && domingo<1);
   long desfase=(long)MathRound((double)(TimeTradeServer()-gmt)/1800.0)*1800;
   long abre=(verano ? 13 : 14)*3600+1800+desfase;
   return((int)(((abre%86400+86400)%86400)/3600));
  }

bool HoraNYMal()
  {
   int h=(InpEstrategia==ROTURA ? HoraRealNY() : -1);
   return(h>=0 && h!=InpHoraNY);
  }

datetime InicioDiaFirma(const datetime t)
  {
   long d=(long)HoraReinicio(t)*3600;
   return((datetime)(((long)t-d)/86400*86400+d));
  }

//--- Recorre el historial. No depende de archivos ni de que el PC no se apague.
void ReconstruirCuenta()
  {
   datetime ahora=TimeCurrent();
   datetime hoy=InicioDiaFirma(ahora);
   bool diaNuevo=(gC.inicioDia!=hoy);
   gC.inicioDia=hoy;
   gC.diasOperados=0;
   gC.opsHoy=0;
   gC.perdidasHoy=0;
   gC.retirado=false;

   double trasCobro=0.0,saldo=0.0,mayorRetiro=0.0,deposito=0.0,maximo=0.0,pico=0.0,saldoInicioHoy=0.0;
   bool hayOperaciones=false,hoyMarcado=false;
   datetime diaPrevio=0,ultimoDiaOperado=0;
   if(HistorySelect(0,ahora+86400))
     {
      int n=HistoryDealsTotal();
      for(int i=0; i<n; i++)
        {
         ulong tk=HistoryDealGetTicket(i);
         if(tk==0)
            continue;
         datetime t=(datetime)HistoryDealGetInteger(tk,DEAL_TIME);
         datetime dia=InicioDiaFirma(t);
         if(dia!=diaPrevio)
           {
            if(diaPrevio!=0)
               maximo=MathMax(maximo,saldo);   // saldo con el que cerró el día anterior
            diaPrevio=dia;
           }
         if(dia>=hoy && !hoyMarcado)
           {
            saldoInicioHoy=saldo;
            hoyMarcado=true;
           }
         long tipo=HistoryDealGetInteger(tk,DEAL_TYPE);
         if(tipo==DEAL_TYPE_CREDIT)
            continue;                          // el crédito no forma parte del balance
         double neto=HistoryDealGetDouble(tk,DEAL_PROFIT)+HistoryDealGetDouble(tk,DEAL_COMMISSION)+
                     HistoryDealGetDouble(tk,DEAL_SWAP)+HistoryDealGetDouble(tk,DEAL_FEE);
         saldo+=neto;
         pico=MathMax(pico,saldo);
         if(tipo!=DEAL_TYPE_BUY && tipo!=DEAL_TYPE_SELL)
           {
            if(!hayOperaciones && tipo==DEAL_TYPE_BALANCE)
               deposito+=neto;
            if(hayOperaciones)
              {
               mayorRetiro=MathMax(mayorRetiro,-neto);
               if(-neto>=0.004*(InpBalanceInicial>0.0 ? InpBalanceInicial : deposito))
                  trasCobro=saldo;
              }
            if(dia>=hoy)
               saldoInicioHoy+=neto;           // un depósito o retiro no es ganancia ni pérdida
            continue;
           }
         hayOperaciones=true;
         long entrada=HistoryDealGetInteger(tk,DEAL_ENTRY);
         if(entrada==DEAL_ENTRY_IN && dia!=ultimoDiaOperado)
           {
            gC.diasOperados++;
            ultimoDiaOperado=dia;
           }
         if(dia>=hoy && HistoryDealGetInteger(tk,DEAL_MAGIC)==InpMagico)
           {
            if(entrada==DEAL_ENTRY_IN)
               gC.opsHoy++;
            else if(neto<0.0)
               gC.perdidasHoy++;
           }
        }
     }
   double balance=AccountInfoDouble(ACCOUNT_BALANCE);
   if(!hoyMarcado)
      saldoInicioHoy=balance;
   //--- historial incompleto: no fiarse de él
   if(MathAbs(balance-saldo)>0.001*MathMax(balance,1.0))
     {
      saldoInicioHoy+=balance-saldo;
      if(!hoyMarcado)
         saldoInicioHoy=balance;
      if(diaNuevo && InpBalanceInicial<=0.0)
         Print("Tres Niveles: el historial no cuadra con el balance. Indica InpBalanceInicial a mano.");
     }
   if(InpBalanceInicial>0.0)
      gC.inicial=InpBalanceInicial;
   else
      gC.inicial=(deposito>0.0 ? deposito : balance);
   //--- el cobro mínimo de E8 Pro es el 0,5%; un ajuste menor (exceso del tope diario) no es un cobro
   gC.retirado=(mayorRetiro>=0.004*gC.inicial);
   gC.refCobro=(gC.retirado ? trasCobro+balance-saldo : gC.inicial);

   //--- referencia diaria = balance al empezar el día, más el flotante positivo que ya venía abierto
   string kv=Clave("base"),kd=Clave("baseDia");
   double base=saldoInicioHoy;
   if(GlobalVariableCheck(kd) && (datetime)GlobalVariableGet(kd)==hoy)
      base=MathMax(base,GlobalVariableGet(kv));
   else if(diaNuevo)
     {
      double flotante=0.0;
      for(int i=PositionsTotal()-1; i>=0; i--)
         if(PositionGetTicket(i)>0 && (datetime)PositionGetInteger(POSITION_TIME)<hoy)
            flotante+=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);
      base+=MathMax(0.0,flotante);
      GlobalVariableSet(kv,base);
      GlobalVariableSet(kd,(double)hoy);
     }
   gC.base=base;
   gC.maxCierre=MathMax(gC.inicial,MathMax(maximo,saldoInicioHoy));
   if(gR.movilYa)
      gC.maxCierre=MathMax(gC.maxCierre,MathMax(pico,balance));
   if(gR.movilVivo)
     {
      gC.maxCierre=MathMax(gC.maxCierre,MathMax(pico,balance));
      if(GlobalVariableCheck(Clave("pico")))
         gC.maxCierre=MathMax(gC.maxCierre,GlobalVariableGet(Clave("pico")));
     }
  }

//--- Suelos de equity. "propio" = freno del bot; si no, límite real de la firma
double SueloDiario(const bool propio)
  {
   double pct=(propio ? gR.freno : gR.diaria);
   return(gC.base-pct/100.0*MathMin(gC.inicial,gC.base));
  }

double SueloTotal(const bool propio)
  {
   if(gR.retiroFija && gC.retirado)
      return(gC.inicial*(propio ? 1.001 : 1.0));
   double pct=(propio ? MathMin(InpFrenoTotal,0.9*gR.total) : gR.total);
   if(gR.movilVivo)
      return(MathMin(gC.maxCierre-gR.total/100.0*gC.inicial,gC.inicial)+(gR.total-pct)/100.0*gC.inicial);
   return((gR.movil ? gC.maxCierre : gC.inicial)-pct/100.0*gC.inicial);
  }

//+------------------------------------------------------------------+
//| Bloqueos                                                         |
//+------------------------------------------------------------------+
void LeerBloqueos()
  {
   if(GlobalVariableCheck(Clave("total")))
      Bloquear((ENUM_BLOQUEO)(int)GlobalVariableGet(Clave("total")),"bloqueo permanente guardado");
   else if(GlobalVariableCheck(Clave("dia")) && (datetime)GlobalVariableGet(Clave("dia"))==gC.inicioDia)
      Bloquear(BLOQ_DIA,"bloqueo diario guardado");
  }

void Bloquear(const ENUM_BLOQUEO b,const string motivo)
  {
   if(b<=gBloqueo)
      return;
   gBloqueo=b;
   gMotivo=motivo;
   if(b==BLOQ_DIA)
      GlobalVariableSet(Clave("dia"),(double)gC.inicioDia);
   else if(b!=BLOQ_COBRO)          // la espera del cobro no se guarda: se deduce del balance
      GlobalVariableSet(Clave("total"),(double)b);
   GlobalVariablesFlush();
   Print("Tres Niveles: BLOQUEADO - ",motivo);
   if(!(bool)MQLInfoInteger(MQL_TESTER))
     {
      Alert("Tres Niveles: ",motivo);
      if((bool)TerminalInfoInteger(TERMINAL_NOTIFICATIONS_ENABLED))
         SendNotification("Tres Niveles: "+motivo);
     }
  }

//--- Balance en el que se para a esperar el cobro
double MetaCobro()
  {
   //--- E8 no paga menos de 100: con la mitad del beneficio y el 80% para el trader, hacen falta 250
   return(gC.refCobro+MathMax(gR.cobro/100.0*gC.inicial,255.0));
  }

//--- Se ejecuta en cada tick y cada segundo
void Vigilar()
  {
   if(InicioDiaFirma(TimeCurrent())!=gC.inicioDia)
     {
      ReconstruirCuenta();
      if(gBloqueo==BLOQ_DIA)
        {
         gBloqueo=LIBRE;
         gMotivo="";
        }
     }
   //--- la firma ya ha descontado el cobro: seguir operando
   if(gBloqueo==BLOQ_COBRO && AccountInfoDouble(ACCOUNT_BALANCE)<MetaCobro())
     {
      gBloqueo=LIBRE;
      gMotivo="";
      ReconstruirCuenta();
     }
   if(gBloqueo==LIBRE)
      LeerBloqueos();              // puede haberlo puesto el bot de otro gráfico
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0.0)
      return;
   if(gR.movilYa)
      gC.maxCierre=MathMax(gC.maxCierre,AccountInfoDouble(ACCOUNT_BALANCE));
   if(gR.movilVivo && eq>gC.maxCierre)
     {
      gC.maxCierre=eq;
      GlobalVariableSet(Clave("pico"),eq);       // para no perderlo si se reinicia MT5
     }
   if(eq<=SueloTotal(true))
      Bloquear(BLOQ_PERDIDA,"freno de pérdida total alcanzado");
   else if(eq<=SueloDiario(true))
      Bloquear(BLOQ_DIA,"freno de pérdida diaria alcanzado");
   else if(gR.topeDia>0.0 && eq>=gC.base+gR.topeDia/100.0*gC.inicial)
      Bloquear(BLOQ_DIA,"tope de ganancia del día alcanzado");
   if(gR.objetivo>0.0)
     {
      double meta=gC.inicial*(1.0+gR.objetivo/100.0);
      //--- cerrar con 0,1% de margen; el bloqueo llega cuando el BALANCE confirma el objetivo
      if(eq>=meta+0.001*gC.inicial)
         CerrarPosiciones(InpCerrarTodo,true);
      if(PositionsTotal()==0 && AccountInfoDouble(ACCOUNT_BALANCE)>=meta)
         Bloquear(BLOQ_OBJETIVO,"objetivo de beneficio alcanzado");
     }
   if(gR.cobro>0.0 && gBloqueo!=BLOQ_PERDIDA)
     {
      if(eq>=MetaCobro()+0.001*gC.inicial)
         CerrarPosiciones(InpCerrarTodo,true);
      if(PositionsTotal()==0 && AccountInfoDouble(ACCOUNT_BALANCE)>=MetaCobro())
         Bloquear(BLOQ_COBRO,"beneficio listo: pide el cobro en la web de E8. Seguirá solo cuando lo descuenten");
     }
   if(gBloqueo!=LIBRE)
      CerrarPosiciones(InpCerrarTodo,true);
  }

//--- Cierra con espera creciente entre intentos (mercado cerrado, recotizaciones)
void CerrarPosiciones(const bool todaLaCuenta,const bool tambienDiario)
  {
   if(PositionsTotal()==0 && OrdersTotal()==0)
     {
      gEsperaCierre=0;
      return;
     }
   datetime ahora=TimeCurrent();
   if(ahora<gProximoCierre)
      return;
   bool fallo=false;
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      ulong tk=PositionGetTicket(i);
      if(tk==0)
         continue;
      long magico=PositionGetInteger(POSITION_MAGIC);
      bool mia=(PositionGetString(POSITION_SYMBOL)==_Symbol &&
                (magico==InpMagico || (tambienDiario && magico>InpMagico && magico<=InpMagico+2)));
      if(!mia && !todaLaCuenta)
         continue;
      if(!trade.PositionClose(tk))
         fallo=true;
     }
   if(todaLaCuenta)
      for(int i=OrdersTotal()-1; i>=0; i--)
        {
         ulong tk=OrderGetTicket(i);
         if(tk>0 && !trade.OrderDelete(tk))
            fallo=true;
        }
   gEsperaCierre=(fallo ? (int)MathMin(300,MathMax(2,2*gEsperaCierre)) : 0);
   gProximoCierre=ahora+gEsperaCierre;
  }

//+------------------------------------------------------------------+
//| Posición abierta: cierre diario, noticias y break-even           |
//+------------------------------------------------------------------+
bool BuscarPosicion(const long magico,ulong &ticket)
  {
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      ticket=PositionGetTicket(i);
      if(ticket>0 && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==magico)
         return(true);
     }
   ticket=0;
   return(false);
  }

//--- La rotura y el diario pueden coincidir en el Nasdaq, pero solo en la misma dirección.
//--- Con cualquier otra posición en el símbolo no se entra
bool Estorba(const int dir,const long magico)
  {
   bool cobertura=(AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      if(PositionGetTicket(i)==0 || PositionGetString(POSITION_SYMBOL)!=_Symbol)
         continue;
      long m=PositionGetInteger(POSITION_MAGIC);
      int d=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
      if(!cobertura || m==magico || d!=dir || m<InpMagico || m>InpMagico+2)
         return(true);
     }
   return(false);
  }

//--- Segundos hasta el fin de la última sesión de hoy. -1 = el bróker no lo informa
long HastaCierre()
  {
   datetime ahora=TimeCurrent(),ini,fin;
   MqlDateTime f;
   TimeToStruct(ahora,f);
   long ultimo=0;
   for(uint s=0; s<10 && SymbolInfoSessionTrade(_Symbol,(ENUM_DAY_OF_WEEK)f.day_of_week,s,ini,fin); s++)
      ultimo=(long)MathMax((double)ultimo,(double)(long)fin);
   return(ultimo>0 ? ultimo-(long)ahora%86400 : -1);
  }

bool HoraDeCerrar(const datetime apertura)
  {
   datetime ahora=TimeCurrent();
   if((long)ahora/86400!=(long)apertura/86400)
      return(true);                // se quedó abierta de un día anterior
   long seg=(long)ahora%86400;
   if(seg>=InpHoraCierre*3600+InpMinutoCierre*60)
      return(true);
   long queda=HastaCierre();
   return(queda!=-1 && queda<=600);  // 10 minutos antes si el símbolo cierra antes
  }

void Gestionar()
  {
   ulong tk;
   if(!BuscarPosicion(InpMagico,tk))
      return;
   if(HoraDeCerrar((datetime)PositionGetInteger(POSITION_TIME)) ||
      (gR.cerrarNoticias && InpMinNoticias>0 && HayNoticia(InpMinNoticias*60,InpMinNoticias*60,false)))
     {
      CerrarPosiciones(false,false);
      return;
     }
   if(InpBreakEven<=0.0 || InpEstrategia==ROTURA)
      return;
   double ent=PositionGetDouble(POSITION_PRICE_OPEN),sl=PositionGetDouble(POSITION_SL);
   double tp=PositionGetDouble(POSITION_TP),px=PositionGetDouble(POSITION_PRICE_CURRENT);
   int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1);
   double riesgo=(ent-sl)*dir;
   if(sl<=0.0 || riesgo<=0.0 || (px-ent)*dir<InpBreakEven*riesgo)
      return;                      // sin stop, ya protegido o aún sin recorrido
   if((px-ent)*dir<=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point)
      return;
   static datetime ultimo=0;
   if(TimeCurrent()<ultimo+10)
      return;
   ultimo=TimeCurrent();
   if(!trade.PositionModify(tk,Ajustar(ent),tp))
      Print("Tres Niveles: no se pudo mover el stop: ",trade.ResultRetcodeDescription());
  }

//+------------------------------------------------------------------+
//| Sistema diario. Solo compra; decide una vez al día, al cierre de |
//| Nueva York, con los cierres de los días anteriores:              |
//| - Nasdaq: tras una caída corta (RSI de 2 días < 10), hasta que   |
//|   cierra sobre la media de 5 días.                               |
//| - Oro: con un cierre máximo de 55 días, hasta uno mínimo de 20.  |
//| - Los dos: del último día del mes al tercero del siguiente.      |
//+------------------------------------------------------------------+
bool EsOro()
  {
   string s=_Symbol;
   StringToUpper(s);
   return(StringFind(s,"XAU")>=0 || StringFind(s,"GOLD")>=0);
  }

bool EsNasdaq()
  {
   string s=_Symbol;
   StringToUpper(s);
   return(StringFind(s,"US100")>=0 || StringFind(s,"NAS")>=0 || StringFind(s,"USTEC")>=0 ||
          StringFind(s,"NDX")>=0 || StringFind(s,"NQ")>=0);
  }

//--- Vacío si el sistema diario puede funcionar aquí
string PorQueNoDiario()
  {
   if(!InpDiario)
      return("apagado");
   if(!EsE8() && (InpCuenta!=PERSONALIZADA || gR.cerrarNoticias))
      return("no se usa con esta cuenta, porque deja posiciones abiertas de un día para otro");
   if(!EsOro() && !EsNasdaq())
      return("solo funciona en el Nasdaq y en el oro");
   if(InpHoraNY<0 || InpHoraNY+7>23)
      return("InpHoraNY no permite decidir antes de medianoche");
   return("");
  }

//--- Cierres de las 16:00 de Nueva York, del más reciente al más antiguo. Sin festivos
int CierresNY(double &c[],datetime &t[],const int dias)
  {
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_H1,1,(dias+15)*24,r);
   ArrayResize(c,dias);
   ArrayResize(t,dias);
   int m=0;
   for(int i=n-1; i>=0 && m<dias; i--)
      if((int)((long)r[i].time%86400/3600)==InpHoraNY+6 && r[i].close>0.0 && !FestivoUSA(r[i].time))
        {
         c[m]=r[i].close;
         t[m]=r[i].time;
         m++;
        }
   return(m);
  }

int MesDe(const datetime t)
  {
   MqlDateTime f;
   TimeToStruct(t,f);
   return(f.mon);
  }

bool UltimoDelMes(const datetime t)
  {
   datetime d=t;
   for(int i=0; i<10; i++)
     {
      d+=86400;
      MqlDateTime f;
      TimeToStruct(d,f);
      if(f.day_of_week!=0 && f.day_of_week!=6 && !FestivoUSA(d))
         break;
     }
   return(MesDe(d)!=MesDe(t));
  }

//--- Desviación típica de los últimos 20 cambios diarios (tanto por uno)
double Volatilidad(const double &c[])
  {
   double s1=0.0,s2=0.0;
   for(int k=0; k<20; k++)
     {
      double x=c[k]/c[k+1]-1.0;
      s1+=x;
      s2+=x*x;
     }
   return(MathSqrt(MathMax(0.0,(s2-s1*s1/20.0)/19.0)));
  }

//--- Con c[0] el cierre de hoy: si hay que estar comprado y la volatilidad diaria (tanto por uno)
bool CalcularDiario(const double &c[],const datetime &t[],const int m,const bool oro,bool &quiere,double &sd)
  {
   quiere=false;
   sd=0.0;
   if(m<80)
      return(false);
   double sube=MathMax(c[m-2]-c[m-1],0.0),baja=MathMax(c[m-1]-c[m-2],0.0);
   for(int k=m-3; k>=0; k--)
     {
      double x=c[k]-c[k+1];
      sube=0.5*sube+0.5*MathMax(x,0.0);
      baja=0.5*baja+0.5*MathMax(-x,0.0);
      if(k+55>m)
         continue;
      bool entra=true,sale=true;
      if(oro)
        {
         for(int i=1; i<55; i++)
           {
            entra=(entra && c[k]>=c[k+i]);
            if(i<20)
               sale=(sale && c[k]<=c[k+i]);
           }
        }
      else
        {
         entra=(sube<0.1*(sube+baja));
         sale=(5.0*c[k]>c[k]+c[k+1]+c[k+2]+c[k+3]+c[k+4]);
        }
      if(!quiere && entra)
         quiere=true;
      else if(quiere && sale)
         quiere=false;
     }
   int delMes=0;
   while(delMes<m && MesDe(t[delMes])==MesDe(t[0]))
      delMes++;
   if(delMes<=2 || UltimoDelMes(t[0]))
      quiere=true;
   sd=Volatilidad(c);
   return(sd>0.0);
  }

void GestionarDiario()
  {
   datetime ahora=TimeCurrent();
   datetime hoy=(datetime)((long)ahora/86400*86400);
   long seg=(long)ahora%86400-(InpHoraNY+7)*3600;
   if(!gDiario || seg<0 || seg>=3000 || gDiarioHecho==hoy || ahora<gDiarioProximo || HoraNYMal())
      return;
   gDiarioProximo=ahora+30;
   bool oro=EsOro();
   double c[];
   datetime t[];
   int pedir=(oro ? 250 : 120);
   int m=CierresNY(c,t,pedir);
   if(m<pedir)
     {
      gDiarioTexto="falta historial H1 (se reintenta solo)";
      return;
     }
   if(t[0]<hoy)
      return;                      // festivo o media sesión: hoy no se decide
   bool quiere;
   double sd;
   if(!CalcularDiario(c,t,m,oro,quiere,sd))
      return;
   gDiarioTexto=(quiere ? "comprado o por comprar" : "fuera")+StringFormat(" (decidido el %s)",TimeToString(ahora,TIME_DATE));
   ulong tk;
   bool hay=BuscarPosicion(InpMagico+1,tk);
   if(hay && !quiere && !trade.PositionClose(tk))
      return;
   if(quiere && !hay)
     {
      SSenal s;
      s.nivel=SENAL_DIARIO;
      s.dir=1;
      s.sl=c[0]*(1.0-(oro ? 3.0 : 2.0)*sd);
      s.tp=0.0;
      s.sesgo=2;
      if(!Entrar(s))
        {
         gDiarioProximo=ahora+300;
         return;
        }
     }
   gDiarioHecho=hoy;
  }

//+------------------------------------------------------------------+
//| Compras de noche. Entra al reabrir el mercado (18:00 de Nueva    |
//| York), pasada la medianoche del servidor, y sale 5 minutos antes |
//| de la apertura de Nueva York.                                    |
//| - Nasdaq: si la última sesión fue débil: cerró en el 30% más     |
//|   bajo de su recorrido o el RSI de 2 días está por debajo de 30. |
//| - Oro: si viene fuerte: subió más de 1,5 desviaciones en 5 días  |
//|   o está a menos del 1% de su cierre máximo de 55 días.          |
//+------------------------------------------------------------------+
string PorQueNoNoche()
  {
   if(!InpNoche)
      return("apagada");
   if(!EsOro() && !EsNasdaq())
      return("solo funciona en el Nasdaq y en el oro");
   if(InpHoraNY<15 || InpHoraNY>20)
      return("InpHoraNY no permite operar de noche");
   return("");
  }

//--- Con c[0] el último cierre de Nueva York y bajo/alto el recorrido de esa sesión
bool QuiereNoche(const double &c[],const int m,const double alto,const double bajo,const double sd,const bool oro)
  {
   if(oro)
     {
      double maximo=c[0];
      for(int k=1; k<55; k++)
         maximo=MathMax(maximo,c[k]);
      return(c[0]/c[5]-1.0>1.5*sd || c[0]>0.99*maximo);
     }
   double sube=0.0,baja=0.0;
   for(int k=m-2; k>=0; k--)
     {
      double x=c[k]-c[k+1];
      sube=0.5*sube+0.5*MathMax(x,0.0);
      baja=0.5*baja+0.5*MathMax(-x,0.0);
     }
   return(sube<0.3*(sube+baja) || (alto>bajo && c[0]-bajo<0.3*(alto-bajo)));
  }

//--- Si ya se compró esta noche (aunque saltara el stop y MT5 se reiniciara después)
bool YaComproNoche(const datetime desde)
  {
   if(!HistorySelect(desde,TimeCurrent()+86400))
      return(true);                // sin historial no se sabe: mejor no repetir
   for(int i=HistoryDealsTotal()-1; i>=0; i--)
     {
      ulong tk=HistoryDealGetTicket(i);
      if(tk>0 && HistoryDealGetInteger(tk,DEAL_MAGIC)==InpMagico+2 && HistoryDealGetString(tk,DEAL_SYMBOL)==_Symbol &&
         HistoryDealGetInteger(tk,DEAL_ENTRY)==DEAL_ENTRY_IN && (datetime)HistoryDealGetInteger(tk,DEAL_TIME)>=desde)
         return(true);
     }
   return(false);
  }

void GestionarNoche()
  {
   datetime ahora=TimeCurrent();
   datetime hoy=(datetime)((long)ahora/86400*86400);
   long seg=(long)ahora%86400;
   ulong tk;
   if(BuscarPosicion(InpMagico+2,tk))
     {
      bool toca=(seg>=InpHoraNY*3600+InpMinutoNoche*60 || (datetime)PositionGetInteger(POSITION_TIME)<hoy ||
                 (gR.cerrarNoticias && InpMinNoticias>0 && HayNoticia(InpMinNoticias*60,InpMinNoticias*60,false)));
      if(toca && ahora>=gNocheProximo)
        {
         gNocheProximo=ahora+2;
         if(trade.PositionClose(tk))
            gNocheTexto="cerrada hoy";
        }
      return;
     }
   bool oro=EsOro();
   long abre=((InpHoraNY+9)%24)*3600;
   //--- el oro espera 10 minutos más: si entran los dos, el riesgo del Nasdaq va primero
   if(!gNoche || seg<abre+(oro ? 900 : 300) || seg>=abre+3*3600 || gNocheHecho==hoy || ahora<gNocheProximo || HoraNYMal())
      return;
   gNocheProximo=ahora+30;
   if(FestivoUSA(hoy) || BuscarPosicion(InpMagico+1,tk) || YaComproNoche(hoy))
     {
      gNocheHecho=hoy;             // festivo, ya se operó, o el sistema diario está comprado
      return;
     }
   double c[];
   datetime t[];
   int m=CierresNY(c,t,70);
   datetime previo=hoy;
   MqlDateTime f;
   do
     {
      previo-=86400;
      TimeToStruct(previo,f);
     }
   while(f.day_of_week==0 || f.day_of_week==6 || FestivoUSA(previo));
   if(m<70 || t[0]<previo)
     {
      gNocheTexto="falta historial H1 (se reintenta solo)";
      return;
     }
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_H1,(datetime)((long)previo+InpHoraNY*3600),t[0],r);
   double sd=Volatilidad(c);
   if(n<5 || sd<=0.0)
      return;
   double alto=r[0].high,bajo=r[0].low;
   for(int i=1; i<n; i++)
     {
      alto=MathMax(alto,r[i].high);
      bajo=MathMin(bajo,r[i].low);
     }
   if(!QuiereNoche(c,m,alto,bajo,sd,oro))
     {
      gNocheTexto="hoy no hay señal";
      gNocheHecho=hoy;
      return;
     }
   gNocheTexto=StringFormat("señal de compra; sale a las %d:%02d",InpHoraNY,InpMinutoNoche);
   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q) || q.ask<=0.0)
      return;
   double distancia=(oro ? 1.25 : 1.0)*sd*q.ask;
   if(q.ask-q.bid>0.03*distancia)
      return;                      // al reabrir el spread es enorme: esperar a que baje
   SSenal s;
   s.nivel=SENAL_NOCHE;
   s.dir=1;
   s.sl=q.ask-distancia;
   s.tp=0.0;
   s.sesgo=2;
   if(Entrar(s))
      gNocheHecho=hoy;
   else
      gNocheProximo=ahora+900;
  }

//+------------------------------------------------------------------+
//| Señales                                                          |
//+------------------------------------------------------------------+
void ProcesarNuevasVelas()
  {
   datetime actual=iTime(_Symbol,InpMarco,0);
   if(actual==0 || actual==gVelaActual)
      return;
   datetime desde=(gUltimaCerrada==0 ? iTime(_Symbol,PERIOD_D1,0) : gUltimaCerrada+1);
   if(desde==0)
      return;
   int seg=PeriodSeconds(InpMarco);
   if(desde<actual)
     {
      MqlRates r[];
      int n=CopyRates(_Symbol,InpMarco,desde,actual-1,r);
      if(n<0)
         return;                   // datos aún no listos: reintentar en el próximo tick
      for(int i=0; i<n; i++)
        {
         int sd=iBarShift(_Symbol,PERIOD_D1,r[i].time,false);
         if(sd<0)
            return;
         if(iTime(_Symbol,PERIOD_D1,sd)!=gDia.inicio || !gDia.valido)
            if(!PrepararDia(_Symbol,sd,gDia))
               return;
         gUltimaCerrada=r[i].time;
         SSenal s;
         if(!ProcesarVela(_Symbol,seg,gDia,r[i],s))
            continue;
         //--- solo se opera la última vela cerrada y recién cerrada
         datetime cierre=r[i].time+seg;
         if(!gArranque && i==n-1 && TimeCurrent()-cierre<seg && !(EsOro() && InpEstrategia==ROTURA))
            Entrar(s);             // la rotura solo tiene ventaja en el Nasdaq
        }
     }
   gVelaActual=actual;
   gArranque=false;
  }

string NombreEntrada(const int nivel)
  {
   return(nivel==SENAL_DIARIO ? "Diario" : (nivel==SENAL_NOCHE ? "Noche" : NombreSenal(nivel)));
  }

void Descartar(const SSenal &s,const string motivo)
  {
   Print("Tres Niveles: señal ",NombreEntrada(s.nivel),(s.dir>0 ? " compra" : " venta")," descartada: ",motivo);
  }

//--- Devuelve true si la orden se ha ejecutado
bool Entrar(const SSenal &s)
  {
   if(gBloqueo!=LIBRE)
     { Descartar(s,gMotivo); return(false); }
   if(!(bool)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !(bool)MQLInfoInteger(MQL_TRADE_ALLOWED) ||
      !(bool)AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
     { Descartar(s,"el trading automático está desactivado"); return(false); }
   bool intradia=(s.nivel!=SENAL_DIARIO && s.nivel!=SENAL_NOCHE);
   long magico=InpMagico+(s.nivel==SENAL_DIARIO ? 1 : (s.nivel==SENAL_NOCHE ? 2 : 0));
   if(Estorba(s.dir,magico))
     { Descartar(s,"ya hay una posición en el símbolo"); return(false); }
   if(HoraNYMal())
     { Descartar(s,StringFormat("la hora no cuadra: en este bróker InpHoraNY debe ser %d",HoraRealNY())); return(false); }
   //--- FTMO prohíbe abrir en las 2 horas previas a un cierre de mercado de 2 horas o más
   long queda=HastaCierre();
   if(gR.dosHoras && queda!=-1 && queda<=7260)
     { Descartar(s,"faltan menos de 2 horas para el cierre del mercado"); return(false); }
   ReconstruirCuenta();
   if(intradia && gC.opsHoy>=InpMaxOpsDia)
     { Descartar(s,"máximo de operaciones del día"); return(false); }
   if(intradia && gC.perdidasHoy>=InpMaxPerdidasDia)
     { Descartar(s,"máximo de pérdidas del día"); return(false); }
   if(InpMinNoticias>0 && HayNoticia(InpMinNoticias*60,InpMinNoticias*60,true))
     { Descartar(s,"noticia de alto impacto cerca (o calendario no disponible)"); return(false); }

   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q) || q.ask<=0.0 || q.bid<=0.0)
     { Descartar(s,"sin precio"); return(false); }
   double precio=(s.dir>0 ? q.ask : q.bid);
   double sl=Ajustar(s.sl),tp=(s.tp>0.0 ? Ajustar(s.tp) : 0.0);
   double dSL=(precio-sl)*s.dir,dTP=(tp-precio)*s.dir;
   double minimo=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point+(q.ask-q.bid);
   if(dSL<=minimo || (tp>0.0 && dTP<=minimo))
     { Descartar(s,"stop u objetivo demasiado cerca"); return(false); }
   if(q.ask-q.bid>InpMaxSpread/100.0*dSL)
     { Descartar(s,"spread demasiado alto"); return(false); }

   double lotes=CalcularLotes(s.dir,precio,sl,s.nivel);
   if(lotes<=0.0)
     { Descartar(s,"no cabe en el riesgo permitido"); return(false); }
   string nota="3N "+NombreEntrada(s.nivel);
   trade.SetExpertMagicNumber((ulong)magico);
   bool ok=(s.dir>0 ? trade.Buy(lotes,_Symbol,precio,sl,tp,nota) : trade.Sell(lotes,_Symbol,precio,sl,tp,nota));
   uint rc=trade.ResultRetcode();
   if(ok && (rc==TRADE_RETCODE_DONE || rc==TRADE_RETCODE_PLACED || rc==TRADE_RETCODE_DONE_PARTIAL))
      return(true);
   Print("Tres Niveles: orden rechazada: ",trade.ResultRetcodeDescription());
   return(false);
  }

//+------------------------------------------------------------------+
//| Tamaño: la operación debe caber en los frenos aunque salte el SL |
//+------------------------------------------------------------------+
//--- Dinero que aún pueden perder las posiciones abiertas. -1 = alguna sin stop
double RiesgoAbierto()
  {
   double total=0.0;
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      ulong tk=PositionGetTicket(i);
      if(tk==0)
         continue;
      double sl=PositionGetDouble(POSITION_SL),g=0.0;
      if(sl<=0.0)
         return(-1.0);
      ENUM_ORDER_TYPE t=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
      if(!OrderCalcProfit(t,PositionGetString(POSITION_SYMBOL),PositionGetDouble(POSITION_VOLUME),
                          PositionGetDouble(POSITION_PRICE_CURRENT),sl,g))
         return(-1.0);
      if(g<0.0)
         total-=g;
     }
   return(total);
  }

//--- Dinero a arriesgar sin poder tocar el suelo. 0 = no cabe ni la cuarta parte de lo normal
double RiesgoQueCabe(const double suelo,const double abierto,const double pct)
  {
   double deseado=pct/100.0*gC.inicial;
   //--- 10% de reserva para deslizamiento
   double riesgo=MathMin(deseado,(AccountInfoDouble(ACCOUNT_EQUITY)-abierto-suelo)/1.1);
   return(riesgo<MathMin(0.25*deseado,0.003*gC.inicial) ? 0.0 : riesgo);
  }

//--- El diario del Nasdaq no pasa del 1,5%: deja sitio a la rotura, que opera en el mismo símbolo
double RiesgoDiarioPct()
  {
   return(EsOro() ? gR.riesgo : MathMin(1.5,gR.riesgo));
  }

double CalcularLotes(const int dir,const double precio,const double sl,const int nivel)
  {
   double abierto=RiesgoAbierto();
   if(abierto<0.0)
      return(0.0);
   bool diario=(nivel==SENAL_DIARIO),noche=(nivel==SENAL_NOCHE);
   double pct=(diario ? RiesgoDiarioPct() : gR.riesgo);
   if(noche && EsOro())
      pct=MathMin(1.5,pct);        // la ventaja de noche es menos segura en el oro
   //--- la rotura con el diario ya comprado en el mismo símbolo: los dos stops juntos no pueden pasar
   //--- del 90% de la pérdida diaria de la firma
   ulong tk;
   if(!diario && !noche && gDiario && BuscarPosicion(InpMagico+1,tk))
      pct=MathMin(pct,0.9*gR.diaria-RiesgoDiarioPct());
   if(pct<=0.0)
      return(0.0);
   double riesgo=RiesgoQueCabe(MathMax(SueloDiario(true),SueloTotal(true)),abierto,pct);
   //--- con posiciones de varios días, los stops a la vez pueden sumar más que el freno del día: de eso
   //--- se ocupa el freno, que cierra todo. La pérdida total sí debe aguantar todos los stops juntos
   if(gDiario && !noche)
      riesgo=MathMin(RiesgoQueCabe(SueloDiario(true),0.0,pct),RiesgoQueCabe(SueloTotal(true),abierto,pct));
   if(riesgo<=0.0)
      return(0.0);
   ENUM_ORDER_TYPE tipo=(dir>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
   double g=0.0,margen=0.0;
   if(!OrderCalcProfit(tipo,_Symbol,1.0,precio,sl,g) || g>=0.0)
      return(0.0);
   double porLote=-g+InpComisionLote;
   double vMin=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),vMax=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double paso=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(paso<=0.0)
      return(0.0);
   double lotes=MathMin(riesgo/porLote,vMax);
   if(!OrderCalcMargin(tipo,_Symbol,1.0,precio,margen))
      return(0.0);
   if(margen>0.0)
      lotes=MathMin(lotes,0.5*AccountInfoDouble(ACCOUNT_MARGIN_FREE)/margen);
   lotes=MathFloor(lotes/paso+1e-9)*paso;
   gLoteGrande=(lotes<vMin && riesgo>=0.9*pct/100.0*gC.inicial);
   if(lotes<vMin)
      return(0.0);
   return(NormalizeDouble(lotes,8));
  }

double Ajustar(const double p)
  {
   double t=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(t<=0.0)
      t=_Point;
   return(NormalizeDouble(MathRound(p/t)*t,_Digits));
  }

//+------------------------------------------------------------------+
//| Noticias de alto impacto                                         |
//+------------------------------------------------------------------+
string MonedasNoticias()
  {
   if(InpMonedas!="")
      return(InpMonedas);
   string base=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE),fin=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT);
   string t="USD";
   if(fin!="USD" && fin!="")
      t+=","+fin;
   if(base!="USD" && base!=fin && StringLen(base)==3)
      t+=","+base;
   return(t);
  }

bool LeerNoticias()
  {
   datetime ahora=TimeTradeServer();
   if(gNoticiasOk && ahora-gNoticiasLeidas<900)
      return(true);
   if(!gNoticiasOk && gNoticiasLeidas!=0 && ahora-gNoticiasLeidas<60)
      return(false);
   gNoticiasLeidas=ahora;
   gNoticiasOk=false;
   datetime lista[];
   string mon[];
   int nm=StringSplit(MonedasNoticias(),(ushort)',',mon);
   for(int i=0; i<nm; i++)
     {
      MqlCalendarValue v[];
      ResetLastError();
      CalendarValueHistory(v,ahora-7200,ahora+86400,NULL,mon[i]);
      int err=GetLastError();
      if(err!=0 && err!=5402)      // 5402 = no hay eventos en ese tramo
         return(false);
      for(int j=0; j<ArraySize(v); j++)
        {
         MqlCalendarEvent e;
         if(!CalendarEventById(v[j].event_id,e) || e.importance!=CALENDAR_IMPORTANCE_HIGH)
            continue;
         int k=ArraySize(lista);
         ArrayResize(lista,k+1);
         lista[k]=v[j].time;
        }
     }
   ArrayResize(gNoticias,ArraySize(lista));
   for(int i=0; i<ArraySize(lista); i++)
      gNoticias[i]=lista[i];
   gNoticiasOk=true;
   return(true);
  }

//--- siFalla: respuesta si el calendario no contesta. Para entrar, true (ante la duda, no
//--- entrar). Con posición abierta, false: se decide con la última lista leída (24 h vista).
bool HayNoticia(const int antes,const int despues,const bool siFalla)
  {
   if((bool)MQLInfoInteger(MQL_TESTER))
      return(false);
   if(!LeerNoticias() && siFalla)
      return(true);
   datetime ahora=TimeTradeServer();
   for(int i=0; i<ArraySize(gNoticias); i++)
      if(ahora>=gNoticias[i]-antes && ahora<=gNoticias[i]+despues)
         return(true);
   return(false);
  }

//+------------------------------------------------------------------+
//| Panel                                                            |
//+------------------------------------------------------------------+
void Panel()
  {
   if((bool)MQLInfoInteger(MQL_TESTER) && !(bool)MQLInfoInteger(MQL_VISUAL_MODE))
      return;
   if(TimeCurrent()==gUltimoPanel)
      return;
   gUltimoPanel=TimeCurrent();
   double eq=AccountInfoDouble(ACCOUNT_EQUITY),ini=MathMax(gC.inicial,1.0);
   string estado="activo";
   if(gBloqueo!=LIBRE)
      estado="PARADO: "+gMotivo;
   else if(AccountInfoDouble(ACCOUNT_BALANCE)<=0.0)
      estado="SIN CUENTA: conecta tu cuenta en MetaTrader";
   else if(HoraNYMal())
      estado=StringFormat("HORA MAL: pon InpHoraNY en %d para este bróker (no operará hasta entonces)",HoraRealNY());
   else if(PositionsTotal()==0 && RiesgoQueCabe(SueloTotal(true),0.0,gR.riesgo)<=0.0)
      estado="SIN MARGEN: demasiado cerca del freno total, no abrirá más operaciones";
   string t="TRES NIVELES  "+estado+"\n";
   t+=StringFormat("Hoy %+.2f%%   freno del bot en %.2f   límite de la firma en %.2f\n",
                   (eq-gC.base)/ini*100.0,SueloDiario(true),SueloDiario(false));
   t+=StringFormat("Total %+.2f%%   freno del bot en %.2f   límite de la firma en %.2f\n",
                   (eq-gC.inicial)/ini*100.0,SueloTotal(true),SueloTotal(false));
   if(gR.objetivo>0.0)
      t+=StringFormat("Objetivo %.1f%%   ",gR.objetivo);
   if(gR.cobro>0.0)
      t+=StringFormat("Parar a cobrar en %.2f   ",MetaCobro());
   t+=StringFormat("Días operados %d de %d   Operaciones hoy %d de %d\n",
                   gC.diasOperados,gR.diasMin,gC.opsHoy,InpMaxOpsDia);
   if(gLoteGrande)
      t+="CUENTA PEQUEÑA: el lote mínimo arriesga más de lo permitido; esa señal no se opera\n";
   t+="Noche: "+gNocheTexto+"\n";
   if(InpDiario)
      t+="Diario: "+gDiarioTexto+"\n";
   if(EsOro() && InpEstrategia==ROTURA)
      t+="Rotura: en el oro no se usa";
   else if(gDia.valido && InpEstrategia==ROTURA)
      t+=TextoRotura(gDia,TimeCurrent());
   else if(gDia.valido)
     {
      int h1=TendenciaH1(_Symbol,TimeCurrent());
      for(int n=1; n<=3; n++)
        {
         double p=(n==1 ? gDia.L1 : (n==2 ? gDia.L2 : gDia.L3));
         t+=StringFormat("L%d  %s  %s\n",n,DoubleToString(p,_Digits),TextoSesgo(SesgoNivel(gDia,n,h1)));
        }
     }
   else
      t+="Cargando historial diario...\n";
   Comment(t);
  }
//+------------------------------------------------------------------+
