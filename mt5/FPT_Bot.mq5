//+------------------------------------------------------------------+
//| FPT_Bot.mq5 - Fair Price Theory (teoría del precio justo)         |
//| Nasdaq (NAS100 / US100), gráfico de 1 minuto. Riesgo alto, 1:1.   |
//|                                                                   |
//| Precio justo = apertura de las 9:30 y de las 14:00 de Nueva York. |
//|  Empuje: del minuto 3 al 15, a favor del alejamiento.             |
//|  Vuelta: del 15 al 90 (al 60 por la tarde), de regreso al precio. |
//| Entra cuando una vela de 1 minuto cierra fuera de las 5 velas     |
//| anteriores con poca mecha en contra (20% o menos).                |
//| Stop según la volatilidad: 16,5, 25 o 50 puntos.                  |
//+------------------------------------------------------------------+
#property copyright "Uso personal"
#property version   "1.00"
#include <Trade/Trade.mqh>

enum ENUM_MODO
  {
   SOLO_EMPUJE,   // Solo empuje (lo que mejor salió en las pruebas)
   FPT_COMPLETA,  // FPT completa: empuje y vuelta
   SOLO_VUELTA    // Solo vuelta al precio justo
  };
input group "=== Estrategia ==="
input ENUM_MODO InpModo         = SOLO_EMPUJE; // Qué operaciones hace
input double    InpRR           = 1.0;   // Objetivo en veces el stop (1 = 1:1; el original usa 1,5)
input bool      InpTarde        = true;  // Operar también a las 14:00
input int       InpEstructura   = 5;     // Velas anteriores que tiene que romper
input double    InpMecha        = 20;    // Mecha en contra máxima, % de la vela
input double    InpEscala       = 1.0;   // Tamaño de los stops (1 = Nasdaq)
input group "=== Riesgo y límites de la cuenta (en % del balance inicial) ==="
input double    InpRiesgo       = 2.2;   // Riesgo por operación
input double    InpObjetivo     = 10.0;  // Meta: al llegar para (0 = sin meta)
input double    InpDiaria       = 5.0;   // Pérdida diaria máxima de la firma
input double    InpTotal        = 10.0;  // Pérdida total máxima de la firma
input bool      InpTotalMovil   = false; // La pérdida total se mide desde el máximo
input int       InpMaxPerdidas  = 2;     // Pérdidas al día para parar
input int       InpMaxOps       = 10;    // Operaciones al día como mucho
input group "=== Ejecución ==="
input double    InpMaxSpread    = 12;    // Spread máximo, % del stop
input int       InpNoticias     = 2;     // Minutos sin entrar antes y después de una noticia fuerte de EE. UU. (0 = no mirar)
input int       InpAdelantoNY   = 7;     // Solo en el probador: horas que el servidor va por delante de Nueva York
input long      InpMagico       = 440022;// Número mágico

//--- FUNCIONES
CTrade   gT;
datetime gVela=0;        // última vela de 1 minuto procesada
long     gAdelanto=0;    // segundos del servidor por delante de Nueva York
double   gInicial=0,gPico=0,gHoy=0,gSuma=0;
int      gOpsHoy=0,gPerdHoy=0,gOps=0,gGana=0;
string   gEstado="Esperando";

int OnInit()
  {
   if(InpRR<=0 || InpRiesgo<=0 || InpEstructura<1 || InpEscala<=0 || InpDiaria<=0 || InpTotal<=0)
     {
      Print("Revisa los parámetros: hay un valor que no puede ser cero.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   gT.SetExpertMagicNumber((ulong)InpMagico);
   gT.SetDeviationInPoints(100);
   gT.SetTypeFillingBySymbol(_Symbol);
   Adelanto();
   Cuenta();
   EventSetTimer(5);
   Print("FPT listo en ",_Symbol,". Hora de Nueva York: ",Reloj(MinutoNY(TimeTradeServer())),". Balance inicial ",DoubleToString(gInicial,2));
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   Comment("");
  }

void OnTimer()
  {
   Vigilar();
   Panel();
  }

void OnTick()
  {
   Vigilar();
   datetime t=iTime(_Symbol,PERIOD_M1,0);
   if(t==0 || t==gVela)
      return;
   bool primera=(gVela==0);
   gVela=t;
   if(!primera)
      Vela();
  }

//--- Horas que el servidor va por delante de Nueva York, con sus cambios de hora
void Adelanto()
  {
   if((bool)MQLInfoInteger(MQL_TESTER))
     {
      gAdelanto=(long)InpAdelantoNY*3600;
      return;
     }
   datetime gmt=TimeGMT();
   MqlDateTime f;
   TimeToStruct(gmt,f);
   int domingo=f.day-f.day_of_week;
   bool verano=(f.mon>3 && f.mon<11) || (f.mon==3 && domingo>=8) || (f.mon==11 && domingo<1);
   gAdelanto=(long)MathRound((double)(TimeTradeServer()-gmt)/1800.0)*1800+(verano ? 4 : 5)*3600;
  }

int MinutoNY(const datetime t)
  {
   long s=((long)t-gAdelanto)%86400;
   return((int)(s/60));
  }

long DiaNY(const datetime t)
  {
   return(((long)t-gAdelanto)/86400);
  }

string Reloj(const int m)
  {
   return(StringFormat("%d:%02d",m/60,m%60));
  }

//--- Balance inicial, máximo y resultado de hoy, sacados del historial: un reinicio no pierde nada
void Cuenta()
  {
   gInicial=0;
   gPico=0;
   gHoy=0;
   gSuma=0;
   gOpsHoy=0;
   gPerdHoy=0;
   gOps=0;
   gGana=0;
   double saldo=0;
   bool opero=false;
   long hoy=DiaNY(TimeCurrent());
   if(HistorySelect(0,TimeCurrent()+86400))
     {
      int n=HistoryDealsTotal();
      for(int i=0; i<n; i++)
        {
         ulong k=HistoryDealGetTicket(i);
         double g=HistoryDealGetDouble(k,DEAL_PROFIT)+HistoryDealGetDouble(k,DEAL_COMMISSION)+HistoryDealGetDouble(k,DEAL_SWAP)+HistoryDealGetDouble(k,DEAL_FEE);
         long tipo=HistoryDealGetInteger(k,DEAL_TYPE);
         saldo+=g;
         if(tipo==DEAL_TYPE_BALANCE || tipo==DEAL_TYPE_CREDIT)
           {
            if(!opero)
               gInicial=saldo;
            continue;
           }
         opero=true;
         gPico=MathMax(gPico,saldo);
         bool deHoy=(DiaNY((datetime)HistoryDealGetInteger(k,DEAL_TIME))==hoy);
         if(deHoy)
            gHoy+=g;
         if(HistoryDealGetInteger(k,DEAL_MAGIC)!=InpMagico)
            continue;
         if(HistoryDealGetInteger(k,DEAL_ENTRY)==DEAL_ENTRY_IN)
           {
            gOps++;
            if(deHoy)
               gOpsHoy++;
            continue;
           }
         gSuma+=g;
         if(g>0)
            gGana++;
         else
            if(deHoy)
               gPerdHoy++;
        }
     }
   if(gInicial<=0)
      gInicial=AccountInfoDouble(ACCOUNT_BALANCE);
   gPico=MathMax(gPico,gInicial);
  }

bool Abierta(ulong &ticket)
  {
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      ulong k=PositionGetTicket(i);
      if(k>0 && PositionGetInteger(POSITION_MAGIC)==InpMagico && PositionGetString(POSITION_SYMBOL)==_Symbol)
        {
         ticket=k;
         return(true);
        }
     }
   return(false);
  }

//--- No deja nada abierto al cierre de la bolsa
void Vigilar()
  {
   ulong k=0;
   if(!Abierta(k))
      return;
   int m=MinutoNY(TimeCurrent());
   if(m<955 && m>=565)
      return;
   if(gT.PositionClose(k))
      Print("Cierro la operación: termina la sesión.");
  }

//--- Volatilidad de 14 velas de 1 minuto (Wilder), en puntos
double Atr(const MqlRates &v[],const int n)
  {
   double a=0;
   for(int i=0; i<n; i++)
     {
      double tr=v[i].high-v[i].low;
      if(i>0)
         tr=MathMax(v[i].high,v[i-1].close)-MathMin(v[i].low,v[i-1].close);
      a=(i==0 ? tr : a+(tr-a)/14.0);
     }
   return(a);
  }

//--- Señal en la última vela cerrada: +1 compra, -1 venta, 0 nada
int Senal(const MqlRates &v[],const int n,string &tipo)
  {
   int k=n-1;
   int m=MinutoNY(v[k].time);
   int ini=(m>=840 ? 840 : 570);
   int dur=m-ini;
   if(dur<0 || dur>=(ini==570 ? 90 : 60) || (ini==840 && !InpTarde))
      return(0);
   double justo=0;
   long dia=DiaNY(v[k].time);
   for(int i=k; i>=0 && DiaNY(v[i].time)==dia; i--)
      if(MinutoNY(v[i].time)==ini)
         justo=v[i].open;
   if(justo<=0 || k<InpEstructura+1)
      return(0);
   double o=v[k].open,h=v[k].high,l=v[k].low,c=v[k].close;
   int s=(c>o ? 1 : (c<o ? -1 : 0));
   if(s==0 || h<=l || (s>0 ? o-l : h-o)>InpMecha/100.0*(h-l))
      return(0);
   for(int i=k-InpEstructura; i<k; i++)
      if(s>0 ? c<=v[i].high : c>=v[i].low)
         return(0);
   if(dur<15)
     {
      tipo="empuje";
      return(dur>=3 && s*(c-justo)>0 && InpModo!=SOLO_VUELTA ? s : 0);
     }
   tipo="vuelta";
   return(s*(justo-c)>0 && InpModo!=SOLO_EMPUJE ? s : 0);
  }

//--- Riesgo que cabe, en %. 0 = hoy no se opera (o se acabó)
double Riesgo()
  {
   double bal=AccountInfoDouble(ACCOUNT_BALANCE);
   double ganado=(bal-gInicial)/gInicial*100.0;
   double hoy=gHoy/gInicial*100.0;
   double suelo=(InpTotalMovil ? (gPico-gInicial)/gInicial*100.0 : 0.0)-InpTotal;
   if(InpObjetivo>0 && ganado>=InpObjetivo)
     {
      gEstado="META CONSEGUIDA. No opero más.";
      return(0);
     }
   double r=InpRiesgo;
   if(InpObjetivo>0)
      r=MathMin(r,MathMax(0.3,(InpObjetivo-ganado+0.15)/InpRR)); // a un paso de la meta, el mínimo
   r=MathMin(r,(ganado-suelo)-0.4);
   if(r<0.3)
     {
      gEstado="PARADO: casi sin margen de pérdida total.";
      return(0);
     }
   if(gPerdHoy>=InpMaxPerdidas || gOpsHoy>=InpMaxOps || -hoy+r>InpDiaria-0.3)
     {
      gEstado="Por hoy ya está. Mañana sigue.";
      return(0);
     }
   gEstado="Buscando señal";
   return(r);
  }

//--- ¿Hay una noticia fuerte de EE. UU. cerca? El calendario no funciona en el probador
bool Noticia()
  {
   if(InpNoticias<=0 || (bool)MQLInfoInteger(MQL_TESTER))
      return(false);
   MqlCalendarValue v[];
   datetime t=TimeTradeServer();
   if(!CalendarValueHistory(v,t-InpNoticias*60,t+InpNoticias*60,NULL,"USD"))
      return(false);
   for(int i=0; i<ArraySize(v); i++)
     {
      MqlCalendarEvent e;
      if(CalendarEventById(v[i].event_id,e) && e.importance==CALENDAR_IMPORTANCE_HIGH)
         return(true);
     }
   return(false);
  }

void Vela()
  {
   Adelanto();
   Cuenta();
   MqlRates v[];
   int n=CopyRates(_Symbol,PERIOD_M1,1,200,v);
   ulong k=0;
   if(n<60 || Abierta(k))
      return;
   double r=Riesgo();
   if(r<=0)
      return;
   string tipo="";
   int s=Senal(v,n,tipo);
   if(s==0)
      return;
   if(Noticia())
     {
      Print("Señal de ",tipo," descartada: noticia importante.");
      return;
     }
   double a=Atr(v,n)/InpEscala;
   double sl=(a>20 ? 50.0 : (a>=7 ? 25.0 : 16.5))*InpEscala;
   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q) || q.ask-q.bid>InpMaxSpread/100.0*sl)
     {
      Print("Señal de ",tipo," descartada: spread de ",DoubleToString(q.ask-q.bid,2)," puntos.");
      return;
     }
   double px=(s>0 ? q.ask : q.bid);
   double lotes=Lotes(s,px,sl,gInicial*r/100.0);
   if(lotes<=0)
      return;
   double stop=Redondo(px-s*sl),obj=Redondo(px+s*sl*InpRR);
   bool ok=(s>0 ? gT.Buy(lotes,_Symbol,px,stop,obj,"FPT "+tipo) : gT.Sell(lotes,_Symbol,px,stop,obj,"FPT "+tipo));
   string txt=(s>0 ? "Compra" : "Venta");
   txt=txt+StringFormat(" de %s, %.2f lotes a %.2f. Stop %.2f, objetivo %.2f. Riesgo %.1f%%",tipo,lotes,px,stop,obj,r);
   if(!ok)
      txt="NO ha entrado ("+gT.ResultRetcodeDescription()+"): "+txt;
   Print(txt);
   if((bool)TerminalInfoInteger(TERMINAL_NOTIFICATIONS_ENABLED))
      SendNotification("FPT. "+txt);
  }

double Redondo(const double p)
  {
   double t=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   return(NormalizeDouble(t>0 ? MathRound(p/t)*t : p,_Digits));
  }

double Lotes(const int s,const double px,const double sl,const double dinero)
  {
   double g=0,m=0;
   ENUM_ORDER_TYPE tipo=(s>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
   if(!OrderCalcProfit(tipo,_Symbol,1.0,px,px-s*sl,g) || g>=0)
     {
      Print("No puedo calcular el tamaño en ",_Symbol);
      return(0);
     }
   double lo=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),hi=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),paso=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double x=dinero/-g;
   if(OrderCalcMargin(tipo,_Symbol,1.0,px,m) && m>0)
      x=MathMin(x,0.9*AccountInfoDouble(ACCOUNT_MARGIN_FREE)/m);
   x=MathMin(MathFloor(x/paso+1e-9)*paso,hi);
   if(x<lo-1e-9)
     {
      Print("El lote mínimo arriesga más de lo permitido: no entro.");
      return(0);
     }
   return(NormalizeDouble(x,2));
  }

void Panel()
  {
   Cuenta();
   ulong k=0;
   double bal=AccountInfoDouble(ACCOUNT_BALANCE);
   string t="FPT | Nueva York "+Reloj(MinutoNY(TimeTradeServer()))+"\n";
   t=t+StringFormat("Cuenta %+.2f%%   Hoy %+.2f%%\n",(bal-gInicial)/gInicial*100.0,gHoy/gInicial*100.0);
   t=t+StringFormat("%d operaciones, %d ganadas, resultado %+.2f\n",gOps,gGana,gSuma);
   if(Abierta(k))
      t=t+"Operación abierta";
   else
      t=t+gEstado;
   Comment(t);
  }
