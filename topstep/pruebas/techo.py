# Techo matematico: cuanto habria que acertar. Ronda = llegar a +100 antes que a -100 con ventaja mu y desviacion s por noche.
import numpy as np
def ganar(mu,s,b=0.,o=100.6,q=99.):
    k=2*mu/s**2; return (1-np.exp(-k*(q+b)))/(1-np.exp(-k*(q+o))) if abs(k)>1e-12 else (q+b)/(q+o)
s=153*.6
for mu,t in((-2.22,'sin ventaja, con coste'),(0,'cara o cruz'),(.064*153-2.22,'la senal medida'),(.097*153-2.22,'la mejor senal (sobre su media)'),(.2*153-2.22,'el doble de la mejor'),(.4*153-2.22,'cuatro veces la mejor')):
    p=ganar(mu,s); print(f"{t:34} ventaja {mu:+6.1f}$/noche, Sharpe anual si fuera a diario {mu/s*252**.5:+.1f} | gana una ronda {p:.0%} | cobra (3 intentos + 1) {(1-(1-p)**3)*p:.0%} | con Launchpad {1-(1-(1-(1-p)**3)*p)*(1-p*p):.0%}")
