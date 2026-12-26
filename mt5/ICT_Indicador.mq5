//+------------------------------------------------------------------+
//| ICT_Indicador.mq5                                                |
//| Swing en velas de 4 horas, para operar a mano y solo comprando:  |
//| sesgo alcista, ruptura de estructura y orden en el FVG que deja. |
//| Dice qué orden poner, con qué stop y tamaño, y cuándo subirlo.   |
//| No opera. No repinta: decide solo con velas cerradas.            |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.00"
#property description "Sesgo, ruptura de estructura y FVG en H4 para oro y Bitcoin. No opera."
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input double InpRiesgo   = 1.0;    // Riesgo por operación, en % del saldo
input double InpSigue    = 3.0;    // Distancia del stop que sigue al precio, en ATR
input int    InpAnios    = 2;      // Años pasados que se repasan
input int    InpHora1    = 8;      // Primera hora a la que miras, en tu reloj
input int    InpHora2    = 16;     // Segunda hora
input int    InpHora3    = 20;     // Tercera hora
input int    InpDesfase  = 99;     // Horas del gráfico por delante de Nueva York (99 = automático)
input int    InpTuHora   = -1;     // Tu hora respecto a Nueva York (hora central de EE. UU.: -1)
input bool   InpAviso    = true;   // Avisar en pantalla cuando haya que hacer algo
input bool   InpPush     = false;  // Avisar también en el móvil
input int    InpLetra    = 11;     // Tamaño de letra del panel
input color  InpColorTexto = clrNONE;        // Color del texto (ninguno = el del gráfico)
input color  InpColorSi    = clrLimeGreen;   // Color de las ganadas y de «compra»
input color  InpColorNo    = clrTomato;      // Color de las perdidas
input color  InpColorFVG   = clrSteelBlue;   // Color del FVG y de la ruptura

#define PRE "ICT_"
#define VELA 14400                 // velas de 4 horas
#define MAXIMOS 20                 // velas cuyo máximo hay que romper
#define MEDIA 200                  // velas de la media que da el sesgo
#define VALE 12                    // velas que vale una orden: 2 días de mercado
#define LINEAS 8                   // líneas del panel (MetaTrader corta cada una a 63 letras)

//--- Un FVG de ruptura y lo que vino después
struct SPlan
  {
   int               i;            // vela que cierra el hueco (la tercera)
   double            precio;       // borde de arriba del hueco: ahí va la orden
   double            base;         // borde de abajo
   double            stop;
   double            atr;
   double            nivel;        // máximo que se rompió
   datetime          tnivel;
  };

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

//--- Hueco que deja la vela i: su mínimo queda por encima del máximo de la i-2, y una de las dos últimas rompe
bool Hueco(const MqlRates &r[],const int i,const double media,SPlan &p)
  {
   if(r[i].close<=media || r[i].low<=r[i-2].high)
      return(false);
   for(int k=i; k>=i-1; k--)
     {
      int m=k-1;
      for(int j=k-MAXIMOS; j<k; j++)
         if(r[j].high>r[m].high)
            m=j;
      if(r[k].close<=r[m].high)
         continue;
      double a=0.0;
      for(int j=i-19; j<=i; j++)
         a+=(MathMax(r[j].high,r[j-1].close)-MathMin(r[j].low,r[j-1].close))/20.0;
      p.i=i;
      p.precio=r[i].low;
      p.base=r[i-2].high;
      p.atr=a;
      p.stop=MathMin(r[i-2].low-0.1*a,p.precio-0.5*a);
      p.nivel=r[m].high;
      p.tnivel=r[m].time;
      return(a>0.0);
     }
   return(false);
  }

void Dibujar(const string id,const MqlRates &r[],const SPlan &p,const datetime fin)
  {
   Linea(id+"B",p.tnivel,p.nivel,r[p.i].time,p.nivel,InpColorFVG,1,"Ruptura de estructura: máximo de 20 velas");
   string z=id+"F";
   if(ObjectFind(0,z)<0)
      ObjectCreate(0,z,OBJ_RECTANGLE,0,r[p.i-2].time,p.base,fin,p.precio);
   ObjectSetInteger(0,z,OBJPROP_COLOR,InpColorFVG);
   ObjectSetInteger(0,z,OBJPROP_FILL,true);
   ObjectSetInteger(0,z,OBJPROP_BACK,true);
   ObjectSetInteger(0,z,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,z,OBJPROP_HIDDEN,true);
   ObjectSetString(0,z,OBJPROP_TOOLTIP,"FVG de la ruptura. Orden en "+Precio(p.precio)+", stop en "+Precio(p.stop));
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
   SPlan p,q;                        // p: orden puesta o compra abierta. q: hueco nuevo, a la espera de que mires
   ZeroMemory(p);
   ZeroMemory(q);
   bool orden=false,nuevo=false,dentro=false;
   int cerradas=0,ganadas=0,entro=0;
   double suma=0.0,entrada=0.0,stop=0.0,techo=0.0,media=0.0;
   string aviso="";
   for(int i=0; i<n; i++)
     {
      media+=r[i].close/MEDIA;
      if(i>=MEDIA)
         media-=r[i-MEDIA].close/MEDIA;
      if(i<MEDIA+2)
         continue;
      bool viva=(i==n-1),toca=(!viva && Toca(r[i].time+VELA));   // la última vela aún no ha cerrado
      double coste=r[i].spread*_Point;
      if(orden && !dentro && r[i].low+coste<p.precio+_Point/2)
        {
         orden=false;
         dentro=true;
         entro=i;
         entrada=MathMin(p.precio,r[i].open+coste);
         stop=MathMin(p.stop,entrada-0.5*p.atr);
         p.stop=stop;
         techo=entrada;
        }
      if(dentro)
        {
         bool sale=(r[i].low<stop+_Point/2);
         double fin=(sale ? (i>entro ? MathMin(stop,r[i].open) : stop) : r[i].close),x=(fin-entrada)/(entrada-p.stop);
         if(sale || viva)
           {
            string id=PRE+"N"+IntegerToString((long)r[entro].time);
            Dibujar(id,r,p,r[entro].time+VELA);
            Linea(id+"A",r[entro].time,entrada,r[i].time+VELA,fin,(x>0.0 ? InpColorSi : InpColorNo),3,StringFormat("%s  %+.2fR (R = lo arriesgado)",(sale ? "Cerrada" : "Abierta"),x));
            Linea(id+"S",r[entro].time,p.stop,r[i].time+VELA,p.stop,InpColorNo,1,"Stop inicial "+Precio(p.stop));
           }
         if(sale)
           {
            dentro=false;
            cerradas++;
            suma+=x;
            if(x>0.0)
               ganadas++;
           }
         else if(!viva)
           {
            techo=MathMax(techo,r[i].close);
            double sube=techo-InpSigue*p.atr;
            if(toca && sube>stop)
              {
               stop=sube;
               if(i==n-2)
                  aviso="sube el stop a "+Precio(stop);
              }
           }
        }
      if(viva)
         break;
      if(dentro)
        {
         nuevo=false;
         continue;
        }
      if(orden && toca && i-p.i>=VALE)
        {
         orden=false;
         if(i==n-2)
            aviso="quita la orden de compra: han pasado 2 días";
        }
      if(nuevo && r[i].low<=q.precio)
         nuevo=false;                // ha vuelto al hueco antes de que miraras
      if(Hueco(r,i,media,q))
         nuevo=true;
      if(nuevo && toca)
        {
         p=q;
         orden=true;
         nuevo=false;
         if(i==n-2)
            aviso="orden de compra limitada en "+Precio(p.precio)+", stop "+Precio(p.stop)+StringFormat(", %.2f lotes",Lotes(p.precio,p.precio-p.stop));
        }
     }

   //--- panel
   bool sesgo=(r[n-1].close>media);
   string titulo=(sesgo ? "ESPERA UNA RUPTURA CON FVG" : "SESGO BAJISTA: NO SE COMPRA"),x[LINEAS];
   color tono=letra;
   for(int i=0; i<LINEAS; i++)
      x[i]="";
   x[1]=(sesgo ? "Sesgo alcista: precio sobre su media de 200 velas de 4 h" : "El precio está bajo su media de 200 velas de 4 h");
   if(dentro)
     {
      titulo="COMPRA ABIERTA";
      tono=InpColorSi;
      x[2]=StringFormat("Entró a %s y va %+.1fR",Precio(entrada),(r[n-1].close-entrada)/(entrada-p.stop));
      x[3]="Stop ahora en "+Precio(stop);
      x[4]="Sin objetivo: sales cuando salte el stop";
     }
   else if(orden)
     {
      double l=Lotes(p.precio,p.precio-p.stop);
      titulo="PON UNA ORDEN DE COMPRA LIMITADA";
      tono=InpColorSi;
      x[2]="Compra limitada (Buy Limit) en "+Precio(p.precio);
      x[3]="Stop en "+Precio(p.stop)+", sin objetivo";
      x[4]=(l>0.0 ? StringFormat("Para arriesgar el %.1f %%: %.2f lotes",InpRiesgo,l) : "Con ese riesgo, tu saldo no llega al tamaño mínimo");
      x[5]="Si en 2 días de mercado no entra, quítala";
      Dibujar(PRE+"NO",r,p,r[n-1].time+VELA);
     }
   else if(nuevo)
      x[2]="Ha dejado un FVG: se decide a tu próxima hora de mirar";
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
   IndicatorSetString(INDICATOR_SHORTNAME,"Swing ICT");
   gCuarto=0;
   gAviso=0;
   EventSetTimer(5);                 // con el mercado parado no llegan precios: se reintenta solo
   if(InpAnios<1 || InpAnios>10 || InpRiesgo<=0.0 || InpSigue<=0.0 || InpTuHora<-12 || InpTuHora>20)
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
   Repasar();
   return(rates_total);
  }
//+------------------------------------------------------------------+
