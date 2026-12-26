//+------------------------------------------------------------------+
//| Oro_Indicador.mq5                                                |
//| Ruptura del oro en velas de 4 horas, para operar a mano y solo   |
//| comprando. Dice cuándo comprar, con qué stop, objetivo y tamaño. |
//| No opera. No repinta: decide solo con velas cerradas.            |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.00"
#property description "Ruptura del máximo de 20 velas de 4 horas a favor de la media de 200. No opera."
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots   1
#property indicator_label1  "Media de 200 velas"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrGoldenrod
#property indicator_width1  2

input double InpRiesgo   = 1.0;    // Riesgo por operación, en % del saldo
input double InpStop     = 1.5;    // Distancia del stop, en ATR
input double InpObjetivo = 2.0;    // Objetivo, en veces el riesgo
input int    InpAnios    = 2;      // Años pasados que se repasan
input int    InpHora1    = 8;      // Primera hora a la que miras, en tu reloj
input int    InpHora2    = 12;     // Segunda hora
input int    InpHora3    = 20;     // Tercera hora
input int    InpDesfase  = 99;     // Horas del gráfico por delante de Nueva York (99 = automático)
input int    InpTuHora   = -1;     // Tu hora respecto a Nueva York (hora central de EE. UU.: -1)
input bool   InpAviso    = true;   // Avisar en pantalla cuando haya que comprar
input bool   InpPush     = false;  // Avisar también en el móvil
input int    InpLetra    = 11;     // Tamaño de letra del panel
input color  InpColorTexto = clrNONE;        // Color del texto (ninguno = el del gráfico)
input color  InpColorSi    = clrLimeGreen;   // Color de las ganadas y de «compra»
input color  InpColorNo    = clrTomato;      // Color de las perdidas
input color  InpColorNivel = clrSteelBlue;   // Color del máximo que hay que romper

#define PRE "ORO_"
#define VELA 14400                 // velas de 4 horas
#define MAXIMOS 20                 // velas cuyo máximo hay que romper
#define MEDIA 200                  // velas de la media que da el sesgo
#define LINEAS 8                   // líneas del panel (MetaTrader corta cada una a 63 letras)

double   gMedia[];                 // la media, solo en gráficos de 4 horas
int      gDesfase=7;
long     gCuarto=0;                // último cuarto de hora analizado
datetime gAviso=0;                 // última vela de 4 horas avisada

//--- FUNCIONES
//--- Servidor menos Nueva York, según el reloj
int BuscarDesfase()
  {
   if(InpDesfase!=99)
      return(InpDesfase);
   if(MQLInfoInteger(MQL_TESTER)!=0)
      return(7);                     // el probador no sabe la hora GMT; 7 es lo normal en MetaTrader
   datetime gmt=TimeGMT();
   MqlDateTime f;
   TimeToStruct(gmt,f);
   TimeToStruct((datetime)((long)gmt-(f.mon==11 ? 6 : 7)*3600),f);   // el cambio de hora es a las 2 de la madrugada de Nueva York
   int domingo=(f.day-1-f.day_of_week+35)%7+1;   // primer domingo del mes
   bool verano=(f.mon>3 && f.mon<11);
   if(f.mon==3)
      verano=(f.day>=domingo+7);
   if(f.mon==11)
      verano=(f.day<domingo);
   int d=(int)MathRound((double)((long)TimeTradeServer()-(long)gmt)/3600.0+(verano ? 4.0 : 5.0));
   return(d<-12 || d>12 ? 7 : d);
  }

//--- ¿Es esta la última vela cerrada cuando te toca mirar?
bool Toca(const datetime cierre)
  {
   int m=(int)((((long)cierre+(long)(InpTuHora-gDesfase)*3600)%86400)/60);
   return((InpHora1*60-m+1440)%1440<240 || (InpHora2*60-m+1440)%1440<240 || (InpHora3*60-m+1440)%1440<240);
  }

string Precio(const double x)   { return(DoubleToString(x,_Digits)); }

//--- Tamaño para perder como mucho InpRiesgo % del saldo si salta el stop
double Lotes(const double precio,const double dist)
  {
   double uno=0.0;
   if(dist<=0.0 || !OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,precio,precio-dist,uno) || uno>=0.0)
      return(0.0);
   double paso=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),minimo=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   if(paso<=0.0)
      return(0.0);
   double l=MathFloor(AccountInfoDouble(ACCOUNT_BALANCE)*InpRiesgo/100.0/(-uno)/paso+1e-9)*paso;
   l=MathMin(l,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX));
   return(l<minimo-1e-9 ? 0.0 : l);
  }

void Texto(const int linea,const string txt,const color c)
  {
   string id=PRE+"P"+IntegerToString(linea);
   if(ObjectFind(0,id)<0)
     {
      ObjectCreate(0,id,OBJ_LABEL,0,0,0);
      ObjectSetInteger(0,id,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(0,id,OBJPROP_ANCHOR,ANCHOR_LEFT_UPPER);
      ObjectSetInteger(0,id,OBJPROP_XDISTANCE,12);
      ObjectSetInteger(0,id,OBJPROP_YDISTANCE,22+(linea==0 ? 0 : 8+linea*(InpLetra*2-2)));
      ObjectSetInteger(0,id,OBJPROP_FONTSIZE,(linea==0 ? InpLetra+4 : InpLetra));
      ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
     }
   ObjectSetInteger(0,id,OBJPROP_COLOR,c);
   ObjectSetString(0,id,OBJPROP_TEXT,(txt=="" ? " " : txt));
  }

//--- Fondo liso detrás del panel, para que las velas no tapen el texto
void Fondo()
  {
   string id=PRE+"F";
   if(ObjectFind(0,id)>=0)
      return;
   ObjectCreate(0,id,OBJ_RECTANGLE_LABEL,0,0,0);
   ObjectSetInteger(0,id,OBJPROP_CORNER,CORNER_LEFT_UPPER);
   ObjectSetInteger(0,id,OBJPROP_XDISTANCE,4);
   ObjectSetInteger(0,id,OBJPROP_YDISTANCE,18);
   ObjectSetInteger(0,id,OBJPROP_XSIZE,InpLetra*41);
   ObjectSetInteger(0,id,OBJPROP_YSIZE,16+LINEAS*(InpLetra*2-2));
   ObjectSetInteger(0,id,OBJPROP_BGCOLOR,ChartGetInteger(0,CHART_COLOR_BACKGROUND));
   ObjectSetInteger(0,id,OBJPROP_BORDER_TYPE,BORDER_FLAT);
   ObjectSetInteger(0,id,OBJPROP_COLOR,clrGray);
   ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
  }

void Linea(const string id,const datetime a,const double x,const datetime b,const double y,const color c,const int ancho,const string nota)
  {
   if(ObjectFind(0,id)<0)
      ObjectCreate(0,id,OBJ_TREND,0,a,x,b,y);
   ObjectSetInteger(0,id,OBJPROP_COLOR,c);
   ObjectSetInteger(0,id,OBJPROP_WIDTH,ancho);
   ObjectSetInteger(0,id,OBJPROP_STYLE,(ancho>1 ? STYLE_SOLID : STYLE_DOT));
   ObjectSetInteger(0,id,OBJPROP_RAY_RIGHT,false);
   ObjectSetInteger(0,id,OBJPROP_BACK,true);
   ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
   ObjectSetString(0,id,OBJPROP_TOOLTIP,nota);
  }

void Avisar(const string txt)
  {
   if(InpAviso)
      Alert(_Symbol,": ",txt);
   if(InpPush)
      SendNotification(_Symbol+": "+txt);
  }

//--- Vela con el máximo de las 20 anteriores a la k
int Techo(const MqlRates &r[],const int k)
  {
   int m=k-1;
   for(int j=k-MAXIMOS; j<k; j++)
      if(r[j].high>r[m].high)
         m=j;
   return(m);
  }

//--- Movimiento normal de una vela: media de las 20 últimas, contando los huecos
double Atr(const MqlRates &r[],const int i)
  {
   double a=0.0;
   for(int j=i-19; j<=i; j++)
      a+=(MathMax(r[j].high,r[j-1].close)-MathMin(r[j].low,r[j-1].close))/20.0;
   return(a);
  }

//--- Todo el cálculo. Se repite cada 15 minutos
bool Analizar()
  {
   color letra=(InpColorTexto==clrNONE ? (color)ChartGetInteger(0,CHART_COLOR_FOREGROUND) : InpColorTexto);
   Fondo();
   gDesfase=BuscarDesfase();
   MqlDateTime f;
   TimeToStruct(TimeCurrent(),f);
   int anio=f.year-InpAnios;
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_H4,(datetime)(((long)(anio-1970)*365+(anio-1969)/4)*86400),TimeCurrent(),r);
   if(n<MEDIA+50)
     {
      Texto(0,"Bajando el historial de 4 horas...",letra);
      return(false);
     }
   TimeToStruct(r[MEDIA+2].time,f);
   anio=f.year;                      // el bróker puede dar menos historial
   ObjectsDeleteAll(0,PRE+"N");
   bool dentro=false;
   int cerradas=0,ganadas=0,entro=0,techo=0;
   double suma=0.0,entrada=0.0,stop=0.0,meta=0.0,media=0.0,nivel=0.0,entronivel=0.0;   // nivel>0: ha roto y aún no has mirado
   datetime tnivel=0;
   string aviso="";
   for(int i=0; i<n; i++)
     {
      media+=r[i].close/MEDIA;
      if(i>=MEDIA)
         media-=r[i-MEDIA].close/MEDIA;
      if(i<MEDIA+2)
         continue;
      bool viva=(i==n-1);            // la última vela aún no ha cerrado
      if(dentro)
        {
         bool pierde=(r[i].low<stop+_Point/2),gana=(!pierde && r[i].high>meta-_Point/2);   // si toca los dos, cuenta el stop
         double fin=(pierde ? (i>entro ? MathMin(stop,r[i].open) : stop) : gana ? meta : r[i].close),x=(fin-entrada)/(entrada-stop);
         if(pierde || gana || viva)
           {
            string id=PRE+"N"+IntegerToString((long)r[entro].time);
            color c=(x>0.0 ? InpColorSi : InpColorNo);
            Linea(id+"B",tnivel,entronivel,r[entro].time,entronivel,InpColorNivel,1,"El máximo de 20 velas que rompió");
            Linea(id+"A",r[entro].time,entrada,r[i].time+VELA,fin,c,3,StringFormat("%s  %+.2fR (R = lo arriesgado)",(pierde || gana ? "Cerrada" : "Abierta"),x));
            Linea(id+"S",r[entro].time,stop,r[i].time+VELA,stop,InpColorNo,1,"Stop "+Precio(stop));
            Linea(id+"T",r[entro].time,meta,r[i].time+VELA,meta,InpColorSi,1,"Objetivo "+Precio(meta));
           }
         if(pierde || gana)
           {
            dentro=false;
            cerradas++;
            suma+=x;
            if(gana)
               ganadas++;
           }
        }
      if(viva)
         break;
      int m=Techo(r,i);
      if(r[i].close>r[m].high && r[i].close>media)
        {
         nivel=r[m].high;
         techo=m;
        }
      if(!Toca(r[i].time+VELA))
         continue;
      if(!dentro && nivel>0.0 && r[i].close>nivel && r[i].close>media)
        {
         double a=Atr(r,i);
         entrada=NormalizeDouble(r[i+1].open+r[i+1].spread*_Point,_Digits);
         stop=NormalizeDouble(entrada-InpStop*a,_Digits);
         meta=NormalizeDouble(entrada+InpObjetivo*InpStop*a,_Digits);
         if(entrada-stop>_Point/2)
           {
            dentro=true;
            entro=i+1;
            entronivel=nivel;
            tnivel=r[techo].time;
            if(i==n-2)
               aviso="compra ahora, a mercado: stop "+Precio(stop)+", objetivo "+Precio(meta)+StringFormat(", %.2f lotes",Lotes(entrada,entrada-stop));
           }
        }
      nivel=0.0;
     }

   //--- panel
   bool sesgo=(r[n-1].close>media);
   string titulo=(sesgo ? "ESPERA A QUE ROMPA" : "SESGO BAJISTA: NO SE COMPRA"),x[LINEAS];
   color tono=letra;
   for(int i=0; i<LINEAS; i++)
      x[i]="";
   x[1]=StringFormat("Precio %s su media de 200 velas de 4 h (%s)",(sesgo ? "sobre" : "bajo"),Precio(media));
   if(dentro)
     {
      bool ahora=(entro==n-1);
      double l=Lotes(entrada,entrada-stop);
      titulo=(ahora ? "COMPRA AHORA, A MERCADO" : "COMPRA ABIERTA");
      tono=InpColorSi;
      x[2]=(ahora ? "Entrada sobre "+Precio(entrada) : "Entró a "+Precio(entrada)+StringFormat(" y va %+.1fR",(r[n-1].close-entrada)/(entrada-stop)));
      x[3]="Stop (S/L) en "+Precio(stop)+", no se toca";
      x[4]="Objetivo (T/P) en "+Precio(meta)+", no se toca";
      x[5]=(!ahora ? "Si no entraste a su hora, déjala pasar" : l>0.0 ? StringFormat("Para arriesgar el %.1f %%: %.2f lotes",InpRiesgo,l)
            : AccountInfoDouble(ACCOUNT_BALANCE)<=0.0 ? "Entra en tu cuenta para que calcule los lotes" : "Con ese riesgo, tu saldo no llega al tamaño mínimo");
     }
   else if(nivel>0.0)
     {
      x[2]="Ha roto "+Precio(nivel)+": se decide a tu próxima hora";
      x[3]="Se compra si sigue por encima de ese precio y de la media";
     }
   else
     {
      int m=Techo(r,n-1);
      double pide=MathMax(r[m].high,media);
      x[2]="Hace falta que una vela de 4 h cierre sobre "+Precio(pide);
      Linea(PRE+"NV",r[m].time,r[m].high,r[n-1].time+VELA,r[m].high,InpColorNivel,2,"Máximo de las 20 últimas velas");
     }
   x[6]=StringFormat("Mira a las %d:00, %d:00 y %d:00, en tu reloj",InpHora1,InpHora2,InpHora3);
   x[7]=(cerradas>0 ? StringFormat("Desde %d: %d cerradas, gana %.0f %%, suma %+.1fR sin swap",anio,cerradas,100.0*ganadas/cerradas,suma)
                    : "Aún no hay operaciones pasadas para medir");
   Texto(0,titulo,tono);
   for(int i=1; i<LINEAS; i++)
      Texto(i,x[i],letra);
   if(r[n-2].time>gAviso)            // solo hacia delante: al recargar el historial la última vela va y viene
     {
      if(gAviso>0 && aviso!="")
         Avisar(aviso);
      gAviso=r[n-2].time;
     }
   return(true);
  }

int OnInit()
  {
   IndicatorSetString(INDICATOR_SHORTNAME,"Ruptura del oro");
   SetIndexBuffer(0,gMedia,INDICATOR_DATA);
   PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   gCuarto=0;
   gAviso=0;
   EventSetTimer(5);                 // con el mercado parado no llegan precios: se reintenta solo
   if(InpAnios<1 || InpAnios>10 || InpRiesgo<=0.0 || InpStop<=0.0 || InpObjetivo<=0.0 || InpTuHora<-12 || InpTuHora>20)
      return(INIT_PARAMETERS_INCORRECT);
   if(MathMin(InpHora1,MathMin(InpHora2,InpHora3))<0 || MathMax(InpHora1,MathMax(InpHora2,InpHora3))>23)
      return(INIT_PARAMETERS_INCORRECT);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   ObjectsDeleteAll(0,PRE);
  }

void Repasar()
  {
   long cuarto=(long)TimeCurrent()/900;
   if(cuarto==gCuarto || !Analizar())
      return;
   gCuarto=cuarto;
   ChartRedraw();
  }

void OnTimer()
  {
   Repasar();
  }

int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
  {
   if(prev_calculated==0)
      gCuarto=0;                     // historial nuevo: se rehace
   for(int i=(prev_calculated>0 ? prev_calculated-1 : 0); i<rates_total; i++)
     {
      gMedia[i]=EMPTY_VALUE;
      if(_Period!=PERIOD_H4 || i<MEDIA-1)
         continue;
      double s=0.0;
      for(int j=i-MEDIA+1; j<=i; j++)
         s+=close[j];
      gMedia[i]=s/MEDIA;
     }
   Repasar();
   return(rates_total);
  }
//+------------------------------------------------------------------+
