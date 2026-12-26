//+------------------------------------------------------------------+
//| Judas_Indicador.mq5                                              |
//| Power of Three y Judas Swing en el Nasdaq, para operar a mano:   |
//| rango de Asia, barrida, vuelta a la apertura de medianoche y una |
//| sola decisión al día. No opera.                                  |
//| No repinta: decide solo con velas de 1 hora cerradas.            |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.10"
#property description "Asia, barrida y vuelta a la apertura de medianoche de Nueva York. No opera."
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input double InpRiesgo   = 1.0;    // Riesgo por operación, en % del saldo
input double InpAleja    = 0.1;    // Cuánto debe alejarse de la medianoche, en movimientos diarios (ATR)
input int    InpAnios    = 2;      // Años pasados que se repasan
input int    InpDibuja   = 30;     // Días en los que se dibujan Asia y la medianoche
input int    InpDesfase  = 99;     // Horas del gráfico por delante de Nueva York (99 = automático)
input int    InpCierre   = 15;     // Hora a la que cierras, en tu reloj (de 9 a 15)
input int    InpTuHora   = -1;     // Tu hora respecto a Nueva York (hora central de EE. UU.: -1)
input bool   InpAviso    = true;   // Avisar en pantalla cuando haya que hacer algo
input bool   InpPush     = false;  // Avisar también en el móvil
input int    InpLetra    = 11;     // Tamaño de letra del panel
input color  InpColorTexto = clrNONE;        // Color del texto (ninguno = el del gráfico)
input color  InpColorSi    = clrLimeGreen;   // Color de las ganadas y de «compra»
input color  InpColorNo    = clrTomato;      // Color de las perdidas y de «vende»
input color  InpColorAsia  = clrSteelBlue;   // Color del rango de Asia
input color  InpColorMedia = clrGoldenrod;   // Color de la apertura de medianoche

#define PRE "JUD_"
#define VELA 3600                  // velas de 1 hora
#define ASIA 2                     // 20:00 de Nueva York: empieza el rango de Asia
#define MEDIANOCHE 6               // 0:00 de Nueva York
#define DECIDE 13                  // 7:00 de Nueva York, 6:00 centrales
#define DIASATR 14
#define LINEAS 8                   // líneas del panel (MetaTrader corta cada una a 63 letras)

int      gDesfase=7;
int      gCierra=22;               // 16:00 de Nueva York, 15:00 centrales
long     gCuarto=0;                // último cuarto de hora analizado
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

//--- Hora de la vela contando desde las 18:00 de Nueva York (0 a 23), y su día
int Hora(const datetime t) { return((int)((((long)t+(long)(6-gDesfase)*3600)%86400)/3600)); }
int Dia(const datetime t)  { return((int)(((long)t+(long)(6-gDesfase)*3600)/86400)); }

//--- Esa misma hora, en tu reloj
string Reloj(const int h)  { return(IntegerToString((h+18+InpTuHora+24)%24)+":00"); }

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

//--- Todo el cálculo. Se repite cada 15 minutos
bool Analizar()
  {
   color letra=(InpColorTexto==clrNONE ? (color)ChartGetInteger(0,CHART_COLOR_FOREGROUND) : InpColorTexto);
   Fondo();
   gDesfase=BuscarDesfase();
   gCierra=(InpCierre-InpTuHora+30)%24;
   if(gCierra<DECIDE+3 || gCierra>22)
      gCierra=22;                    // más tarde el mercado ya está cerrando
   MqlDateTime f;
   TimeToStruct(TimeCurrent(),f);
   int anio=f.year-InpAnios;
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_H1,(datetime)(((long)(anio-1970)*365+(anio-1969)/4)*86400),TimeCurrent(),r);
   if(n<600)
     {
      Texto(0,"Bajando el historial de 1 hora...",letra);
      return(false);
     }
   ObjectsDeleteAll(0,PRE+"N");
   ObjectsDeleteAll(0,PRE+"D");
   double tr[DIASATR],anterior=0.0;  // movimientos de los últimos días completos y último cierre
   int dias=0,cerradas=0,ganadas=0,hoy=Dia(r[n-1].time),ahora=Hora(r[n-1].time);
   double suma=0.0;
   string aviso="",x[LINEAS],titulo="ESPERA: SE DECIDE A LAS "+Reloj(DECIDE);
   color tono=letra;
   for(int i=0; i<LINEAS; i++)
      x[i]="";
   anio=0;
   for(int i=0,fin=0; i<n; i=fin)
     {
      int d=Dia(r[i].time),v[24],cuantas=0;   // v: vela de cada hora del día
      ArrayInitialize(v,-1);
      double alto=r[i].high,bajo=r[i].low;
      for(fin=i; fin<n && Dia(r[fin].time)==d; fin++)
        {
         v[Hora(r[fin].time)]=fin;
         cuantas++;
         alto=MathMax(alto,r[fin].high);
         bajo=MathMin(bajo,r[fin].low);
        }
      bool eshoy=(d==hoy);
      double atr=0.0;
      if(dias>=DIASATR)
         for(int k=0; k<DIASATR; k++)
            atr+=tr[k]/DIASATR;
      int semana=(d+4)%7;            // 0 es domingo
      double hi=0.0,lo=0.0,medio=0.0;
      bool hay=false;
      for(int k=ASIA; k<MEDIANOCHE; k++)
         if(v[k]>=0)
           {
            hi=(hay ? MathMax(hi,r[v[k]].high) : r[v[k]].high);
            lo=(hay ? MathMin(lo,r[v[k]].low) : r[v[k]].low);
            hay=true;
           }
      if(atr>0.0 && hay && semana>=1 && semana<=5 && v[MEDIANOCHE]>=0)
        {
         if(anio==0)
           {
            TimeToStruct(r[i].time,f);
            anio=f.year;
           }
         medio=r[v[MEDIANOCHE]].open;
         datetime t0=r[v[MEDIANOCHE]].time;
         if(hoy-d<InpDibuja)
           {
            string id=PRE+"D"+IntegerToString(d);
            Caja(id+"F",t0-(MEDIANOCHE-ASIA)*VELA,hi,t0,lo,InpColorAsia,"Rango de Asia: "+Precio(lo)+" a "+Precio(hi));
            Linea(id+"M",t0,medio,t0+(gCierra-MEDIANOCHE)*VELA,medio,InpColorMedia,2,"Apertura de medianoche de Nueva York: "+Precio(medio));
           }
         //--- la noche: barrida de un lado y primera vela que cierra de vuelta
         int s=0,ultima=-1;          // s: 1 compra, -1 vende
         bool dos=false,roto=false,sube=false,baja=false;
         double xh=medio,xl=medio,stop=0.0;
         for(int k=MEDIANOCHE; k<DECIDE; k++)
           {
            if(v[k]<0 || v[k]==n-1)  // la última vela aún no ha cerrado
               continue;
            int q=v[k];
            ultima=k;
            if(s!=0)
              {
               if(s>0 ? r[q].low<=stop : r[q].high>=stop)
                  roto=true;
               continue;
              }
            xh=MathMax(xh,r[q].high);
            xl=MathMin(xl,r[q].low);
            sube=(xh>hi && xh-medio>=InpAleja*atr);
            baja=(xl<lo && medio-xl>=InpAleja*atr);
            if(sube && baja)
              {
               dos=true;
               break;
              }
            if(sube && r[q].close<medio)
               s=-1;
            if(baja && r[q].close>medio)
               s=1;
            stop=(s<0 ? xh : xl);
           }
         //--- la decisión, con la vela que cierra a las 7:00 de Nueva York
         int e=-1;
         for(int k=DECIDE; k<gCierra && e<0; k++)
            e=v[k];
         bool lado=(s!=0 && s*(r[v[ultima]].close-medio)>0.0),abierta=false,vale=false;
         if(e>=0 && !dos && !roto && lado && ultima==DECIDE-1)
           {
            double coste=r[e].spread*_Point,entrada=r[e].open+(s>0 ? coste : 0.0),dist=s*(entrada-stop),sale=0.0;
            vale=(dist>0.03*atr);
            if(vale)
              {
               int z=e;
               bool toca=false;
               for(int k=Hora(r[e].time); k<gCierra && !toca; k++)
                 {
                  if(v[k]<0)
                     continue;
                  z=v[k];
                  double c=r[z].spread*_Point,o=(s>0 ? r[z].open : r[z].open+c);
                  toca=(s>0 ? r[z].low<=stop : r[z].high+c>=stop);
                  sale=(!toca ? (s>0 ? r[z].close : r[z].close+c) : z>e && s*(o-stop)<=0.0 ? o : stop);
                 }
               int c=-1;
               for(int k=gCierra; k<24 && c<0; k++)
                  c=v[k];
               if(!toca && c>=0)
                  sale=r[c].open+(s>0 ? 0.0 : r[c].spread*_Point);
               abierta=(eshoy && !toca && c<0);
               double g=s*(sale-entrada)/dist;
               string id=PRE+"N"+IntegerToString(d);
               datetime hasta=(toca || c<0 ? r[z].time+VELA : r[c].time);
               Linea(id+"A",r[e].time,entrada,hasta,sale,(g>0.0 ? InpColorSi : InpColorNo),3,StringFormat("%s %s  %+.2fR (R = lo arriesgado)",(s>0 ? "Compra" : "Venta"),(abierta ? "abierta" : "cerrada"),g));
               Linea(id+"S",r[e].time,stop,hasta,stop,InpColorNo,1,"Stop "+Precio(stop));
               if(!abierta)
                 {
                  cerradas++;
                  suma+=g;
                  if(g>0.0)
                     ganadas++;
                 }
               if(eshoy)
                 {
                  double l=Lotes(entrada,dist);
                  if(abierta && e==n-1)
                    {
                     titulo=(s>0 ? "COMPRA AHORA, A MERCADO" : "VENDE AHORA, A MERCADO");
                     x[5]=(l>0.0 ? StringFormat("Para arriesgar el %.1f %%: %.2f lotes",InpRiesgo,l)
                           : AccountInfoDouble(ACCOUNT_BALANCE)<=0.0 ? "Entra en tu cuenta para que calcule los lotes" : "Con ese riesgo, tu saldo no llega al tamaño mínimo");
                     aviso=StringFormat("%s ahora, a mercado: stop %s, %.2f lotes. Cierra a las %s",(s>0 ? "compra" : "vende"),Precio(stop),l,Reloj(gCierra));
                    }
                  else
                    {
                     titulo=(abierta ? (s>0 ? "COMPRA ABIERTA" : "VENTA ABIERTA") : toca ? "HOY YA HA SALTADO EL STOP" : "CIERRA SI SIGUE ABIERTA");
                     x[5]=StringFormat("%s %+.1fR",(abierta ? "Va" : "Resultado:"),g);
                     if(!toca && c==n-1)
                        aviso="son las "+Reloj(gCierra)+": cierra la operación";
                    }
                  if(abierta)
                     tono=(s>0 ? InpColorSi : InpColorNo);
                  x[3]=StringFormat("%s %s",(e==n-1 ? "Entrada sobre" : "Entró a"),Precio(entrada));
                  x[4]="Stop (S/L) en "+Precio(stop)+", sin objetivo";
                 }
              }
           }
         if(eshoy)
           {
            x[1]="Asia: "+Precio(lo)+" a "+Precio(hi);
            x[2]="Medianoche de Nueva York: "+Precio(medio);
            if(!vale)
              {
               if(ahora>=DECIDE)
                  titulo="HOY NO SE OPERA";
               x[3]=(dos ? "Ha barrido los dos lados de Asia" : s==0 ? (sube || baja ? "Ha barrido Asia, pero no ha vuelto a la medianoche" : "No ha barrido Asia con fuerza") :
                     roto ? "Volvió a la medianoche, pero ya tocó el stop" : !lado ? "Volvió, pero se ha pasado otra vez de lado" :
                     ahora>=DECIDE ? (ultima<DECIDE-1 ? "Faltan precios de la noche" : "El stop quedaba demasiado cerca") : (s>0 ? "Barrió abajo y ha vuelto: posible compra" : "Barrió arriba y ha vuelto: posible venta"));
              }
           }
        }
      if(cuantas>=14 && semana>=1 && semana<=5)
        {
         if(anterior>0.0)
           {
            alto=MathMax(alto,anterior);
            bajo=MathMin(bajo,anterior);
           }
         tr[dias%DIASATR]=alto-bajo;
         dias++;
         anterior=r[fin-1].close;
        }
     }
   if(x[1]=="")
      x[1]="Aún no ha llegado la medianoche de Nueva York";
   x[6]="Entra a las "+Reloj(DECIDE)+" y cierra a las "+Reloj(gCierra)+", en tu reloj";
   x[7]=(cerradas>0 ? StringFormat("Desde %d: %d cerradas, gana %.0f %%, suma %+.1fR",anio,cerradas,100.0*ganadas/cerradas,suma)
                    : "Aún no hay operaciones pasadas para medir");
   Texto(0,titulo,tono);
   for(int i=1; i<LINEAS; i++)
      Texto(i,x[i],letra);
   if(r[n-1].time>gAviso)            // solo hacia delante: al recargar el historial la última vela va y viene
     {
      if(gAviso>0 && aviso!="")
         Avisar(aviso);
      gAviso=r[n-1].time;
     }
   return(true);
  }

int OnInit()
  {
   IndicatorSetString(INDICATOR_SHORTNAME,"Judas y Power of Three");
   gCuarto=0;
   gAviso=0;
   EventSetTimer(5);                 // con el mercado parado no llegan precios: se reintenta solo
   if(InpAnios<1 || InpAnios>10 || InpRiesgo<=0.0 || InpAleja<0.0 || InpTuHora<-12 || InpTuHora>20)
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
