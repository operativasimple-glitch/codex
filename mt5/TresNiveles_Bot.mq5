//+------------------------------------------------------------------+
//| TresNiveles_Bot.mq5                                              |
//| Opera el rechazo de tres niveles diarios (apertura y ±1 sigma)   |
//| con sesgo direccional y un control de riesgo para cuentas de     |
//| prop firm: pérdida diaria, pérdida máxima, objetivo, noticias y  |
//| cierre diario. Sin martingala, sin grid, siempre con stop.       |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.00"
#property description "Rechazo en L1/L2/L3 con sesgo y reglas de prop firm. Prueba siempre en demo antes."

#include <Trade\Trade.mqh>

enum ENUM_CUENTA
  {
   FTMO_2STEP_FASE1,     // FTMO 2-Step - Fase 1 (objetivo 10%, diaria 5%, total 10%)
   FTMO_2STEP_FASE2,     // FTMO 2-Step - Fase 2 (objetivo 5%, diaria 5%, total 10%)
   FTMO_2STEP_FONDEADA,  // FTMO 2-Step - Fondeada (sin objetivo, cierra antes de noticias)
   FTMO_1STEP,           // FTMO 1-Step (objetivo 10%, diaria 3%, total 10% móvil)
   PERSONALIZADA         // Otra firma: usar los valores de "Personalizada"
  };

input group "=== Prop firm ==="
input ENUM_CUENTA InpCuenta          = FTMO_2STEP_FASE1; // Tipo de cuenta
input double      InpBalanceInicial  = 0;     // Balance inicial (0 = detectarlo del historial)
input group "=== Personalizada (solo si la eliges arriba) ==="
input double      InpObjetivo        = 8.0;   // Objetivo de beneficio % (0 = sin objetivo)
input double      InpPerdidaDiaria   = 5.0;   // Pérdida diaria máxima de la firma %
input double      InpPerdidaTotal    = 10.0;  // Pérdida total máxima de la firma %
input bool        InpTotalMovil      = false; // La pérdida total sube con el balance (trailing)
input int         InpDiasMinimos     = 3;     // Días mínimos de operativa
input int         InpHoraReinicio    = 0;     // Hora del servidor en que se reinicia el día
input double      InpTopeDia         = 0;     // Parar el día al ganar este % (0 = no)
input bool        InpCerrarNoticias  = false; // Cerrar posiciones antes de noticias
input group "=== Frenos propios (saltan antes que los de la firma) ==="
input double      InpRiesgo          = 0.5;   // Riesgo por operación, % del balance inicial
input double      InpFrenoDiario     = 2.0;   // Parar el día al perder este %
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
input double      InpBreakEven       = 1.0;   // Mover el stop a la entrada al ganar X veces el riesgo (0 = no)
input double      InpMaxSpread       = 10.0;  // Spread máximo, % de la distancia al stop
input double      InpComisionLote    = 0;     // Comisión ida y vuelta por lote (moneda de la cuenta)
input int         InpDesviacion      = 30;    // Deslizamiento máximo (puntos)
input long        InpMagico          = 330011;// Número mágico

//+------------------------------------------------------------------+
//| >>> MOTOR DE NIVELES (bloque idéntico en el bot y el indicador)  |
//+------------------------------------------------------------------+
input group "=== Niveles ==="
input int    InpDiasSigma  = 20;    // Días para medir la volatilidad (sigma)
input double InpMultSigma  = 1.0;   // Distancia de L1 y L2 a la apertura (en sigmas)
input double InpMediaZona  = 0.04;  // Semiancho de cada zona (en sigmas)
input group "=== Sesgo direccional ==="
input bool   InpUsarSesgo  = true;  // Operar solo a favor del sesgo del nivel
input int    InpEmaD1      = 20;    // EMA de tendencia en D1
input int    InpEmaH1      = 100;   // EMA de tendencia en H1
input group "=== Señal de rechazo ==="
input bool   InpOperarL1   = true;  // Dar señales en L1 (apertura + sigma)
input bool   InpOperarL2   = true;  // Dar señales en L2 (apertura - sigma)
input bool   InpOperarL3   = true;  // Dar señales en L3 (apertura, valor justo)
input int    InpMaxSenales = 1;     // Máximo de señales por nivel y día
input double InpEstiron    = 0.5;   // Recorrido previo mínimo para operar L3 (en sigmas)
input double InpColchonSL  = 0.10;  // Colchón del stop más allá de la zona (en sigmas)
input double InpMinRR      = 1.0;   // Beneficio/riesgo mínimo
input int    InpHoraInicio = 3;     // Primera hora para entrar (hora del servidor)
input int    InpHoraFin    = 21;    // No entrar desde esta hora (hora del servidor)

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
  };

struct SSenal
  {
   int               nivel;      // 1, 2 o 3 (0 = no hay señal)
   int               dir;        // +1 compra, -1 venta
   double            sl;
   double            tp;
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

//--- Analiza UNA vela cerrada. Hay que pasarlas en orden desde el inicio del día.
bool ProcesarVela(const string sym,const int segundos,SDia &d,const MqlRates &b,SSenal &s)
  {
   s.nivel=0;
   s.dir=0;
   s.sl=0.0;
   s.tp=0.0;
   s.sesgo=0;
   if(!d.valido)
      return(false);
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
   int               diasMin;
   int               horaReinicio;
   double            topeDia;
   bool              cerrarNoticias;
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
  };

enum ENUM_BLOQUEO { LIBRE=0, BLOQ_DIA=1, BLOQ_PERDIDA=2, BLOQ_OBJETIVO=3 };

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

//+------------------------------------------------------------------+
//| Arranque                                                         |
//+------------------------------------------------------------------+
int OnInit()
  {
   CargarReglas();
   if(PeriodSeconds(InpMarco)>3600 || InpRiesgo<=0.0 || InpRiesgo>2.0 ||
      gR.diaria<=0.0 || gR.total<=0.0 || InpFrenoDiario<=0.0 || InpFrenoTotal<=0.0 ||
      InpHoraFin>InpHoraCierre || gR.horaReinicio<0 || gR.horaReinicio>23)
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
   ProcesarNuevasVelas();
   Panel();
  }

//+------------------------------------------------------------------+
//| Reglas de la firma                                               |
//+------------------------------------------------------------------+
void CargarReglas()
  {
   gR.objetivo=InpObjetivo;
   gR.diaria=InpPerdidaDiaria;
   gR.total=InpPerdidaTotal;
   gR.movil=InpTotalMovil;
   gR.diasMin=InpDiasMinimos;
   gR.horaReinicio=InpHoraReinicio;
   gR.topeDia=InpTopeDia;
   gR.cerrarNoticias=InpCerrarNoticias;
   if(InpCuenta==PERSONALIZADA)
      return;
   //--- FTMO: el día cambia a medianoche CE(S)T = 01:00 del servidor
   gR.objetivo=10.0;
   gR.diaria=5.0;
   gR.total=10.0;
   gR.movil=false;
   gR.diasMin=4;
   gR.horaReinicio=1;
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
   if(InpCuenta==FTMO_1STEP)
     {
      gR.diaria=3.0;
      gR.movil=true;
      gR.diasMin=0;
      gR.topeDia=3.0;             // regla del mejor día (máx. 50% del beneficio)
     }
  }

//+------------------------------------------------------------------+
//| Cuenta: balance inicial, referencia diaria y contadores          |
//+------------------------------------------------------------------+
string Clave(const string nombre)
  {
   return("TN_"+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+"_"+nombre);
  }

datetime InicioDiaFirma(const datetime t)
  {
   long d=(long)gR.horaReinicio*3600;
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

   double saldo=0.0,deposito=0.0,maximo=0.0,saldoInicioHoy=0.0;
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
         if(tipo!=DEAL_TYPE_BUY && tipo!=DEAL_TYPE_SELL)
           {
            if(!hayOperaciones && tipo==DEAL_TYPE_BALANCE)
               deposito+=neto;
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
  }

//--- Suelos de equity. "propio" = freno del bot; si no, límite real de la firma
double SueloDiario(const bool propio)
  {
   double pct=(propio ? MathMin(InpFrenoDiario,0.8*gR.diaria) : gR.diaria);
   return(gC.base-pct/100.0*MathMin(gC.inicial,gC.base));
  }

double SueloTotal(const bool propio)
  {
   double pct=(propio ? MathMin(InpFrenoTotal,0.9*gR.total) : gR.total);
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
   else
      GlobalVariableSet(Clave("total"),(double)b);
   GlobalVariablesFlush();
   Print("Tres Niveles: BLOQUEADO - ",motivo);
   if(!(bool)MQLInfoInteger(MQL_TESTER))
      Alert("Tres Niveles: ",motivo);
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
   if(gBloqueo==LIBRE)
      LeerBloqueos();              // puede haberlo puesto el bot de otro gráfico
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0.0)
      return;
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
         CerrarPosiciones(InpCerrarTodo);
      if(PositionsTotal()==0 && AccountInfoDouble(ACCOUNT_BALANCE)>=meta)
         Bloquear(BLOQ_OBJETIVO,"objetivo de beneficio alcanzado");
     }
   if(gBloqueo!=LIBRE)
      CerrarPosiciones(InpCerrarTodo);
  }

//--- Cierra con espera creciente entre intentos (mercado cerrado, recotizaciones)
void CerrarPosiciones(const bool todaLaCuenta)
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
      bool mia=(PositionGetInteger(POSITION_MAGIC)==InpMagico && PositionGetString(POSITION_SYMBOL)==_Symbol);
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
bool BuscarPosicion(const bool soloMia,ulong &ticket)
  {
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      ticket=PositionGetTicket(i);
      if(ticket==0 || PositionGetString(POSITION_SYMBOL)!=_Symbol)
         continue;
      if(!soloMia || PositionGetInteger(POSITION_MAGIC)==InpMagico)
         return(true);
     }
   ticket=0;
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
   if(!BuscarPosicion(true,tk))
      return;
   if(HoraDeCerrar((datetime)PositionGetInteger(POSITION_TIME)) ||
      (gR.cerrarNoticias && InpMinNoticias>0 && HayNoticia(InpMinNoticias*60,InpMinNoticias*60,false)))
     {
      CerrarPosiciones(false);
      return;
     }
   if(InpBreakEven<=0.0)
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
         if(!gArranque && i==n-1 && TimeCurrent()-cierre<seg)
            Entrar(s);
        }
     }
   gVelaActual=actual;
   gArranque=false;
  }

void Descartar(const SSenal &s,const string motivo)
  {
   Print("Tres Niveles: señal L",s.nivel,(s.dir>0 ? " compra" : " venta")," descartada: ",motivo);
  }

void Entrar(const SSenal &s)
  {
   if(gBloqueo!=LIBRE)
     { Descartar(s,gMotivo); return; }
   if(!(bool)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !(bool)MQLInfoInteger(MQL_TRADE_ALLOWED) ||
      !(bool)AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
     { Descartar(s,"el trading automático está desactivado"); return; }
   ulong tk;
   if(BuscarPosicion(false,tk))
     { Descartar(s,"ya hay una posición en el símbolo"); return; }
   //--- FTMO prohíbe abrir en las 2 horas previas a un cierre de mercado de 2 horas o más
   long queda=HastaCierre();
   if(queda!=-1 && queda<=7260)
     { Descartar(s,"faltan menos de 2 horas para el cierre del mercado"); return; }
   ReconstruirCuenta();
   if(gC.opsHoy>=InpMaxOpsDia)
     { Descartar(s,"máximo de operaciones del día"); return; }
   if(gC.perdidasHoy>=InpMaxPerdidasDia)
     { Descartar(s,"máximo de pérdidas del día"); return; }
   if(InpMinNoticias>0 && HayNoticia(InpMinNoticias*60,InpMinNoticias*60,true))
     { Descartar(s,"noticia de alto impacto cerca (o calendario no disponible)"); return; }

   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q) || q.ask<=0.0 || q.bid<=0.0)
     { Descartar(s,"sin precio"); return; }
   double precio=(s.dir>0 ? q.ask : q.bid);
   double sl=Ajustar(s.sl),tp=Ajustar(s.tp);
   double dSL=(precio-sl)*s.dir,dTP=(tp-precio)*s.dir;
   double minimo=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point+(q.ask-q.bid);
   if(dSL<=minimo || dTP<=minimo)
     { Descartar(s,"stop u objetivo demasiado cerca"); return; }
   if(q.ask-q.bid>InpMaxSpread/100.0*dSL)
     { Descartar(s,"spread demasiado alto"); return; }

   double lotes=CalcularLotes(s.dir,precio,sl);
   if(lotes<=0.0)
     { Descartar(s,"no cabe en el riesgo permitido"); return; }
   string nota="3N L"+IntegerToString(s.nivel);
   bool ok=(s.dir>0 ? trade.Buy(lotes,_Symbol,precio,sl,tp,nota) : trade.Sell(lotes,_Symbol,precio,sl,tp,nota));
   uint rc=trade.ResultRetcode();
   if(!ok || (rc!=TRADE_RETCODE_DONE && rc!=TRADE_RETCODE_PLACED && rc!=TRADE_RETCODE_DONE_PARTIAL))
      Print("Tres Niveles: orden rechazada: ",trade.ResultRetcodeDescription());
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

double CalcularLotes(const int dir,const double precio,const double sl)
  {
   double abierto=RiesgoAbierto();
   if(abierto<0.0)
      return(0.0);
   double deseado=InpRiesgo/100.0*gC.inicial;
   double suelo=MathMax(SueloDiario(true),SueloTotal(true));
   //--- 10% de reserva para deslizamiento
   double cabe=(AccountInfoDouble(ACCOUNT_EQUITY)-abierto-suelo)/1.1;
   double riesgo=MathMin(deseado,cabe);
   if(riesgo<0.25*deseado)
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
   string t="TRES NIVELES  "+(gBloqueo==LIBRE ? "activo" : "PARADO: "+gMotivo)+"\n";
   t+=StringFormat("Hoy %+.2f%%   freno del bot en %.2f   límite de la firma en %.2f\n",
                   (eq-gC.base)/ini*100.0,SueloDiario(true),SueloDiario(false));
   t+=StringFormat("Total %+.2f%%   freno del bot en %.2f   límite de la firma en %.2f\n",
                   (eq-gC.inicial)/ini*100.0,SueloTotal(true),SueloTotal(false));
   if(gR.objetivo>0.0)
      t+=StringFormat("Objetivo %.1f%%   ",gR.objetivo);
   t+=StringFormat("Días operados %d de %d   Operaciones hoy %d de %d\n",
                   gC.diasOperados,gR.diasMin,gC.opsHoy,InpMaxOpsDia);
   if(gDia.valido)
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
