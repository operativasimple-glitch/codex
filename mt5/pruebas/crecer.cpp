// Plan para crecer: de una cuenta FTMO EE. UU. (1 paso) a cuatro de 100.000. Lo compila y lanza crecer.py.
// Entrada: por noche, senal y resultado del Nasdaq y del oro en movimientos diarios normales. Se sortean bloques de 20 noches reales.
#include <bits/stdc++.h>
using namespace std; typedef double D;
struct Noche{int zn,zo; D xn,xo;}; vector<Noche> H; D mn=0,mo=0; // mn, mo: ventaja media medida
struct Rnd{uint64_t s; Rnd(uint64_t n):s(0x9E3779B97F4A7C15ull*(n+1)|1){for(int i=0;i<5;i++)u();} D u(){s^=s<<13;s^=s>>7;s^=s<<17;return (s>>11)*0x1p-53;}};
struct Camino{Rnd&r;int i=0,q=0; const Noche&sig(){ if(!q){i=r.u()*(H.size()-20);q=20;} q--; return H[i++]; }};
const D TAM[4]={10,25,50,100},PRECIO[4]={89,229,359,579}; // miles de $ y $; leido el 26/12/2026
struct Cuenta{int k=0;bool fond=false;int espera=0,dias=0,ops=0;D b=0,pico=0,mejor=0;}; // b: ganancia en % del balance inicial
// resultado de una noche con stop en -s y objetivo en a; in: cuanto se mueve el precio por el camino
D noche(D x,D a,D s,Rnd&r,D in){ D v=in*in,pa=x>=a?1:exp(-2*a*(a-x)/v),ps=x<=-s?1:exp(-2*s*(s+x)/v),t=max(pa+ps,1.),u=r.u(); return u<pa/t?a:u<(pa+ps)/t?-1.05*s:x; }
enum{NADA,ROTA,COBRO,APROBADA};
int paso(Cuenta&c,D riesgo,D quita,const Noche&d,Rnd&r,D&pago){
  if(c.espera>0){c.espera--;return NADA;} c.dias+=c.ops>0;
  if(c.fond&&c.b>=1&&c.mejor<=.5*c.b+1e-9){ if(c.dias<10)return NADA; pago=c.b*TAM[c.k]*9; c.b=c.pico=c.mejor=0;c.dias=c.ops=0;c.espera=3; return COBRO; } // 14 dias, mejor dia <=50%, 90% para ti
  D dia=0,R0=d.zn&&d.zo?min(riesgo,1.25):riesgo; // si salen las dos, 1,25% cada una: el limite diario es del 3%
  for(int o=0;o<2;o++){ if(!(o?d.zo:d.zn))continue; D s=o?2:1,suelo=max(c.pico,0.)-10,R=min({R0,(c.b-suelo-.1)/1.05,(3+min(dia,0.)-.1)/1.05})/s; if(R<.03){if(c.b-suelo<.2)return ROTA;continue;}
    D a=c.fond||c.b>=10?1e9:(10-c.b)/R,g=R*noche((o?d.xo:d.xn)-quita*(o?mo:mn),a,s,r,o?.72:.62); c.b+=g;dia+=g;c.ops++; if(c.b<=suelo+.15)return ROTA; }
  c.mejor=max(c.mejor,dia); c.pico=max(c.pico,c.b);
  if(!c.fond&&c.b>=10-1e-9&&c.mejor<=.5*c.b+1e-9){int k=c.k;c=Cuenta();c.k=k;c.fond=true;c.espera=3;return APROBADA;} return NADA; }
int main(int n,char**v){ ifstream f(v[1]); Noche d; while(f>>d.zn>>d.xn>>d.zo>>d.xo)H.push_back(d); int cn=0,co=0; for(auto&h:H){ if(h.zn)mn+=max(h.xn,-1.05),cn++; if(h.zo)mo+=max(h.xo,-2.1),co++; } mn/=cn;mo/=co;
  D quita=atof(v[2]),riesgo=atof(v[3]); const int N=20000,M=36; printf("== queda el %.0f%% de la ventaja, riesgo %.2f%%\n",100-100*quita,riesgo);
  for(auto [nc,k]:vector<pair<int,int>>{{1,0},{1,1},{1,2},{1,3},{4,3}}){ Rnd r(7); Camino C{r}; vector<Cuenta> L(nc); D neto=-nc*PRECIO[k],an=0; long mes=0,con=0,cob=0; bool hay=false; vector<D> A; for(int j=0;j<nc;j++){L[j].k=k;L[j].espera=5*j;}
    for(long t=0;t<252L*15000;t++){ const Noche q=C.sig(); for(auto&c:L){ D p=0; int s=paso(c,riesgo,quita,q,r,p); if(s==ROTA){c=Cuenta();c.k=k;c.espera=1;p=-PRECIO[k];} else if(s==COBRO){hay=true;cob++;} neto+=p;an+=p; } if(t%21==20){mes++;con+=hay;hay=false;} if(t%252==251){A.push_back(an);an=0;} }
    sort(A.begin(),A.end()); printf("%d x %3.0f.000: media %5.0f $/mes, cobra en %.1f meses al ano; ano malo (1 de 10) %6.0f, normal %6.0f, bueno (1 de 10) %6.0f\n",nc,TAM[k],neto/mes,12.*con/mes,A[A.size()/10],A[A.size()/2],A[A.size()*9/10]); }
  // crecer: empieza con el dinero de una cuenta de 10.000 y gasta en cuentas nuevas la mitad de lo que haya en el bote, hasta 400.000 en total
  for(int ini:{1,2}){ vector<vector<D>> neto(M+1,vector<D>(N)); vector<int> cobro(M+1),cien(M+1),fin(M+1); D prim=0;long np=0;
    for(int n=0;n<N;n++){ Rnd r(n); Camino C{r}; D bote=ini*PRECIO[0]; vector<Cuenta> L; int mc=99,m100=99; for(int t=0;t<M*21;t++){ const Noche q=C.sig(); D tot=0; for(auto&c:L)tot+=TAM[c.k];
        if(L.empty()||t%5==0)for(;;){ int k=3; while(k>=0&&(PRECIO[k]>(L.empty()?bote:bote/2)||tot+TAM[k]>400))k--; if(ini==2&&L.empty()&&mc==99)k=min(k,0); if(k<0||L.size()>=6)break; bote-=PRECIO[k]; Cuenta c;c.k=k;L.push_back(c);tot+=TAM[k]; if(mc==99)break; }
        for(size_t j=0;j<L.size();){ D p=0; int s=paso(L[j],riesgo,quita,q,r,p); if(s==COBRO){bote+=p;if(mc==99){mc=t/21+1;prim+=p;np++;}} if(s==ROTA)L.erase(L.begin()+j);else j++; }
        D fo=0; for(auto&c:L)if(c.fond)fo+=TAM[c.k]; if(fo>=100&&m100==99)m100=t/21+1; if(t%21==20){int m=t/21+1;neto[m][n]=bote-ini*PRECIO[0];fin[m]+=L.empty()&&bote<PRECIO[0];} }
      for(int m=1;m<=M;m++){cobro[m]+=mc<=m;cien[m]+=m100<=m;} }
    printf("empezando con %d $ (primer cobro medio %.0f $)\n",ini*89,prim/max(1L,np)); for(int m:{3,6,12,18,24,36}){ auto z=neto[m];sort(z.begin(),z.end()); printf("  mes %2d: ha cobrado %2.0f%%, sin cuenta ni dinero %2.0f%%, 100.000 o mas fondeados %2.0f%% | bote menos lo puesto: 1 de 4 peor %5.0f, normal %5.0f, 1 de 4 mejor %5.0f, 1 de 10 mejor %6.0f\n",m,100.*cobro[m]/N,100.*fin[m]/N,100.*cien[m]/N,z[N/4],z[N/2],z[3*N/4],z[9*N/10]); } }
}
