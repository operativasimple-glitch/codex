//+------------------------------------------------------------------+
//| TresNiveles_Indicador.mq5                                        |
//| Dibuja L1 / L2 / L3 (apertura del día ± 1 sigma), el sesgo de    |
//| cada nivel y las señales de rechazo. No opera. No repinta: usa   |
//| solo velas cerradas.                                             |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.00"
#property description "Tres niveles diarios (apertura y ±1 sigma), sesgo por nivel y flechas de rechazo."
#property indicator_chart_window
#property indicator_buffers 5
#property indicator_plots   5
#property indicator_label1  "L1"
#property indicator_type1   DRAW_NONE
#property indicator_label2  "L2"
#property indicator_type2   DRAW_NONE
#property indicator_label3  "L3"
#property indicator_type3   DRAW_NONE
#property indicator_label4  "Compra"
#property indicator_type4   DRAW_ARROW
#property indicator_color4  clrDodgerBlue
#property indicator_width4  2
#property indicator_label5  "Venta"
#property indicator_type5   DRAW_ARROW
#property indicator_color5  clrCrimson
#property indicator_width5  2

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

input group "=== Dibujo y avisos ==="
input int    InpDiasDibujo = 10;             // Días a dibujar
input color  InpColorZona  = clrDimGray;     // Color de la zona
input color  InpColorLinea = clrSilver;      // Color de la línea central
input color  InpColorTexto = clrGray;        // Color del texto del sesgo
input bool   InpTemaOscuro = false;          // Aplicar tema oscuro con velas blancas
input bool   InpAlerta     = true;           // Aviso en pantalla al dar señal
input bool   InpPush       = false;          // Notificación al móvil al dar señal

#define PREFIJO "TN_IND_"

double BufL1[],BufL2[],BufL3[],BufCompra[],BufVenta[];
SDia     gDia;
int      gProcesadas=0;      // velas cerradas ya analizadas
datetime gPrimera=0;         // para detectar cambios de historial
datetime gAvisada=0;

//+------------------------------------------------------------------+
int OnInit()
  {
   SetIndexBuffer(0,BufL1,INDICATOR_DATA);
   SetIndexBuffer(1,BufL2,INDICATOR_DATA);
   SetIndexBuffer(2,BufL3,INDICATOR_DATA);
   SetIndexBuffer(3,BufCompra,INDICATOR_DATA);
   SetIndexBuffer(4,BufVenta,INDICATOR_DATA);
   for(int i=0; i<5; i++)
      PlotIndexSetDouble(i,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   PlotIndexSetInteger(3,PLOT_ARROW,233);
   PlotIndexSetInteger(4,PLOT_ARROW,234);
   PlotIndexSetInteger(3,PLOT_ARROW_SHIFT,12);
   PlotIndexSetInteger(4,PLOT_ARROW_SHIFT,-12);
   IndicatorSetString(INDICATOR_SHORTNAME,"Tres Niveles");
   IndicatorSetInteger(INDICATOR_DIGITS,_Digits);
   gDia.valido=false;
   gDia.inicio=0;
   gProcesadas=0;
   if(PeriodSeconds(_Period)>3600)
     {
      Print("Tres Niveles: usa un gráfico de H1 o inferior (recomendado M5).");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpTemaOscuro)
      AplicarTema();
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   ObjectsDeleteAll(0,PREFIJO);
  }

//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
  {
   ArraySetAsSeries(time,false);
   ArraySetAsSeries(open,false);
   ArraySetAsSeries(high,false);
   ArraySetAsSeries(low,false);
   ArraySetAsSeries(close,false);
   if(rates_total<2)
      return(0);

   //--- primera vez o historial cambiado: empezar de cero
   if(prev_calculated<=0 || gPrimera!=time[0] || gProcesadas>=rates_total)
     {
      ArrayInitialize(BufL1,EMPTY_VALUE);
      ArrayInitialize(BufL2,EMPTY_VALUE);
      ArrayInitialize(BufL3,EMPTY_VALUE);
      ArrayInitialize(BufCompra,EMPTY_VALUE);
      ArrayInitialize(BufVenta,EMPTY_VALUE);
      ObjectsDeleteAll(0,PREFIJO);
      gDia.valido=false;
      gDia.inicio=0;
      gPrimera=time[0];
      gProcesadas=0;
      datetime desde=time[rates_total-1]-(datetime)(InpDiasDibujo*7/5+3)*86400;
      int sd=iBarShift(_Symbol,PERIOD_D1,desde,false);
      if(sd>=0)                     // empezar siempre al inicio de un día completo
         desde=iTime(_Symbol,PERIOD_D1,sd);
      while(gProcesadas<rates_total-1 && time[gProcesadas]<desde)
         gProcesadas++;
     }

   int segundos=PeriodSeconds(_Period);
   bool nuevas=(prev_calculated<=0);
   for(int i=gProcesadas; i<rates_total; i++)
     {
      int sd=iBarShift(_Symbol,PERIOD_D1,time[i],false);
      datetime td=(sd<0 ? 0 : iTime(_Symbol,PERIOD_D1,sd));
      if(td==0)
         return(0);                 // D1 aún no sincronizado: reintentar
      if(td!=gDia.inicio)
        {
         if(!PrepararDia(_Symbol,sd,gDia))
            gDia.inicio=td;         // sin historial suficiente para ese día
         nuevas=true;
        }
      BufL1[i]=(gDia.valido ? gDia.L1 : EMPTY_VALUE);
      BufL2[i]=(gDia.valido ? gDia.L2 : EMPTY_VALUE);
      BufL3[i]=(gDia.valido ? gDia.L3 : EMPTY_VALUE);
      BufCompra[i]=EMPTY_VALUE;
      BufVenta[i]=EMPTY_VALUE;
      if(i==rates_total-1)
         break;                     // la vela en curso nunca genera señal

      MqlRates b;
      ZeroMemory(b);
      b.time=time[i];
      b.open=open[i];
      b.high=high[i];
      b.low=low[i];
      b.close=close[i];
      SSenal s;
      if(ProcesarVela(_Symbol,segundos,gDia,b,s))
        {
         if(s.dir>0)
            BufCompra[i]=low[i];
         else
            BufVenta[i]=high[i];
         if(prev_calculated>0 && i==rates_total-2)
            Avisar(s,b);
        }
      gProcesadas=i+1;
      nuevas=true;
     }

   if(nuevas)
     {
      DibujarDias(time[rates_total-1]);
      DibujarPanel(time[rates_total-1]);
      ChartRedraw();
     }
   return(rates_total);
  }

//+------------------------------------------------------------------+
void Avisar(const SSenal &s,const MqlRates &b)
  {
   if(gAvisada==b.time)
      return;
   gAvisada=b.time;
   string txt=StringFormat("%s: %s en L%d (%s). Entrada aprox. %s | SL %s | TP %s",
                           _Symbol,(s.dir>0 ? "COMPRA" : "VENTA"),s.nivel,TextoSesgo(s.sesgo),
                           DoubleToString(b.close,_Digits),DoubleToString(s.sl,_Digits),
                           DoubleToString(s.tp,_Digits));
   if(InpAlerta)
      Alert(txt);
   if(InpPush)
      SendNotification(txt);
  }

//--- Rectángulos y líneas de los últimos días
void DibujarDias(const datetime ultima)
  {
   int sd0=iBarShift(_Symbol,PERIOD_D1,ultima,false);
   if(sd0<0)
      return;
   for(int k=0; k<InpDiasDibujo; k++)
     {
      SDia d;
      if(k==0)
         d=gDia;
      else if(!PrepararDia(_Symbol,sd0+k,d))
         continue;
      if(!d.valido)
         continue;
      datetime fin=d.inicio+86400;
      string id=PREFIJO+TimeToString(d.inicio,TIME_DATE)+"_";
      if(k>0 && ObjectFind(0,id+"C1")>=0)
         break;                     // ese día y los anteriores ya están dibujados
      Nivel(id,1,d.L1,d.zona,d.inicio,fin);
      Nivel(id,2,d.L2,d.zona,d.inicio,fin);
      Nivel(id,3,d.L3,d.zona,d.inicio,fin);
     }
  }

void Nivel(const string id,const int n,const double precio,const double z,
           const datetime ini,const datetime fin)
  {
   string zona=id+"Z"+IntegerToString(n),linea=id+"C"+IntegerToString(n);
   if(ObjectFind(0,zona)<0)
     {
      ObjectCreate(0,zona,OBJ_RECTANGLE,0,ini,precio+z,fin,precio-z);
      ObjectSetInteger(0,zona,OBJPROP_COLOR,InpColorZona);
      ObjectSetInteger(0,zona,OBJPROP_FILL,true);
      ObjectSetInteger(0,zona,OBJPROP_BACK,true);
      ObjectSetInteger(0,zona,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(0,zona,OBJPROP_HIDDEN,true);
     }
   if(ObjectFind(0,linea)<0)
     {
      ObjectCreate(0,linea,OBJ_TREND,0,ini,precio,fin,precio);
      ObjectSetInteger(0,linea,OBJPROP_COLOR,InpColorLinea);
      ObjectSetInteger(0,linea,OBJPROP_WIDTH,2);
      ObjectSetInteger(0,linea,OBJPROP_RAY_RIGHT,false);
      ObjectSetInteger(0,linea,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(0,linea,OBJPROP_HIDDEN,true);
      ObjectSetString(0,linea,OBJPROP_TOOLTIP,"L"+IntegerToString(n)+"  "+DoubleToString(precio,_Digits));
     }
  }

//--- Sesgo de cada nivel, arriba a la derecha
void DibujarPanel(const datetime ahora)
  {
   int h1=TendenciaH1(_Symbol,ahora);
   for(int n=1; n<=3; n++)
     {
      string txt="L"+IntegerToString(n)+"  sin datos";
      if(gDia.valido)
        {
         double p=(n==1 ? gDia.L1 : (n==2 ? gDia.L2 : gDia.L3));
         txt="L"+IntegerToString(n)+"  "+TextoSesgo(SesgoNivel(gDia,n,h1))+"   "+DoubleToString(p,_Digits);
        }
      Etiqueta("P"+IntegerToString(n),txt,18*n);
     }
   if(gDia.valido)
      Etiqueta("P4","1 sigma = "+DoubleToString(gDia.sigma,_Digits),72);
  }

void Etiqueta(const string id,const string txt,const int y)
  {
   string nombre=PREFIJO+id;
   if(ObjectFind(0,nombre)<0)
     {
      ObjectCreate(0,nombre,OBJ_LABEL,0,0,0);
      ObjectSetInteger(0,nombre,OBJPROP_CORNER,CORNER_RIGHT_UPPER);
      ObjectSetInteger(0,nombre,OBJPROP_ANCHOR,ANCHOR_RIGHT_UPPER);
      ObjectSetInteger(0,nombre,OBJPROP_XDISTANCE,12);
      ObjectSetInteger(0,nombre,OBJPROP_YDISTANCE,y);
      ObjectSetInteger(0,nombre,OBJPROP_COLOR,InpColorTexto);
      ObjectSetInteger(0,nombre,OBJPROP_FONTSIZE,9);
      ObjectSetInteger(0,nombre,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(0,nombre,OBJPROP_HIDDEN,true);
     }
   ObjectSetString(0,nombre,OBJPROP_TEXT,txt);
  }

void AplicarTema()
  {
   ChartSetInteger(0,CHART_MODE,CHART_CANDLES);
   ChartSetInteger(0,CHART_SHOW_GRID,false);
   ChartSetInteger(0,CHART_SHOW_VOLUMES,CHART_VOLUME_HIDE);
   ChartSetInteger(0,CHART_COLOR_CHART_LINE,clrWhite);
   ChartSetInteger(0,CHART_COLOR_BACKGROUND,(color)0x1E1E1E);
   ChartSetInteger(0,CHART_COLOR_FOREGROUND,clrGray);
   ChartSetInteger(0,CHART_COLOR_CHART_UP,clrWhite);
   ChartSetInteger(0,CHART_COLOR_CHART_DOWN,clrWhite);
   ChartSetInteger(0,CHART_COLOR_CANDLE_BULL,clrWhite);
   ChartSetInteger(0,CHART_COLOR_CANDLE_BEAR,(color)0x1E1E1E);
  }
//+------------------------------------------------------------------+
