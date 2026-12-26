//+------------------------------------------------------------------+
//| Apertura_Indicador.mq5                                           |
//| Primera vela de 5 minutos de Nueva York en el S&P 500, para      |
//| operar a mano: precio de la orden, stop, objetivo y tamaño.      |
//| Dice también si la rotura es buena o parece un Judas swing.      |
//| Con el botón PRACTICAR se repasan días pasados, uno a uno.       |
//| No opera. No repinta: decide solo con velas de 5 minutos         |
//| cerradas.                                                        |
//+------------------------------------------------------------------+
#property copyright "Tres Niveles"
#property version   "1.20"
#property description "Rotura de la primera vela de 5 minutos de Nueva York, a favor de su color y con volumen en VTI. No opera."
#property description "Botón PRACTICAR: backtesting a mano con los precios de tu bróker."
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

input double InpRiesgo   = 1.0;    // Riesgo por operación, en % del saldo
input double InpVolumen  = 1.3;    // Volumen mínimo de VTI en la primera vela, en veces lo normal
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
#define LINEAS 9                   // líneas del panel (MetaTrader corta cada una a 63 letras)
#define F_VTI "Apertura_VTI.csv"            // lo que escribes en el panel
#define F_DIARIO "Apertura_diario.csv"      // todos los días con dato de VTI, con su resultado
#define F_PRACTICA "Apertura_practica.csv"  // lo que decides en la práctica

//--- Primera vela de VTI, un signo por día de lunes a viernes. Letra: volumen en décimas de lo normal
//--- (a = 0,0 ... n = 1,3 ... z = 2,5 o más); mayúscula = verde, minúscula = roja, «=» = sin color, «.» = sin dato
#define TABLA_BASE 9915            // lunes 31 de diciembre de 2007
#define TABLA_LARGO 100
const string TABLA[]=
  {
   ".................IhlcdGE=ebcEEZggec.oeecBFcBcgkmfzjzyJfZFIl.OkeEHgekBiiecEikCIjYSljTkzMiFpmj=fpjffgc",
   "nmjKJ.JLDjtdGhoydLSEOdoSjzzGzZRPI..ZmESghMHMfjfmfdqDIHdgIkkgqhHIHngiGKwidMm.WfgzzenmFMzhXthGgfIlugeH",
   "zhTNzZzgeCfjFDGcGDkdjfpMJJrfDIegfSoQnI..roFGFkjKgMfHoeEpM..iiiJ.hqjgdhifLgq.mLNlKGiMFoheGFgJrtF.ZgMU",
   "dIDFmyhlKiIIlKmqChoep=Hj=kElOEmfDj.kfffhjTGgfIFlojlJhPIv=hKIHiHiF.FeNfkgigilgqKilh=ukkJtDiyM=g.Yd=ED",
   "FEJUeQzRIHVIf=GZidgFjdCghuJFCeP=dekjGZED.=hefGEIIEiefHhGpygZJWFieGGNEEdiHgfFUKxgUdhigsHTffHhdgHUmx..",
   "hNHFmHdFEFhhFihQkj..zzjq.XhJkFnlIgj.LoFSsiGhMRg=iPkHFdj.gjgIjEGTeINdEjZDKLifeJelOhGKHRgTP.ypjgEkhHiE",
   "R==hhQkjGlHlzOzZK=fFEfHNzHtIFc.GdEKgIFBD=iJCdsueDfgmZVH.NFmhymledFFgDcgnDcgmlznNqHsNDIhcGFGmHehhIKkQ",
   ".uLzdkeeGggkMi=ipfXlHIHkhxiGihzkDfdMDFGmhhHnnniFhIGlUNhniH..nFKVHqSDekxfIchughf.mgzKEOoglFjGini.TgkF",
   "IFIhgWKHgJMjGLmrHEFj.zKzJIk=HfgeeoZEvHnwNHehkmd=HfG=hFDKimGdoNMg.qEfHJyGekZQFjje=SdFDrDIDD.=QHRPHHhd",
   "ZHfKfFmRjikgKvi.qJmKMS=qEeDodFThiNzzEQkMZnhGHDfChFecCFbHiKgM.TiEhLgEfFf=IZVm=dqgjWkEgDDgEEkhZhgIg=ZJ",
   "nzgjcEiEi=egeggnGh..WgmHklffiGhKSoFFImsf.gzKD.Tf=fjNi=g.pemiPrgmIngOKtkjP=hng=D=.oEfgkcfFDgzgGflf=fh",
   "ijfJeJGFgqq=jj.VIuKhIGdiiqfIEmGNkgoOiLKFKHJspKnked.jeGOYFHtiwDucEoeeHdleFhzl..HJHNefEeSCJmtgGIdLFot=",
   "gFFGdquJ=k=KigIifgd=.=KJ=sJihXmhhOj=gognNLflIwgGhhMhhegNrKGg..oHqKHwQQNNGLkTjE..peePkjd=IHJJiGgRrzkT",
   "..iiKS.ZggjdEedid=DF.PEIttHhgpmghEFiHGeg.PLrN=HFikJKzFOkhFEeoEIFKiFmH.rVFnqgGKimjxfdeJGHeFlGzKWHjH=l",
   "MMLLHODkXE.K=ffuF=Mjngij=MHGnWw=IMsGH..n=gFmHUdce=kifFelFCLlnjr=G=iIwkZElFfmLFFf.MCFfIziidqHhZiOEeJi",
   "rIgHgiJjXoMtHSnMIghejGffFklgtKmjElJtiGIimFg..iIifrp=pIhKkjrYt..NkjM.tjmjhggMJhgH.lijpxKlhJJtOEqkmKHd",
   ".=eFhJkeGDUifkigdffGJjfEHoGfJhTzogqOKhgzlgkF.MFehgHGgjFnfGghPiiogMzHeH.UkKGpiJKkLKp=i=GfHglJIsIUOi..",
   "uoKqFhDFJGhEgkejeIpYvKTgIpFiJKQJG=ekH=if.NnGiLhGGjpJHilkzOhL=lrLuqinFpYNzLmOLmffi=iFhIekFfmefEgLGlGn",
   "PFg..sJgHGm=gMJORgrxkg..HLlF.OoinLkoHLfI.KeffnkglGxQ=GiLfFiG.kfdFlhjhFTkltjL=kJhmiekeLhfmKSMqF.rHHJe",
   "LH=hkMleMfpiIGJMHIlILvEgFLIref.niFfjHqhkoMJGFqhGFhOlGhjZvzj.xeGLim=FfegfGfhzIHhjwIJlhM=j=ElsjrzzzjnE",
   "DLecC.edCccbDcKejd=mnnLJqNmmFihHdf=pDfIstmgLgTizgGpDeffGhDgHgEi..rIfhjomJhpSIGmJqhN..mOjj.zSmyZLgIjL",
   ".nJGGiDcEEhfdCcqOGzn.zMgFHgjE=gDhegmkEHKOhGGpRMli.keOHkllEEgpfKlllnfGHmgGlJjhN=IMIGGKJFiJFMHMIF.Qnil",
   "NoIyJNKglhZlJfZzzMfE.fiDeLIgIegEGgfhjhHGljlOIZHM=HQfjShjKhgFKJgSH.oihnWoIKjzjDIDlfGlFogDffHnhRgLLihk",
   "QhkglkgnJKzjZQhigiDFGlh..IEhihmhkljsK=Iihiihf.OkEi.TLlit=jiN.ngFHKFMMgsGLhHsfgFJnklIG.WjgknmRiJofdei",
   "HjhrfkhrgEzHkxgmgffeIfeG.NHHEisIIhhnJOiIlkkFgNgPXgJihkf.qefLopdhGJlgLrNiijpJzIgf..iEMjgHFgijHjj=kijk",
   "PkkihkkUIOKhFHknI=GGiLiSG.RgejJIfeJr=hiKRHz=FRjmKkIhIHhNfnQImhg=HpifFgQgdLJLfkTJkHH..uifKHZhFJHKeFgq",
   "Zkijg.Kzfg.tJKlMIhfH.TgggJJighqRPKlZZlgoPFEgE.HCBCgheFKIhGFiPfffEnJglSZzIF.MjLHHJhGDjjq=fehfigHLjgik",
   "JHHhiWkGhgUIjFh.rMgJNgkhgNLijjrOlfpnpZKKl..oeJkGhIiMFGhpKGIhjHGKGnKkEJJLmHhMLKLGOzjGG.qj=hlkIKllGIKk",
   "mgHgJQkZjFkEj=zmigdeHSfpjLGMGmFFRJffHghfisM..ZPHlezg.sFKgeefmzGMO..RWzO.hgFgHGfEeCFNh.mOeek=hGhkJGsE",
   "NJLhg.PhifPiIfJtghkpLhIhiL=lFGMHIzkUhjG=mgGggnigh.pilkjLhglNRIjLFNNHGI=GFiG.OpKkTHknEMGddfiiiziKfFIJ",
   "vj..jhFGigmg=JgIhGiLmlmNzzZlVFhfiLGkfeGeMigLh.OjOfjhiLkKFhZFigEfdQHjJZiggENkfkgFifigGPhhkmvylkhOfHHh",
   "phGelLkk..pzihKJgefmMhiI=q..IhzI.mMPgFigkhGFi.SGogYHfFgNilfhKiGHE.OhGgZpRzZtoGFjZmFwlJhFkFzGKEfGliCC",
   "jmdg.jFfdpiHfEcHhhhJlHFLgiihmeMggfg.qlkFlhLKtTqjWpnigFeheeFehzFI.nGEeiPIlheIjEGjkGHHiqHlLHSnKIgKJiHG",
   "rkhilrjllO.qlHhkHfmdrGhpMKhR.......oIJQDOiFCgL.xlJjp.=fzeddDlfdecGgh..kilGGqGjkJmghIiRjI..pTli.xJIOl",
   "NHGgH.p=ihLOmIhnJFegmIhfF.qkjgvnIGjOlMKkmHiKhlHgKkihgnfJkFM.........................................",
   "...gFlEffhnghFkphGjhoojhh.ykWhlH=lhxoeggIifGKniffImjhhkokJTgKji=GMkjKN.rkhJjhhHFzohJHIjREInJNJfjhFin",
   "zl=GGjjjIJUlKpLTJkggmGiefKli..zNlnImPkHGmGemHoKhH.OKHLGRMmNisgKei.tJGQZljhhJkhgefeGEeIKGgi.yHZKmHgGe",
   "klhgEhFHGgKIjfinPlGkjHkeHIhGE.SfHMHvjQNgVighJrMJRHhhfLIpeGFK.nHkLiifeszmIMH.LGFGlGfhh.jGHgJFKhjNKIMI",
   "jgHJmrIGjJPgpslRJjEgPiEeeSEfzh.lFhIKWjhqJhFLLNmlyLzULHjgjzydEeCCcgDEDJGzcgfFzdhzDEDSddDE..FDCiGFfEfI",
   "otGnJpKjmh.nNHP.NhzEhFghH.zDDceddEEHEfjGJghgHkkHII.YGkklkomFLNfErxkIigjHeFhJkiGGNgZg.jgGEEijEGHIGhJJ",
   "LjHGIngJhGZGghhKHjiI.ZGpNLhFFGjzhGh.uifigGmfg..ojJKHOiIlgIHfHJHjhllopLKkgIjngGILIjEhHJhIVJ.OiiGjhGlj",
   "l=grkztHFiVLJJIOHIhHMLKgktHiKhOklMMugFghlNLGhKfI..ohQolTzHGHMhITJKGIIH.KkIJ.WjIIMJGig.oiLhOhhHGKiILk",
   "kGhgi=UjHh.TgjHLjgJHpjiMKqhggKOGfugPjlG.mrHGIhCgekkhgeiiHgIhJhjmjkFKIhkIOIiKiioi.pRHh.iiGimhmfIpF.ni",
   "KiRZwrS..OPIhmHoILjgNghljjGgKuZqHffiEgHGKGdEeGdDdf.QIFGMGihhPoiohjg=wgNqy=irkihINRikhmiJjIPiloKpOzOH",
   "nMH=ikHgfGMFG..OjIjJojGiGhlkZLn..znmF.lGQhi.nNhHgg.TiG=PkfEFZHefGhHJgG.rIfgNJiHpRzJnHooJhHKfFEEkJGif",
   "zjGYzzlKiehCCf.FcECcEDhhGRKIgGzhGGhRMLkN.nHofMhDgRtHjgJLgf.mlkiHhqLp..umHfhjijJikjJJgzihjqQgFHgqJHHi",
   "LighEkOOIH.zKHInhkIiIjJkkMIjkHmiMjIoIokHsjjhINHgiLtiGlilpjHlOGgioQJHLKJLH..OfHiGuHijIlPGJGpJ..qNhg.q",
   "ULlKHOHJji.WJigKgImGLhkkIKfhFj.RhhGMjGwJQzGGlOjehFIEGnhqIIhonMOJ.NftffHJJHILhhfjLhihInHKijOilIlmiihG",
   ".tMjIzIiLHrHhijRHgg.KKHhiLjiH.NhHGhNjIinKgGMHMkHnJNMkjImijHinmgJimIJhFpmhHI.qjOHmhihglIjHIpkJKHQIjIT",
   "tKRjgkilGoHEFhizQYuzSMIJiphIIpzQo..lgGGFleFFKKdjJePkj"
  };

struct SOp
  {
   bool              vale;         // la vela tiene color y tamaño suficiente
   bool              anulada;      // rompió antes por el otro lado
   bool              caducada;     // llegó la hora sin entrar
   bool              cierre;       // cerrada por hora
   int               e;            // vela de entrada
   int               z;            // vela de salida
   int               fuera;        // vela en la que se borra la orden
   double            nivel;
   double            stop;
   double            meta;
   double            dist;
   double            entrada;
   double            sale;
   double            g;            // ganancia en veces lo arriesgado
   string            motivo;
  };

int      gDesfase=7;
int      gHoy=0;                   // último día con velas
datetime gVela=0;                  // última vela analizada
datetime gAviso=0;                 // última vela avisada
int      gDiario=0;                // cuándo se guardó el diario
//--- lo que se ha escrito en el panel
int      gDias[];
double   gVeces[];
int      gColor[];                 // 1 verde, -1 roja, 0 sin decir
//--- práctica
int      gModo=0;                  // 0 en directo, 1 decidiendo, 2 pasando velas, 3 terminado
MqlRates gR[];
int      gP=0,gFin=0,gVisto=0,gLado=0,gDecision=0;
int      gHechos[];
int      gBien=0;
double   gSuma=0.0,gArriba=0.0,gAbajo=0.0;
long     gAntes[5];                // cómo estaba el gráfico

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
string Fecha(const int d)       { return(TimeToString((datetime)((long)d*86400),TIME_DATE)); }
string Color(const int s)       { return(s>0 ? "verde" : s<0 ? "roja" : "sin color"); }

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

//+------------------------------------------------------------------+
//| El dato de VTI                                                   |
//+------------------------------------------------------------------+
//--- Volumen (en veces lo normal) y color de la primera vela de VTI. Manda lo que se escribe en el panel
bool DatoVTI(const int d,double &veces,int &c)
  {
   for(int i=ArraySize(gDias)-1; i>=0; i--)
      if(gDias[i]==d)
        {
         veces=gVeces[i];
         c=gColor[i];
         return(true);
        }
   veces=0.0;
   c=0;
   int semana=(d+4)%7,i=(d+3)/7*5+semana-1-TABLA_BASE;     // semana: 0 es domingo
   if(semana<1 || semana>5 || i<0 || i/TABLA_LARGO>=ArraySize(TABLA) || i%TABLA_LARGO>=StringLen(TABLA[i/TABLA_LARGO]))
      return(false);
   int x=(int)StringGetCharacter(TABLA[i/TABLA_LARGO],i%TABLA_LARGO);
   if(x>='A' && x<='Z')
     {
      veces=(x-'A')/10.0;
      c=1;
      return(true);
     }
   if(x>='a' && x<='z')
     {
      veces=(x-'a')/10.0;
      c=-1;
      return(true);
     }
   return(false);
  }

//--- ¿Se opera ese día, con la vela del S&P 500 de color s? 1 sí, -1 no, 0 falta el dato
int Regla(const int d,const int s,double &veces,int &c)
  {
   if(!DatoVTI(d,veces,c) || veces<=0.0)
      return(0);
   if(veces<InpVolumen-1e-9)
      return(-1);
   return(c==0 ? 0 : c==s ? 1 : -1);
  }

string PorQueNo(const double veces) { return(veces<InpVolumen-1e-9 ? "VTI no llega a "+DoubleToString(InpVolumen,2) : "VTI y el S&P 500 tienen distinto color"); }

void LeerVTI()
  {
   ArrayResize(gDias,0);
   ArrayResize(gVeces,0);
   ArrayResize(gColor,0);
   int f=FileOpen(F_VTI,FILE_READ|FILE_TXT|FILE_ANSI);
   if(f==INVALID_HANDLE)
      return;
   while(!FileIsEnding(f))
     {
      string p[];
      if(StringSplit(FileReadString(f),';',p)<3 || StringToDouble(p[1])<=0.0)
         continue;
      Anotar((int)((long)StringToTime(p[0])/86400),StringToDouble(p[1]),(StringFind(p[2],"verde")>=0 ? 1 : StringFind(p[2],"roja")>=0 ? -1 : 0));
     }
   FileClose(f);
  }

void Anotar(const int d,const double veces,const int c)
  {
   int n=ArraySize(gDias),i=0;
   while(i<n && gDias[i]!=d)
      i++;
   if(i==n)
     {
      ArrayResize(gDias,n+1);
      ArrayResize(gVeces,n+1);
      ArrayResize(gColor,n+1);
     }
   gDias[i]=d;
   gVeces[i]=veces;
   gColor[i]=c;
  }

void GuardarVTI()
  {
   int f=FileOpen(F_VTI,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(f==INVALID_HANDLE)
      return;
   for(int i=0; i<ArraySize(gDias); i++)
      FileWriteString(f,Fecha(gDias[i])+";"+DoubleToString(gVeces[i],2)+";"+(gColor[i]==0 ? "" : Color(gColor[i]))+"\r\n");
   FileClose(f);
  }

//+------------------------------------------------------------------+
//| Dibujo                                                           |
//+------------------------------------------------------------------+
//--- Píxeles, según la pantalla
int Px(const double x)
  {
   double e=(double)TerminalInfoInteger(TERMINAL_SCREEN_DPI)/96.0;
   return((int)MathRound(x*(e>1.0 && e<=4.0 ? e : 1.0)));
  }

int Alto(const int linea) { return(22+(linea==0 ? 0 : 8+linea*(InpLetra*2-2))); }

void Texto(const int linea,const string txt,const color c)
  {
   string id=PRE+"P"+IntegerToString(linea);
   if(ObjectFind(0,id)<0)
     {
      ObjectCreate(0,id,OBJ_LABEL,0,0,0);
      ObjectSetInteger(0,id,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(0,id,OBJPROP_ANCHOR,ANCHOR_LEFT_UPPER);
      ObjectSetInteger(0,id,OBJPROP_XDISTANCE,Px(12));
      ObjectSetInteger(0,id,OBJPROP_YDISTANCE,Px(Alto(linea)));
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
   ObjectSetInteger(0,id,OBJPROP_XDISTANCE,Px(4));
   ObjectSetInteger(0,id,OBJPROP_YDISTANCE,Px(18));
   ObjectSetInteger(0,id,OBJPROP_XSIZE,Px(InpLetra*41));
   ObjectSetInteger(0,id,OBJPROP_YSIZE,Px(Alto(LINEAS)+InpLetra*2+2));
   ObjectSetInteger(0,id,OBJPROP_BGCOLOR,ChartGetInteger(0,CHART_COLOR_BACKGROUND));
   ObjectSetInteger(0,id,OBJPROP_BORDER_TYPE,BORDER_FLAT);
   ObjectSetInteger(0,id,OBJPROP_COLOR,clrGray);
   ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
  }

//--- Botón o casilla en la fila de abajo del panel; x y ancho, en letras
void Boton(const string nombre,const ENUM_OBJECT tipo,const int x,const int ancho,const string txt,const color fondo)
  {
   string id=PRE+"B"+nombre;
   if(ObjectFind(0,id)<0)
     {
      ObjectCreate(0,id,tipo,0,0,0);
      ObjectSetInteger(0,id,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(0,id,OBJPROP_XDISTANCE,Px(12+x*InpLetra));
      ObjectSetInteger(0,id,OBJPROP_YDISTANCE,Px(Alto(LINEAS)+4));
      ObjectSetInteger(0,id,OBJPROP_XSIZE,Px(ancho*InpLetra-5));
      ObjectSetInteger(0,id,OBJPROP_YSIZE,Px(InpLetra*2+6));
      ObjectSetInteger(0,id,OBJPROP_FONTSIZE,InpLetra-1);
      ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
      ObjectSetString(0,id,OBJPROP_TEXT,txt);
     }
   ObjectSetInteger(0,id,OBJPROP_BGCOLOR,fondo);
   ObjectSetInteger(0,id,OBJPROP_COLOR,(tipo==OBJ_EDIT ? clrBlack : clrWhite));
   ObjectSetInteger(0,id,OBJPROP_STATE,false);
  }

//--- Los botones que tocan en cada momento
void Botones()
  {
   if(gModo==0)
     {
      double v=0.0;
      int c=0;
      bool hay=(DatoVTI(gHoy,v,c) && v>0.0);
      Boton("V",OBJ_EDIT,0,10,(hay ? DoubleToString(v,2) : "VTI: escribe"),clrWhite);
      Boton("G",OBJ_BUTTON,10,8,"VERDE",(c>0 ? clrSeaGreen : clrGray));
      Boton("R",OBJ_BUTTON,18,8,"ROJA",(c<0 ? clrFireBrick : clrGray));
      Boton("P",OBJ_BUTTON,28,11,"PRACTICAR",clrSteelBlue);
      return;
     }
   ObjectsDeleteAll(0,PRE+"B");
   if(gModo==1)
     {
      Boton("C",OBJ_BUTTON,0,9,"COMPRO",clrSeaGreen);
      Boton("S",OBJ_BUTTON,9,9,"VENDO",clrFireBrick);
      Boton("N",OBJ_BUTTON,18,11,"NO OPERO",clrGray);
     }
   else
      if(gModo==2)
         Boton("T",OBJ_BUTTON,0,14,"VER EL FINAL",clrSteelBlue);
      else
         Boton("D",OBJ_BUTTON,0,14,"SIGUIENTE DÍA",clrSteelBlue);
   Boton("X",OBJ_BUTTON,31,8,"SALIR",clrGray);
  }

void Linea(const string id,const datetime a,const double x,const datetime b,const double y,const color c,const int ancho,const string nota)
  {
   if(ObjectFind(0,id)<0)
      ObjectCreate(0,id,OBJ_TREND,0,a,x,b,y);
   ObjectSetInteger(0,id,OBJPROP_COLOR,c);
   ObjectSetInteger(0,id,OBJPROP_WIDTH,ancho);
   ObjectSetInteger(0,id,OBJPROP_STYLE,(ancho>1 ? STYLE_SOLID : STYLE_DOT));
   ObjectSetInteger(0,id,OBJPROP_RAY_RIGHT,false);
   ObjectSetInteger(0,id,OBJPROP_BACK,(gModo==0));
   ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
   ObjectSetString(0,id,OBJPROP_TOOLTIP,nota);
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

void Avisar(const string txt)
  {
   if(InpAviso)
      Alert(_Symbol,": ",txt);
   if(InpPush)
      SendNotification(_Symbol+": "+txt);
  }

//+------------------------------------------------------------------+
//| La operación de un día                                           |
//+------------------------------------------------------------------+
//--- Desde la primera vela p hasta antes de fin, comprando (s=1) o vendiendo (s=-1). abierta: la vela que aún no ha cerrado (-1 si no hay)
void Simular(const MqlRates &r[],const int p,const int fin,const int abierta,const int s,SOp &o)
  {
   double coste=r[p].spread*_Point,alto=r[p].high,bajo=r[p].low;
   o.e=-1;
   o.z=-1;
   o.fuera=-1;
   o.anulada=false;
   o.caducada=false;
   o.cierre=false;
   o.motivo="";
   o.entrada=0.0;
   o.sale=0.0;
   o.g=0.0;
   o.nivel=(s>0 ? alto+coste : bajo);
   o.stop=(s>0 ? bajo : alto+coste);
   o.dist=alto+coste-bajo;
   o.meta=o.nivel+s*InpObjetivo*o.dist;
   o.vale=(s!=0 && o.dist>0.0004*o.nivel);
   for(int k=p+1; k<fin && o.z<0 && !o.anulada && !o.caducada && o.vale; k++)
     {
      int m=Minuto(r[k].time);
      double c=(s>0 ? 0.0 : r[k].spread*_Point);   // para salir de una venta se paga el spread
      if(o.e>=0 && m>=CIERRA)
        {
         o.z=k;
         o.sale=r[k].open+c;
         o.cierre=true;
         break;
        }
      if(o.e<0 && m>=CADUCA)
        {
         o.caducada=true;
         o.fuera=k;
         break;
        }
      if(k==abierta)
         break;
      bool contra=(s>0 ? r[k].low<bajo : r[k].high>alto);
      if(o.e<0)
        {
         bool entra=(s>0 ? r[k].high>alto : r[k].low<bajo);
         if(!entra)
           {
            o.anulada=contra;
            o.fuera=k;
            continue;
           }
         o.e=k;
         o.entrada=(s>0 ? MathMax(alto,r[k].open)+r[k].spread*_Point : MathMin(bajo,r[k].open));
         o.dist=s*(o.entrada-o.stop);
         o.meta=o.entrada+s*InpObjetivo*o.dist;
         if(contra)                  // rompe por los dos lados en la misma vela: se cuenta como perdida
           {
            o.z=k;
            o.sale=o.stop;
            o.motivo="stop";
           }
        }
      else
         if(s>0 ? r[k].low<=o.stop : r[k].high+c>=o.stop)
           {
            o.z=k;
            o.sale=(s*(r[k].open+c-o.stop)<0.0 ? r[k].open+c : o.stop);
            o.motivo="stop";
           }
      if(o.z<0 && (s>0 ? r[k].high>=o.meta : r[k].low+c<=o.meta))
        {
         o.z=k;
         o.sale=(s*(r[k].open+c-o.meta)>0.0 ? r[k].open+c : o.meta);
         o.motivo="objetivo";
        }
     }
   if(o.e>=0 && o.z<0)
      o.sale=r[fin-1].close+(s>0 ? 0.0 : r[fin-1].spread*_Point);
   if(o.e>=0)
      o.g=s*(o.sale-o.entrada)/o.dist;
  }

//--- ¿Ruptura o Judas swing? Con las velas ya cerradas, desde la primera (p) hasta antes de fin. Solo informa: la orden no cambia
string Lectura(const MqlRates &r[],const int p,const int fin)
  {
   int lado=0;
   bool fuera=false;
   string t="";
   for(int k=p+1; k<fin; k++)
     {
      int m=Minuto(r[k].time);
      if(m>=ABRE+60 || (lado==0 && m>=CADUCA))
         break;
      bool sube=(r[k].high>r[p].high),baja=(r[k].low<r[p].low);
      if(lado==0)
        {
         if(sube && baja)
            return("Rompió los dos lados a la vez: no se puede saber");
         if(sube || baja)
           {
            lado=(sube ? 1 : -1);
            t=(sube ? "al alza" : "a la baja");
            fuera=(sube ? r[k].close>r[p].high : r[k].close<r[p].low);
           }
        }
      else
         if(lado>0 ? baja : sube)
            return("Judas swing: rompió "+t+" y luego al revés");
     }
   if(lado==0)
      return("Aún no ha roto la primera vela");
   return(fuera ? "Ruptura "+t+": la vela cerró fuera" : "Posible Judas "+t+": la vela cerró dentro");
  }

//--- Velas desde el 1 de enero de hace InpAnios años
int Cargar(MqlRates &r[])
  {
   MqlDateTime f;
   TimeToStruct(TimeCurrent(),f);
   int anio=f.year-InpAnios;
   return(CopyRates(_Symbol,PERIOD_M5,(datetime)(((long)(anio-1970)*365+(anio-1969)/4)*86400),TimeCurrent(),r));
  }

color Letra() { return(InpColorTexto==clrNONE ? (color)ChartGetInteger(0,CHART_COLOR_FOREGROUND) : InpColorTexto); }

//--- Todo el cálculo. Se repite con cada vela de 5 minutos. En la práctica solo avisa, no dibuja
bool Analizar()
  {
   color letra=Letra();
   bool pinta=(gModo==0);
   gDesfase=BuscarDesfase();
   MqlRates r[];
   int n=Cargar(r);
   if(pinta)
      Fondo();
   if(n<1000)
     {
      if(pinta)
         Texto(0,"Bajando el historial de 5 minutos...",letra);
      return(false);
     }
   if(pinta)
     {
      ObjectsDeleteAll(0,PRE+"N");
      ObjectsDeleteAll(0,PRE+"D");
     }
   int cerradas=0,ganadas=0,hoy=Dia(r[n-1].time);
   if(hoy!=gHoy && pinta)
      ObjectsDeleteAll(0,PRE+"B");   // día nuevo: casilla vacía
   gHoy=hoy;
   double suma=0.0;
   datetime desde=0;
   string aviso="",x[LINEAS],titulo="ESPERA A LAS "+Reloj(ABRE+5),minimo=DoubleToString(InpVolumen,2),diario="";
   color tono=letra;
   for(int i=0; i<LINEAS; i++)
      x[i]="";
   if(Minuto(r[n-1].time)==ABRE-5)
      aviso="en 5 minutos abre Nueva York. Ten VTI a mano";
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
      int s=(r[p].close>r[p].open ? 1 : r[p].close<r[p].open ? -1 : 0),c=0;
      double alto=r[p].high,bajo=r[p].low,veces=0.0;
      int si=Regla(d,s,veces,c);     // 1 se opera, -1 no, 0 falta el dato de VTI
      SOp o;
      Simular(r,p,fin,(eshoy ? n-1 : -1),s,o);
      if(o.e>=0 && o.z<0 && !eshoy)
         o.z=fin-1;                  // sesión corta: se cierra con la última vela
      if(si>0 && desde==0)
         desde=r[p].time;
      if(pinta && hoy-d<InpDibuja)
         Caja(PRE+"D"+IntegerToString(d),r[p].time,alto,r[p].time+(CADUCA-ABRE)*60,bajo,InpColorVela,"Primera vela de Nueva York: "+Precio(bajo)+" a "+Precio(alto)+". "+Lectura(r,p,(eshoy ? n-1 : fin)));
      if(o.e>=0)
        {
         string id=PRE+"N"+IntegerToString(d);
         datetime hasta=(o.z<0 ? r[n-1].time : o.cierre ? r[o.z].time : r[o.z].time+VELA);
         if(pinta)
           {
            Linea(id+"A",r[o.e].time,o.entrada,hasta,o.sale,(si<=0 ? clrGray : o.g>0.0 ? InpColorSi : InpColorNo),(si>0 ? 3 : 1),
                  StringFormat("%s %s%s  %+.2fR (R = lo arriesgado)",(s>0 ? "Compra" : "Venta"),(o.z<0 ? "abierta" : "cerrada"),(si>0 ? "" : si<0 ? ", no cuenta: "+PorQueNo(veces) : ", no cuenta: falta VTI"),o.g));
            Linea(id+"S",r[o.e].time,o.stop,hasta,o.stop,InpColorNo,1,"Stop "+Precio(o.stop));
            Linea(id+"T",r[o.e].time,o.meta,hasta,o.meta,InpColorSi,1,"Objetivo "+Precio(o.meta));
           }
         if(o.z>=0 && si>0)
           {
            cerradas++;
            suma+=o.g;
            if(o.g>0.0)
               ganadas++;
           }
        }
      if(veces>0.0 && (!eshoy || o.z>=0 || !o.vale || o.anulada || o.caducada))
         diario+=StringFormat("%s;%.2f;%s;%s;%s;%s;%s;%s\r\n",Fecha(d),veces,(c==0 ? "" : Color(c)),Color(s),(si>0 && o.vale ? (s>0 ? "compra" : "vende") : "no"),
                              (o.e>=0 ? Precio(o.entrada) : ""),(o.e>=0 ? Precio(o.sale) : ""),(o.e>=0 ? StringFormat("%+.2f",o.g) : ""));
      if(!eshoy)
         continue;
      //--- el panel de hoy
      x[1]="Vela de las "+Reloj(ABRE)+": "+Precio(bajo)+" a "+Precio(alto)+(s==0 ? ", plana" : ", "+Color(s));
      x[2]=(veces<=0.0 ? "Falta VTI: escribe su volumen y pulsa su color" : StringFormat("VTI: %.2f, ",veces)+(c==0 ? "falta su color" : Color(c)));
      x[8]=Lectura(r,p,n-1);
      if(!o.vale)
        {
         titulo="HOY NO SE OPERA";
         x[3]=(s==0 ? "La primera vela no tiene color" : "La primera vela es demasiado pequeña");
         continue;
        }
      if(si<0)
        {
         titulo="HOY NO SE OPERA";
         x[3]=PorQueNo(veces);
         continue;
        }
      double l=Lotes((o.e>=0 ? o.entrada : o.nivel),o.dist);
      x[3]=(o.e>=0 ? "Entró a "+Precio(o.entrada) : (s>0 ? "Orden: Buy Stop en " : "Orden: Sell Stop en ")+Precio(o.nivel));
      x[4]="Stop (S/L) "+Precio(o.stop)+", objetivo (T/P) "+Precio(o.meta);
      x[5]=(l>0.0 ? StringFormat("Para arriesgar el %.1f %%: %.2f lotes",InpRiesgo,l)
            : AccountInfoDouble(ACCOUNT_BALANCE)<=0.0 ? "Entra en tu cuenta para que calcule los lotes" : "Con ese riesgo, tu saldo no llega al tamaño mínimo");
      if(o.e>=0)
         x[5]=StringFormat("%s %+.1fR",(o.z<0 ? "Va" : "Resultado:"),o.g);
      if(o.anulada)
        {
         titulo="ANULA LA ORDEN: ROMPIÓ AL REVÉS";
         if(o.fuera==n-2)
            aviso="anula la orden: ha roto por el otro lado";
        }
      else
         if(o.caducada)
           {
            titulo="HOY NO HA ENTRADO";
            if(o.fuera==n-1)
               aviso="son las "+Reloj(CADUCA)+": si la orden no ha entrado, bórrala";
           }
         else
            if(o.e<0)
              {
               titulo=(si==0 ? "¿QUÉ MARCA VTI?" : s>0 ? "COMPRA: PON LA ORDEN" : "VENDE: PON LA ORDEN");
               tono=(si==0 ? letra : s>0 ? InpColorSi : InpColorNo);
               if(p==n-2)
                  aviso=(si>0 ? "" : StringFormat("si VTI llega a %s y su vela también es %s, ",minimo,Color(s)))+
                        StringFormat("%s en %s: stop %s, objetivo %s, %.2f lotes. Caduca a las %s",(s>0 ? "Buy Stop" : "Sell Stop"),Precio(o.nivel),Precio(o.stop),Precio(o.meta),l,Reloj(CADUCA));
              }
            else
               if(o.z<0)
                 {
                  titulo=(s>0 ? "COMPRA EN MARCHA" : "VENTA EN MARCHA");
                  tono=(s>0 ? InpColorSi : InpColorNo);
                 }
               else
                 {
                  titulo=(o.motivo=="stop" ? "HOY HA SALTADO EL STOP" : o.motivo=="objetivo" ? "OBJETIVO CONSEGUIDO" : "CIERRA SI SIGUE ABIERTA");
                  if(o.cierre && o.z==n-1)
                     aviso="son las "+Reloj(CIERRA)+": cierra la operación";
                 }
      if(si==0 && (o.e>=0 || o.caducada || o.anulada))
        {
         titulo="FALTA EL DATO DE VTI";
         tono=letra;
        }
     }
   if(x[1]=="")
      x[1]="Aún no ha cerrado la primera vela de Nueva York";
   x[6]="La orden caduca a las "+Reloj(CADUCA)+"; cierra todo a las "+Reloj(CIERRA);
   x[7]=(cerradas>0 ? StringFormat("Con tu bróker desde %s: %d, gana %.0f %%, suma %+.1fR",TimeToString(desde,TIME_DATE),cerradas,100.0*ganadas/cerradas,suma)
                    : "Aún no hay operaciones pasadas para medir");
   if(pinta)
     {
      Texto(0,titulo,tono);
      for(int i=1; i<LINEAS; i++)
         Texto(i,x[i],letra);
      Botones();
     }
   int turno=hoy*2+(Minuto(r[n-1].time)>=CIERRA ? 1 : 0);
   if(turno!=gDiario)
     {
      gDiario=turno;
      int f=FileOpen(F_DIARIO,FILE_WRITE|FILE_TXT|FILE_ANSI);
      if(f!=INVALID_HANDLE)
        {
         FileWriteString(f,"fecha;volumen VTI;color VTI;color S&P;regla;entrada;salida;R\r\n"+diario);
         FileClose(f);
        }
     }
   if(r[n-1].time>gAviso)            // solo hacia delante: al recargar el historial la última vela va y viene
     {
      if(gAviso>0 && aviso!="")
         Avisar(aviso);
      gAviso=r[n-1].time;
     }
   return(true);
  }

//+------------------------------------------------------------------+
//| Práctica: días pasados, vela a vela                              |
//+------------------------------------------------------------------+
void LeerPractica()
  {
   ArrayResize(gHechos,0);
   gBien=0;
   gSuma=0.0;
   int f=FileOpen(F_PRACTICA,FILE_READ|FILE_TXT|FILE_ANSI);
   if(f==INVALID_HANDLE)
      return;
   while(!FileIsEnding(f))
     {
      string p[];
      if(StringSplit(FileReadString(f),';',p)<7 || (long)StringToTime(p[0])<=0)
         continue;
      int n=ArraySize(gHechos);
      ArrayResize(gHechos,n+1);
      gHechos[n]=(int)((long)StringToTime(p[0])/86400);
      if(p[4]==p[5])
         gBien++;
      gSuma+=StringToDouble(p[6]);
     }
   FileClose(f);
  }

string Decision(const int s) { return(s>0 ? "compra" : s<0 ? "vende" : "no"); }

string Llevas()
  {
   int n=ArraySize(gHechos);
   return(StringFormat("Llevas %d %s, %d bien. Tus operaciones suman %+.1fR",n,(n==1 ? "día" : "días"),gBien,gSuma));
  }

//--- Tapa todo lo que aún no ha pasado. Va en píxeles: en MetaTrader, un rectángulo atado al precio deja ver las velas de detrás
void Tapar()
  {
   int vela=(1<<(int)ChartGetInteger(0,CHART_SCALE)),x=0;      // ancho de una vela
   if(gVisto<ArraySize(gR))
      x=(int)(ChartGetInteger(0,CHART_FIRST_VISIBLE_BAR)-iBarShift(_Symbol,PERIOD_M5,gR[gVisto].time))*vela-vela/2;
   x=(int)MathMax(x,0);
   string id=PRE+"C";
   if(ObjectFind(0,id)<0)
     {
      ObjectCreate(0,id,OBJ_RECTANGLE_LABEL,0,0,0);
      ObjectSetInteger(0,id,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(0,id,OBJPROP_YDISTANCE,0);
      ObjectSetInteger(0,id,OBJPROP_YSIZE,10000);
      ObjectSetInteger(0,id,OBJPROP_XSIZE,10000);
      ObjectSetInteger(0,id,OBJPROP_BGCOLOR,ChartGetInteger(0,CHART_COLOR_BACKGROUND));
      ObjectSetInteger(0,id,OBJPROP_BORDER_TYPE,BORDER_FLAT);
      ObjectSetInteger(0,id,OBJPROP_COLOR,clrGray);
      ObjectSetInteger(0,id,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(0,id,OBJPROP_HIDDEN,true);
     }
   ObjectSetInteger(0,id,OBJPROP_XDISTANCE,x);
  }

//--- Escala fija con sitio para la operación; crece si el precio se sale
void Escala()
  {
   for(int k=gP; k<gVisto; k++)
     {
      gArriba=MathMax(gArriba,gR[k].high);
      gAbajo=MathMin(gAbajo,gR[k].low);
     }
   double aire=(gArriba-gAbajo)*0.05;
   ChartSetDouble(0,CHART_FIXED_MAX,gArriba+aire);
   ChartSetDouble(0,CHART_FIXED_MIN,gAbajo-aire);
  }

//--- Elige otro día al azar: la mitad de las veces, uno en el que se opera
bool Siguiente()
  {
   int n=ArraySize(gR),dias[2],elegido[2],fines[2];
   dias[0]=0;
   dias[1]=0;
   for(int i=0,fin=0; i<n; i=fin)
     {
      int d=Dia(gR[i].time),p=-1,semana=(d+4)%7,c=0;
      for(fin=i; fin<n && Dia(gR[fin].time)==d; fin++)
         if(Minuto(gR[fin].time)==ABRE)
            p=fin;
      if(p<0 || d>=gHoy || semana<1 || semana>5 || fin-p<60)
         continue;
      bool hecho=false;
      for(int k=ArraySize(gHechos)-1; k>=0 && !hecho; k--)
         hecho=(gHechos[k]==d);
      double veces=0.0;
      int s=(gR[p].close>gR[p].open ? 1 : gR[p].close<gR[p].open ? -1 : 0),si=Regla(d,s,veces,c);
      SOp o;
      Simular(gR,p,p+1,-1,s,o);
      if(hecho || si==0 || !o.vale)
         continue;
      int q=(si>0 ? 1 : 0);
      dias[q]++;
      if(MathRand()%dias[q]==0)      // todos con la misma probabilidad
        {
         elegido[q]=p;
         fines[q]=fin;
        }
     }
   int q=MathRand()%2;
   if(dias[q]==0)
      q=1-q;
   if(dias[q]==0)
      return(false);
   gP=elegido[q];
   gFin=fines[q];
   gVisto=gP+1;
   gLado=(gR[gP].close>gR[gP].open ? 1 : -1);
   gDecision=0;
   gModo=1;
   double dist=gR[gP].high-gR[gP].low;
   gArriba=gR[gP].high+3.0*dist;
   gAbajo=gR[gP].low-3.0*dist;
   ObjectsDeleteAll(0,PRE);
   Tapar();                          // primero la tapa, para que el panel quede encima; hasta que el gráfico se mueva, lo cubre todo
   ObjectSetInteger(0,PRE+"C",OBJPROP_XDISTANCE,0);
   Fondo();
   Escala();
   ChartNavigate(0,CHART_END,-iBarShift(_Symbol,PERIOD_M5,gR[(int)MathMin(gP+72,n-1)].time));
   Pintar();
   return(true);
  }

void Entrar()
  {
   if(_Period!=PERIOD_M5)
     {
      Alert("Para practicar, pon el gráfico en M5");
      return;
     }
   if(Cargar(gR)<1000)
      return;
   LeerPractica();
   MathSrand(GetTickCount());
   gAntes[0]=ChartGetInteger(0,CHART_SCALE);
   gAntes[1]=ChartGetInteger(0,CHART_AUTOSCROLL);
   gAntes[2]=ChartGetInteger(0,CHART_SCALEFIX);
   gAntes[3]=ChartGetInteger(0,CHART_FOREGROUND);
   gAntes[4]=ChartGetInteger(0,CHART_SHIFT);
   ChartSetInteger(0,CHART_AUTOSCROLL,false);
   ChartSetInteger(0,CHART_SHIFT,false);
   ChartSetInteger(0,CHART_FOREGROUND,false);   // las velas, por detrás de la tapa
   ChartSetInteger(0,CHART_SCALE,3);
   ChartSetInteger(0,CHART_SCALEFIX,true);
   if(!Siguiente())
     {
      gModo=0;
      DejarGrafico();
      Alert("No quedan días por practicar. Sube «Años pasados que se repasan» o borra ",F_PRACTICA);
      return;
     }
   EventKillTimer();
   EventSetMillisecondTimer(250);
  }

void DejarGrafico()
  {
   ChartSetInteger(0,CHART_SCALEFIX,gAntes[2]);
   ChartSetInteger(0,CHART_SCALE,gAntes[0]);
   ChartSetInteger(0,CHART_FOREGROUND,gAntes[3]);
   ChartSetInteger(0,CHART_SHIFT,gAntes[4]);
   ChartSetInteger(0,CHART_AUTOSCROLL,gAntes[1]);
  }

void Salir()
  {
   gModo=0;
   ObjectsDeleteAll(0,PRE);
   DejarGrafico();
   ChartNavigate(0,CHART_END,0);
   ArrayResize(gR,0);
   EventKillTimer();
   EventSetTimer(5);
   gVela=0;
   Repasar();
  }

//--- El panel y las líneas de la práctica
void Pintar()
  {
   color letra=Letra(),tono=letra;
   int d=Dia(gR[gP].time),c=0,lado=(gDecision!=0 ? gDecision : gLado);
   double veces=0.0;
   int si=Regla(d,gLado,veces,c);
   string x[LINEAS];
   SOp o;
   Simular(gR,gP,gVisto,-1,lado,o);
   for(int i=0; i<LINEAS; i++)
      x[i]="";
   x[1]="Vela de las "+Reloj(ABRE)+": "+Precio(gR[gP].low)+" a "+Precio(gR[gP].high)+", "+Color(gLado);
   x[2]=StringFormat("VTI: %.2f, ",veces)+Color(c);
   x[7]=Llevas();
   x[8]=(gModo==1 ? "" : Lectura(gR,gP,gVisto));
   ObjectsDeleteAll(0,PRE+"R");
   if(gModo==1)
     {
      x[0]="PRÁCTICA: ¿QUÉ HACES?";
      x[3]="Comprar: Buy Stop en "+Precio(gR[gP].high+gR[gP].spread*_Point);
      x[4]="Vender: Sell Stop en "+Precio(gR[gP].low);
      x[5]="El stop, al otro lado de la vela; el objetivo, el doble";
     }
   else
     {
      datetime ahora=gR[gVisto-1].time+VELA,hasta=(o.z<0 ? ahora : o.cierre ? gR[o.z].time : gR[o.z].time+VELA);
      bool mia=(gDecision!=0);
      if(!o.anulada && (!o.caducada || o.e>=0))
        {
         Linea(PRE+"RS",gR[gP].time,o.stop,hasta,o.stop,(mia ? InpColorNo : clrGray),1,"Stop");
         Linea(PRE+"RT",gR[gP].time,o.meta,hasta,o.meta,(mia ? InpColorSi : clrGray),1,"Objetivo");
         if(o.e<0)
            Linea(PRE+"RN",gR[gP].time,o.nivel,hasta,o.nivel,(mia ? InpColorVela : clrGray),1,"Orden");
         else
            Linea(PRE+"RA",gR[o.e].time,o.entrada,hasta,o.sale,(!mia ? clrGray : o.g>0.0 ? InpColorSi : InpColorNo),3,"Operación");
        }
      string pasa=(o.z>=0 ? StringFormat("%s %+.1fR",(o.motivo=="stop" ? "Saltó el stop:" : o.motivo=="objetivo" ? "Llegó al objetivo:" : "Cerrada por hora:"),o.g)
                   : o.e>=0 ? StringFormat("Dentro, va %+.1fR",o.g) : o.anulada ? "Rompió al revés: orden anulada" : o.caducada ? "La orden caducó sin entrar" : "Orden puesta, sin entrar");
      x[0]=(gDecision==0 ? "NO OPERAS" : gDecision>0 ? "COMPRAS" : "VENDES");
      x[3]=(mia ? pasa : "Si hubieras entrado: "+pasa);
      if(gModo==3)
        {
         int regla=(si>0 ? gLado : 0);
         bool bien=(gDecision==regla);
         x[0]=(bien ? "BIEN: " : "MAL: ")+(mia ? (o.e>=0 ? StringFormat("%+.1fR",o.g) : "NO ENTRÓ") : "NO OPERASTE");
         tono=(bien ? InpColorSi : InpColorNo);
         x[4]=(regla==0 ? "La regla: no operar. "+PorQueNo(veces) : regla>0 ? "La regla: comprar" : "La regla: vender");
         x[5]=(bien ? "Has seguido la regla, que es lo que cuenta" : "Aunque ganes, no era la regla");
         if(!bien && regla!=0)
           {
            SOp w;
            Simular(gR,gP,gFin,-1,regla,w);
            x[5]=(w.e>=0 ? StringFormat("Con la regla: %+.1fR",w.g) : "Con la regla, la orden no habría entrado");
           }
         x[6]="Era el "+Fecha(d);
        }
      else
         x[6]="Son las "+Reloj(Minuto(ahora));
     }
   Texto(0,x[0],tono);
   for(int i=1; i<LINEAS; i++)
      Texto(i,x[i],letra);
   Botones();
   ChartRedraw();
  }

//--- Destapa una vela, o todas
void Avanza(const bool todo)
  {
   SOp o;
   int lado=(gDecision!=0 ? gDecision : gLado);
   do
     {
      gVisto++;
      Simular(gR,gP,gVisto,-1,lado,o);
     }
   while(todo && gVisto<gFin && o.z<0 && !o.anulada && !o.caducada);
   if(o.z>=0 || o.anulada || o.caducada || gVisto>=gFin)
     {
      int d=Dia(gR[gP].time),c=0,n=ArraySize(gHechos);
      double veces=0.0,g=(gDecision!=0 && o.e>=0 ? o.g : 0.0);
      int regla=(Regla(d,gLado,veces,c)>0 ? gLado : 0);
      gModo=3;
      ArrayResize(gHechos,n+1);
      gHechos[n]=d;
      gSuma+=g;
      if(gDecision==regla)
         gBien++;
      int f=FileOpen(F_PRACTICA,FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI);
      if(f!=INVALID_HANDLE)
        {
         FileSeek(f,0,SEEK_END);
         FileWriteString(f,StringFormat("%s;%.2f;%s;%s;%s;%s;%.2f\r\n",Fecha(d),veces,Color(c),Color(gLado),Decision(gDecision),Decision(regla),g));
         FileClose(f);
        }
     }
   Escala();
   Tapar();
   Pintar();
  }

//+------------------------------------------------------------------+
//| Eventos                                                          |
//+------------------------------------------------------------------+
void OnChartEvent(const int id,const long &lparam,const double &dparam,const string &sparam)
  {
   if(id==CHARTEVENT_CHART_CHANGE && gModo>0)
     {
      Tapar();
      ChartRedraw();
     }
   if((id!=CHARTEVENT_OBJECT_CLICK && id!=CHARTEVENT_OBJECT_ENDEDIT) || StringFind(sparam,PRE+"B")!=0)
      return;
   string b=StringSubstr(sparam,StringLen(PRE)+1);
   if(id==CHARTEVENT_OBJECT_ENDEDIT || b=="G" || b=="R")
     {
      if(gModo!=0 || gHoy==0)
         return;
      double v=0.0;
      int c=0;
      DatoVTI(gHoy,v,c);
      if(id==CHARTEVENT_OBJECT_ENDEDIT)
        {
         string t=ObjectGetString(0,sparam,OBJPROP_TEXT),cifras="";
         for(int i=0; i<StringLen(t); i++)
           {
            int x=(int)StringGetCharacter(t,i);
            if(x>='0' && x<='9')
               cifras+=StringSubstr(t,i,1);
            if(x=='.' || x==',')
               cifras+=".";
           }
         v=StringToDouble(cifras);
         if(v<=0.0 || v>100.0)       // no es un volumen: se deja como estaba
            v=0.0;
        }
      else
         c=(b=="G" ? 1 : -1);
      Anotar(gHoy,v,c);
      GuardarVTI();
      ObjectsDeleteAll(0,PRE+"BV");
      gDiario=0;
      gVela=0;
      Repasar();
      return;
     }
   if(id!=CHARTEVENT_OBJECT_CLICK)
      return;
   if(b=="P" && gModo==0 && gHoy>0)
      Entrar();
   else
      if(b=="X" && gModo>0)
         Salir();
      else
         if(gModo==1 && (b=="C" || b=="S" || b=="N"))
           {
            gDecision=(b=="C" ? 1 : b=="S" ? -1 : 0);
            gModo=2;
            Pintar();
           }
         else
            if(gModo==2 && b=="T")
               Avanza(true);
            else
               if(gModo==3 && b=="D" && !Siguiente())
                 {
                  Salir();
                  Alert("No quedan días por practicar. Sube «Años pasados que se repasan» o borra ",F_PRACTICA);
                 }
   ChartRedraw();
  }

int OnInit()
  {
   IndicatorSetString(INDICATOR_SHORTNAME,"Apertura de Nueva York");
   gVela=0;
   gAviso=0;
   gModo=0;
   gHoy=0;
   gDiario=0;
   LeerVTI();
   EventSetTimer(5);                 // con el mercado parado no llegan precios: se reintenta solo
   if(InpAnios<0 || InpAnios>20 || InpRiesgo<=0.0 || InpVolumen<0.0 || InpObjetivo<=0.0 || InpTuHora<-12 || InpTuHora>20)
      return(INIT_PARAMETERS_INCORRECT);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   if(gModo>0)
      DejarGrafico();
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
   if(gModo==2)
      Avanza(false);
   if(gModo>0)
     {
      Tapar();                       // por si se ha movido el gráfico
      ChartRedraw();
     }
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
