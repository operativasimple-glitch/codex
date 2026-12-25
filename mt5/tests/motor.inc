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
