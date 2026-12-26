//+------------------------------------------------------------------+
//| Apertura_Indicador.mq5                                           |
//| Primera vela de 5 minutos de Nueva York en el S&P 500, para      |
//| operar a mano: precio de la orden, stop, objetivo y tamaño.      |
//| No opera. No repinta: decide solo con velas de 5 minutos         |
//| cerradas.                                                        |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.00"
#property description "Rotura de la primera vela de 5 minutos de Nueva York, a favor de su color. No opera."
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input double InpRiesgo   = 1.0;    // Riesgo por operación, en % del saldo
input double InpVolumen  = 1.3;    // Volumen mínimo de la primera vela, en veces lo normal
input double InpObjetivo = 2.0;    // Objetivo, en veces el riesgo
input int    InpAnios    = 1;      // Años pasados que se repasan
input int    InpDibuja   = 30;     // Días en los que se dibuja la primera vela
input int    InpDesfase  = 99;     // Horas del gráfico por delante de Nueva York (99 = automático)
input int    InpTuHora   = -1;     // Tu hora respecto a Nueva York (hora central de EE. UU.: -1)
input bool   InpAviso    = true;   // Avisar en pantalla cuando haya que hacer algo
input bool   InpPush     = false;  // Avisar también en el móvil
input int    InpLetra    = 11;     // Tamaño de letra del panel
input color  InpColorTexto = clrNONE;        // Color del texto (ninguno = el del gráfico)
input color  InpColorSi    = clrLimeGreen;   // Color de las ganadas y de «compra»
input color  InpColorNo    = clrTomato;      // Color de las perdidas y de «vende»
input color  InpColorVela  = clrSteelBlue;   // Color de la primera vela

#define PRE "APE_"
#define VELA 300                   // velas de 5 minutos
#define ABRE 570                   // 9:30 de Nueva York
#define CADUCA 600                 // 10:00 de Nueva York: la orden que no ha entrado se borra
#define CIERRA 900                 // 15:00 de Nueva York: se cierra lo que siga abierto
#define DIASVOL 14
#define LINEAS 8                   // líneas del panel (MetaTrader corta cada una a 63 letras)

int      gDesfase=7;
datetime gVela=0;                  // última vela analizada
datetime gAviso=0;                 // última vela avisada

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

//--- Minuto del día y día, en hora de Nueva York
int Minuto(const datetime t) { return((int)((((long)t-(long)gDesfase*3600)%86400)/60)); }
int Dia(const datetime t)    { return((int)(((long)t-(long)gDesfase*3600)/86400)); }

//--- Esa misma hora, en tu reloj
string Reloj(const int m)    { return(StringFormat("%d:%02d",(m/60+InpTuHora+24)%24,m%60)); }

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

void Caja(const string id,const datetime a,const double x,const datetime b,const double y,const color c,const string nota)
  {
   if(ObjectFind(0,id)<0)
      ObjectCreate(0,id,OBJ_RECTANGLE,0,a,x,b,y);
   ObjectSetInteger(0,id,OBJPROP_COLOR,c);
   ObjectSetInteger(0,id,OBJPROP_FILL,false);
   ObjectSetInteger(0,id,OBJPROP_BACK,true);
   ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
   ObjectSetString(0,id,OBJPROP_TOOLTIP,nota);
  }

//--- Todo el cálculo. Se repite con cada vela de 5 minutos
bool Analizar()
  {
   color letra=(InpColorTexto==clrNONE ? (color)ChartGetInteger(0,CHART_COLOR_FOREGROUND) : InpColorTexto);
   Fondo();
   gDesfase=BuscarDesfase();
   MqlDateTime f;
   TimeToStruct(TimeCurrent(),f);
   int anio=f.year-InpAnios;
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_M5,(datetime)(((long)(anio-1970)*365+(anio-1969)/4)*86400),TimeCurrent(),r);
   if(n<1000)
     {
      Texto(0,"Bajando el historial de 5 minutos...",letra);
      return(false);
     }
   ObjectsDeleteAll(0,PRE+"N");
   ObjectsDeleteAll(0,PRE+"D");
   double vol[DIASVOL],suma=0.0;    // volumen de las últimas primeras velas
   int dias=0,cerradas=0,ganadas=0,hoy=Dia(r[n-1].time);
   datetime desde=0;
   string aviso="",x[LINEAS],titulo="ESPERA A LAS "+Reloj(ABRE+5),minimo=DoubleToString(InpVolumen,2);
   color tono=letra;
   for(int i=0; i<LINEAS; i++)
      x[i]="";
   for(int i=0,fin=0; i<n; i=fin)
     {
      int d=Dia(r[i].time),p=-1;     // p: la primera vela
      for(fin=i; fin<n && Dia(r[fin].time)==d; fin++)
         if(Minuto(r[fin].time)==ABRE)
            p=fin;
      int semana=(d+4)%7;            // 0 es domingo
      if(p<0 || p==n-1 || semana<1 || semana>5)
         continue;                   // sin primera vela, o aún sin cerrar
      bool eshoy=(d==hoy);
      double media=0.0,veces=0.0;
      if(dias>=DIASVOL)
         for(int k=0; k<DIASVOL; k++)
            media+=vol[k]/DIASVOL;
      if(media>0.0)
         veces=(double)r[p].tick_volume/media;
      vol[dias%DIASVOL]=(double)r[p].tick_volume;
      dias++;
      bool cuenta=(veces>InpVolumen);
      if(desde==0 && cuenta)
         desde=r[p].time;
      //--- la orden: a favor del color de la vela, en su extremo
      int s=(r[p].close>r[p].open ? 1 : r[p].close<r[p].open ? -1 : 0);
      double coste=r[p].spread*_Point,alto=r[p].high,bajo=r[p].low;
      double nivel=(s>0 ? alto+coste : bajo),stop=(s>0 ? bajo : alto+coste),dist=alto+coste-bajo;
      bool vale=(s!=0 && dist>0.0004*nivel);
      if(hoy-d<InpDibuja)
         Caja(PRE+"D"+IntegerToString(d),r[p].time,alto,r[p].time+(CADUCA-ABRE)*60,bajo,InpColorVela,"Primera vela de Nueva York: "+Precio(bajo)+" a "+Precio(alto));
      //--- lo que pasó después, con velas cerradas
      double entrada=0.0,meta=0.0,sale=0.0;
      int e=-1,z=-1,fuera=-1;        // velas de entrada, de salida y en la que se borra la orden
      bool anulada=false,caducada=false,cierre=false;
      string motivo="";
      for(int k=p+1; k<fin && z<0 && !anulada && !caducada && vale; k++)
        {
         int m=Minuto(r[k].time);
         double c=(s>0 ? 0.0 : r[k].spread*_Point);   // para salir de una venta se paga el spread
         if(e>=0 && m>=CIERRA)
           {
            z=k;
            sale=r[k].open+c;
            cierre=true;
            break;
           }
         if(e<0 && m>=CADUCA)
           {
            caducada=true;
            fuera=k;
            break;
           }
         if(k==n-1)                  // la última vela aún no ha cerrado
            break;
         bool contra=(s>0 ? r[k].low<bajo : r[k].high>alto);
         if(e<0)
           {
            bool entra=(s>0 ? r[k].high>alto : r[k].low<bajo);
            if(!entra)
              {
               anulada=contra;
               fuera=k;
               continue;
              }
            e=k;
            entrada=(s>0 ? MathMax(alto,r[k].open)+r[k].spread*_Point : MathMin(bajo,r[k].open));
            dist=s*(entrada-stop);
            meta=entrada+s*InpObjetivo*dist;
            if(contra)               // rompe por los dos lados en la misma vela: se cuenta como perdida
              {
               z=k;
               sale=stop;
               motivo="stop";
              }
           }
         else if(s>0 ? r[k].low<=stop : r[k].high+c>=stop)
           {
            z=k;
            sale=(s*(r[k].open+c-stop)<0.0 ? r[k].open+c : stop);
            motivo="stop";
           }
         if(z<0 && (s>0 ? r[k].high>=meta : r[k].low+c<=meta))
           {
            z=k;
            sale=(s*(r[k].open+c-meta)>0.0 ? r[k].open+c : meta);
            motivo="objetivo";
           }
        }
      if(e>=0 && z<0)
        {
         sale=r[fin-1].close+(s>0 ? 0.0 : r[fin-1].spread*_Point);
         if(!eshoy)
            z=fin-1;                 // sesión corta: se cierra con la última vela
        }
      double g=(e>=0 ? s*(sale-entrada)/dist : 0.0);
      if(e>=0)
        {
         string id=PRE+"N"+IntegerToString(d);
         datetime hasta=(z<0 ? r[n-1].time : cierre ? r[z].time : r[z].time+VELA);
         Linea(id+"A",r[e].time,entrada,hasta,sale,(!cuenta ? clrGray : g>0.0 ? InpColorSi : InpColorNo),(cuenta ? 3 : 1),
               StringFormat("%s %s%s  %+.2fR (R = lo arriesgado)",(s>0 ? "Compra" : "Venta"),(z<0 ? "abierta" : "cerrada"),(cuenta ? "" : ", día sin volumen: no cuenta"),g));
         Linea(id+"S",r[e].time,stop,hasta,stop,InpColorNo,1,"Stop "+Precio(stop));
         Linea(id+"T",r[e].time,meta,hasta,meta,InpColorSi,1,"Objetivo "+Precio(meta));
         if(z>=0 && cuenta)
           {
            cerradas++;
            suma+=g;
            if(g>0.0)
               ganadas++;
           }
        }
      if(!eshoy)
         continue;
      //--- el panel de hoy
      string compra=(s>0 ? "COMPRA" : "VENDE");
      x[1]="Vela de las "+Reloj(ABRE)+": "+Precio(bajo)+" a "+Precio(alto)+(s>0 ? ", verde" : s<0 ? ", roja" : ", plana");
      x[2]=(media>0.0 ? StringFormat("Volumen de tu bróker: %.2f. Mandan volumen y color de VTI",veces) : "Aún faltan días para medir el volumen");
      if(!vale)
        {
         titulo="HOY NO SE OPERA";
         x[3]=(s==0 ? "La primera vela no tiene color" : "La primera vela es demasiado pequeña");
         continue;
        }
      double l=Lotes((e>=0 ? entrada : nivel),dist),fija=(e>=0 ? meta : nivel+s*InpObjetivo*dist);
      x[3]=(e>=0 ? "Entró a "+Precio(entrada) : (s>0 ? "Orden: Buy Stop en " : "Orden: Sell Stop en ")+Precio(nivel));
      x[4]="Stop (S/L) "+Precio(stop)+", objetivo (T/P) "+Precio(fija);
      x[5]=(l>0.0 ? StringFormat("Para arriesgar el %.1f %%: %.2f lotes",InpRiesgo,l)
            : AccountInfoDouble(ACCOUNT_BALANCE)<=0.0 ? "Entra en tu cuenta para que calcule los lotes" : "Con ese riesgo, tu saldo no llega al tamaño mínimo");
      if(e>=0)
         x[5]=StringFormat("%s %+.1fR",(z<0 ? "Va" : "Resultado:"),g);
      if(anulada)
        {
         titulo="ANULA LA ORDEN: ROMPIÓ AL REVÉS";
         if(fuera==n-2)
            aviso="anula la orden: ha roto por el otro lado";
        }
      else if(caducada)
        {
         titulo="HOY NO HA ENTRADO";
         if(fuera==n-1)
            aviso="son las "+Reloj(CADUCA)+": si la orden no ha entrado, bórrala";
        }
      else if(e<0)
        {
         titulo=compra+" SOLO SI VTI PASA DE "+minimo;
         tono=(s>0 ? InpColorSi : InpColorNo);
         if(p==n-2)
            aviso=StringFormat("si VTI pasa de %s y su vela también es %s, %s en %s: stop %s, objetivo %s, %.2f lotes. Caduca a las %s",minimo,(s>0 ? "verde" : "roja"),(s>0 ? "Buy Stop" : "Sell Stop"),Precio(nivel),Precio(stop),Precio(fija),l,Reloj(CADUCA));
        }
      else if(z<0)
        {
         titulo=(s>0 ? "COMPRA EN MARCHA" : "VENTA EN MARCHA");
         tono=(s>0 ? InpColorSi : InpColorNo);
        }
      else
        {
         titulo=(motivo=="stop" ? "HOY HA SALTADO EL STOP" : motivo=="objetivo" ? "OBJETIVO CONSEGUIDO" : "CIERRA SI SIGUE ABIERTA");
         if(cierre && z==n-1)
            aviso="son las "+Reloj(CIERRA)+": cierra la operación";
        }
     }
   if(x[1]=="")
      x[1]="Aún no ha cerrado la primera vela de Nueva York";
   x[6]="La orden caduca a las "+Reloj(CADUCA)+"; cierra todo a las "+Reloj(CIERRA);
   x[7]=(cerradas>0 ? StringFormat("Con tu bróker desde %s: %d, gana %.0f %%, suma %+.1fR",TimeToString(desde,TIME_DATE),cerradas,100.0*ganadas/cerradas,suma)
                    : "Aún no hay operaciones pasadas para medir");
   Texto(0,titulo,tono);
   for(int i=1; i<LINEAS; i++)
      Texto(i,x[i],letra);
   if(r[n-1].time!=gAviso)
     {
      if(gAviso>0 && aviso!="")
         Avisar(aviso);
      gAviso=r[n-1].time;
     }
   return(true);
  }

int OnInit()
  {
   IndicatorSetString(INDICATOR_SHORTNAME,"Apertura de Nueva York");
   gVela=0;
   gAviso=0;
   EventSetTimer(5);                 // con el mercado parado no llegan precios: se reintenta solo
   if(InpAnios<0 || InpAnios>10 || InpRiesgo<=0.0 || InpVolumen<0.0 || InpObjetivo<=0.0 || InpTuHora<-12 || InpTuHora>20)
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
   datetime vela=(datetime)((long)TimeCurrent()/VELA*VELA);
   if(vela==gVela || !Analizar())
      return;
   gVela=vela;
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
      gVela=0;                       // historial nuevo: se rehace
   Repasar();
   return(rates_total);
  }
//+------------------------------------------------------------------+
