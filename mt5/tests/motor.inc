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
