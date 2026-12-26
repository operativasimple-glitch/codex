//+------------------------------------------------------------------+
//| Noche_Indicador.mq5                                              |
//| Una sola estrategia, para operar a mano: comprar la noche que    |
//| sigue a un día débil de Nueva York. Dice si esta noche toca, con |
//| qué stop y qué tamaño, y dibuja las noches pasadas. No opera.    |
//| No repinta: usa solo sesiones cerradas.                          |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.00"
#property description "Compra la noche tras un día débil en el Nasdaq u otro índice de EE. UU. No opera."
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input double InpCorte    = 30.0;   // Día débil: cierra por debajo de este % de su rango
input double InpStop     = 1.0;    // Stop, en movimientos diarios normales
input double InpRiesgo   = 1.0;    // Riesgo por operación, en % del saldo
input int    InpNoches   = 60;     // Noches pasadas que se dibujan
input int    InpDesfase  = 99;     // Horas del gráfico por delante de Nueva York (99 = automático)
input int    InpTuHora   = -1;     // Tu hora respecto a Nueva York (hora central de EE. UU.: -1)
input bool   InpAviso    = true;   // Avisar en pantalla al entrar y al salir
input bool   InpPush     = false;  // Avisar también en el móvil
input int    InpLetra    = 11;     // Tamaño de letra del panel
input color  InpColorTexto = clrNONE;        // Color del texto (ninguno = el del gráfico)
input color  InpColorSi    = clrLimeGreen;   // Color de las noches ganadas y de «compra»
input color  InpColorNo    = clrTomato;      // Color de las noches perdidas

#define PRE "NOCHE_"
#define VELA 1800                  // velas de 30 minutos
#define ABRE 570                   // 9:30 de Nueva York, en minutos
#define CIERRA 960                 // 16:00
#define NOCHE 1080                 // 18:00

struct SSesion
  {
   long              dia;          // día de Nueva York, contado desde 1970
   double            maximo;
   double            minimo;
   double            cierre;
   int               velas;
   int               ultima;       // índice de la última vela de la sesión
   bool              completa;     // llegó a las 16:00 con todas sus velas
  };

struct SNoche
  {
   bool              hay;          // hubo entrada
   bool              cerrada;
   datetime          t1;
   datetime          t2;
   double            p1;
   double            p2;
   double            stop;
   double            r;            // resultado, en veces lo arriesgado
  };

int      gDesfase=7;
datetime gVela=0;                  // última vela de 30 minutos analizada
long     gAvisoEntra=0,gAvisoSale=0;

#define LINEAS 8                   // líneas del panel (MetaTrader corta cada una a 63 letras)

//--- FUNCIONES
//--- Hora del último precio de este símbolo
datetime Ahora()
  {
   datetime t=(datetime)SymbolInfoInteger(_Symbol,SYMBOL_TIME);
   return(t>0 ? t : TimeCurrent());
  }

long DiaNY(const datetime t)    { return(((long)t-(long)gDesfase*3600)/86400); }
int  MinutoNY(const datetime t) { return((int)((((long)t-(long)gDesfase*3600)%86400)/60)); }

//--- 0 domingo ... 6 sábado
int DiaSemana(const long dia)   { return((int)((dia+4)%7)); }

//--- Viernes Santo: dos días antes del Domingo de Pascua (calendario gregoriano)
long ViernesSanto(const int anio)
  {
   int a=anio%19,b=anio/100,c=anio%100;
   int h=(19*a+b-b/4-(b-(b+8)/25+1)/3+15)%30;
   int l=(32+2*(b%4)+2*(c/4)-h-c%4)%7;
   int m=(a+11*h+22*l)/451;
   int x=h+l-7*m+114;                 // mes = x/31, día = x%31+1
   int y=(x/31<=2 ? anio-1 : anio),e=y/400,n=y-e*400;
   long pascua=(long)e*146097+n*365+n/4-n/100+(153*(x/31-3)+2)/5+x%31-719468;
   return(pascua-2);
  }

//--- Festivos de EE. UU. y sesiones que acaban a mediodía
bool Festivo(const long dia)
  {
   MqlDateTime f;
   TimeToStruct((datetime)(dia*86400),f);
   int m=f.mon,d=f.day,w=f.day_of_week,n=(d-1)/7+1;
   if(w==0 || w==6)
      return(true);
   if(w==1 && ((n==3 && (m==1 || m==2)) || (m==5 && d>=25) || (m==9 && n==1)))
      return(true);
   if(m==11 && ((w==4 && n==4) || (w==5 && d>=23 && d<=29)))
      return(true);
   if(dia==ViernesSanto(f.year))
      return(true);
   if(m==12 && (d==24 || d==25 || (d==26 && w==1)))
      return(true);
   if(m==1 && (d==1 || (d==2 && w==1)))
      return(true);
   if(m==6 && (d==19 || (d==20 && w==1) || (d==18 && w==5)))
      return(true);
   return(m==7 && (d==3 || d==4 || (d==5 && w==1)));
  }

//--- El mercado descansa de 17:00 a 18:00 de Nueva York: esa hora no tiene velas y dice el desfase.
//--- Si el bróker no para nunca, se usa el reloj.
int BuscarDesfase(const MqlRates &r[],const int n)
  {
   if(InpDesfase!=99)
      return(InpDesfase);
   int cuenta[24];
   ArrayInitialize(cuenta,0);
   int desde=(int)MathMax(0,n-480);
   for(int i=desde; i<n; i++)
      cuenta[(int)((long)r[i].time%86400/3600)]++;
   int hueco=-1,vacias=0,total=0;
   for(int h=0; h<24; h++)
     {
      total+=cuenta[h];
      if(cuenta[h]==0)
        {
         hueco=h;
         vacias++;
        }
     }
   if(vacias==1 && total>=200)
      return((hueco-17+24+12)%24-12);
   datetime gmt=TimeGMT();
   MqlDateTime f;
   TimeToStruct(gmt,f);
   int domingo=(f.day-1-f.day_of_week+35)%7+1;   // primer domingo del mes
   bool verano=(f.mon>3 && f.mon<11);
   if(f.mon==3)
      verano=(f.day>=domingo+7);
   if(f.mon==11)
      verano=(f.day<domingo);
   double horas=(double)((long)TimeTradeServer()-(long)gmt)/3600.0+(verano ? 4.0 : 5.0);
   int d=(int)MathRound(horas);
   return(d<-12 || d>12 ? 7 : d);
  }

//--- Día de Nueva York en que se entra tras la sesión 'dia'; -1 si no se debe entrar
long DiaEntrada(const long dia)
  {
   int w=DiaSemana(dia);
   long entra=(w==5 ? dia+2 : dia);
   return(Festivo(entra+1) ? -1 : entra);
  }

double Posicion(const SSesion &s)
  {
   return(s.maximo>s.minimo ? 100.0*(s.cierre-s.minimo)/(s.maximo-s.minimo) : 50.0);
  }

//--- Reproduce la noche que sigue a la sesión s
void Reproducir(const MqlRates &r[],const int n,const SSesion &s,const double sd,SNoche &o)
  {
   o.hay=false;
   o.cerrada=false;
   long entra=DiaEntrada(s.dia);
   if(entra<0 || sd<=0.0)
      return;
   int i=s.ultima+1;
   while(i<n && (DiaNY(r[i].time)<entra || (DiaNY(r[i].time)==entra && MinutoNY(r[i].time)<NOCHE)))
      i++;
   if(i>=n || DiaNY(r[i].time)!=entra || MinutoNY(r[i].time)>NOCHE+120)
      return;
   double coste=r[i].spread*_Point;
   o.hay=true;
   o.t1=r[i].time;
   o.p1=r[i].open;
   double dist=InpStop*sd*o.p1;
   o.stop=o.p1-dist;
   for(; i<n; i++)
     {
      long d=DiaNY(r[i].time);
      if(d>entra+1 || (d==entra+1 && MinutoNY(r[i].time)>=ABRE))
        {
         o.cerrada=true;
         break;
        }
      o.t2=r[i].time+VELA;
      o.p2=r[i].close;
      if(r[i].low<=o.stop)
        {
         o.p2=MathMin(o.stop,r[i].open);
         o.cerrada=true;
         break;
        }
     }
   o.r=(o.p2-o.p1-coste)/dist;
  }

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

//--- Hora de Nueva York escrita como hora del gráfico
string Hora(const int minutos)
  {
   int m=((minutos+gDesfase*60)%1440+1440)%1440;
   return(StringFormat("%02d:%02d",m/60,m%60));
  }

//--- La misma hora de Nueva York en tu reloj y en el gráfico
string TuHora(const int minutos)
  {
   int m=((minutos+InpTuHora*60)%1440+1440)%1440;
   return(StringFormat("%02d:%02d (%s en el gráfico)",m/60,m%60,Hora(minutos)));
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

//--- Todo el cálculo. Se repite con cada vela nueva de 30 minutos
bool Analizar()
  {
   color letra=(InpColorTexto==clrNONE ? (color)ChartGetInteger(0,CHART_COLOR_FOREGROUND) : InpColorTexto);
   Fondo();
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_M30,0,(int)(InpNoches*4.6+45)*48,r);
   if(n<48*24)
     {
      Texto(0,"Bajando el historial de 30 minutos...",letra);
      return(false);
     }
   gDesfase=BuscarDesfase(r,n);
   SSesion s[];
   ArrayResize(s,n/20+2);
   int k=-1;
   for(int i=0; i<n; i++)
     {
      int m=MinutoNY(r[i].time);
      if(m<ABRE || m>=CIERRA)
         continue;
      long d=DiaNY(r[i].time);
      if(k<0 || s[k].dia!=d)
        {
         k++;
         s[k].dia=d;
         s[k].maximo=r[i].high;
         s[k].minimo=r[i].low;
         s[k].velas=0;
        }
      s[k].maximo=MathMax(s[k].maximo,r[i].high);
      s[k].minimo=MathMin(s[k].minimo,r[i].low);
      s[k].cierre=r[i].close;
      s[k].velas++;
      s[k].ultima=i;
      s[k].completa=(s[k].velas>=12 && m==CIERRA-30 && i<n-1);
     }
   datetime ahora=Ahora();
   long hoy=DiaNY(ahora);
   int minuto=MinutoNY(ahora);
   if(k>=0 && !s[k].completa && s[k].velas>=12 && (hoy>s[k].dia || minuto>=CIERRA))
      s[k].completa=true;               // 16:00 y aún no hay vela nueva

   //--- sesiones completas, en orden, para medir el movimiento diario normal
   int c[];
   ArrayResize(c,k+2);
   int nc=0;
   for(int j=0; j<=k; j++)
      if(s[j].completa && !Festivo(s[j].dia))
        {
         c[nc]=j;
         nc++;
        }
   if(nc<22)
     {
      Texto(0,"Hace falta más historial: mueve el gráfico hacia atrás",letra);
      return(false);
     }
   ObjectsDeleteAll(0,PRE+"N");
   int senales=0,ganadas=0;
   double suma=0.0,sdFin=0.0;
   SNoche u;
   ZeroMemory(u);
   for(int q=(int)MathMax(20,nc-InpNoches*5); q<nc; q++)
     {
      double a=0.0,b=0.0;
      for(int x=q-19; x<=q; x++)
        {
         double v=s[c[x]].cierre/s[c[x-1]].cierre-1.0;
         a+=v;
         b+=v*v;
        }
      double sd=MathSqrt(MathMax(0.0,(b-a*a/20.0)/19.0));
      sdFin=sd;
      SNoche o;
      ZeroMemory(o);
      if(Posicion(s[c[q]])<InpCorte)
         Reproducir(r,n,s[c[q]],sd,o);
      if(q==nc-1)
         u=o;
      if(!o.hay)
         continue;
      string id=PRE+"N"+IntegerToString((long)o.t1);
      string nota=StringFormat("%s  %+.2fR (R = lo arriesgado)",(o.cerrada ? "Noche cerrada" : "Noche abierta"),o.r);
      Linea(id+"A",o.t1,o.p1,o.t2,o.p2,(o.r>0.0 ? InpColorSi : InpColorNo),3,nota);
      Linea(id+"S",o.t1,o.stop,o.t2,o.stop,InpColorNo,1,"Stop "+DoubleToString(o.stop,_Digits));
      if(o.cerrada)
        {
         senales++;
         suma+=o.r;
         if(o.r>0.0)
            ganadas++;
        }
     }

   //--- panel
   int z=c[nc-1];
   double pos=Posicion(s[z]);
   long entra=DiaEntrada(s[z].dia);
   bool toca=(pos<InpCorte && entra>=0);
   bool sesion=(k>z && s[k].dia==hoy && minuto>=ABRE && minuto<CIERRA && !Festivo(hoy));
   bool antes=(hoy<entra || (hoy==entra && minuto<NOCHE));
   bool dentro=(toca && !antes && (hoy==entra || (hoy==entra+1 && minuto<ABRE)));
   double precio=(u.hay ? u.p1 : r[n-1].close),dist=InpStop*sdFin*precio;
   bool viernes=(DiaSemana(s[z].dia)==5);
   string cerro=StringFormat("Cerró en el %.0f %% de su rango del día (se compra bajo el %.0f %%)",pos,InpCorte);
   string titulo="ESTA NOCHE: NADA",x[LINEAS];
   color tono=letra;
   for(int i=0; i<LINEAS; i++)
      x[i]="";
   if(sesion)
     {
      titulo="Espera al cierre de Nueva York";
      x[1]=StringFormat("Hoy va por el %.0f %% de su rango",Posicion(s[k]));
      x[2]=StringFormat("Si cierra por debajo del %.0f %%, la próxima noche se compra",InpCorte);
      x[3]="Vuelve a mirar a las "+TuHora(CIERRA);
     }
   else if(toca && (antes || dentro) && !(u.hay && u.cerrada))
     {
      double l=Lotes(precio,dist);
      titulo=(dentro ? "COMPRADO ESTA NOCHE" : (viernes ? "EL DOMINGO POR LA NOCHE: COMPRA" : "ESTA NOCHE: COMPRA"));
      tono=InpColorSi;
      x[1]=cerro;
      x[2]=(dentro ? "Entrada a "+DoubleToString(precio,_Digits)
                   : (viernes ? (NOCHE+5+InpTuHora*60>=1440 ? "Entra el lunes a las " : "Entra el domingo a las ") : "Entra a las ")+TuHora(NOCHE+5));
      x[3]=(dentro ? "Stop en "+DoubleToString(precio-dist,_Digits)
                   : "Pon el stop "+DoubleToString(dist,_Digits)+" por debajo de tu entrada");
      x[4]="Cierra a las "+TuHora(ABRE-5);
      x[5]="Sin objetivo de ganancia y sin mover el stop";
      x[6]=(l>0.0 ? StringFormat("Para arriesgar el %.1f %%: %.2f lotes",InpRiesgo,l)
                  : "Con ese riesgo, tu saldo no llega al tamaño mínimo");
     }
   else if(u.hay && u.cerrada)
      x[1]=StringFormat("La última noche ya cerró: %+.2fR",u.r);
   else
      x[1]=(pos<InpCorte ? "Hay señal, pero la próxima sesión es festiva o corta" : cerro);
   x[7]=(senales>0 ? StringFormat("Últimas %d noches: gana %.0f %%, suma %+.1fR (R = riesgo)",senales,100.0*ganadas/senales,suma)
                   : "Aún no hay noches pasadas para medir");
   Texto(0,titulo,tono);
   for(int i=1; i<LINEAS; i++)
      Texto(i,x[i],letra);

   if(dentro && !(u.hay && u.cerrada) && hoy==entra && minuto<NOCHE+60 && gAvisoEntra!=entra)
     {
      gAvisoEntra=entra;
      Avisar("toca comprar. Cierra a las "+TuHora(ABRE-5)+". Stop "+DoubleToString(dist,_Digits)+" por debajo de tu entrada");
     }
   return(true);
  }

int OnInit()
  {
   IndicatorSetString(INDICATOR_SHORTNAME,"Noche tras día débil");
   gVela=0;
   gAvisoEntra=0;
   gAvisoSale=0;
   if(InpTuHora<-12 || InpTuHora>20 || InpNoches<5 || InpNoches>400 || InpStop<=0.0 || InpCorte<=0.0 || InpCorte>100.0)
      return(INIT_PARAMETERS_INCORRECT);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   ObjectsDeleteAll(0,PRE);
  }

int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
  {
   datetime vela=iTime(_Symbol,PERIOD_M30,0);
   long hoy=DiaNY(Ahora());
   int minuto=MinutoNY(Ahora());
   if(gAvisoEntra>0 && hoy==gAvisoEntra+1 && minuto>=ABRE-5 && minuto<ABRE+30 && gAvisoSale!=hoy)
     {
      gAvisoSale=hoy;
      Avisar("cierra la compra de esta noche, si sigue abierta");
     }
   if(vela==0 || (vela==gVela && prev_calculated>0))
      return(vela==0 ? 0 : rates_total);
   if(!Analizar())
      return(0);
   gVela=vela;
   ChartRedraw();
   return(rates_total);
  }
//+------------------------------------------------------------------+
