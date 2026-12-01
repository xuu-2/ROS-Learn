"""Lab04: the manual explicitly allows generated Gaussian-noise signals."""
from support import DATA,EVID
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
rng=np.random.default_rng(42);t=np.linspace(0,20,400);truth=.15+.04*np.sin(t)
raw=truth+rng.normal(0,.03,t.size);est=[];x=raw[0];p=.01
for z in raw:
    p+=.00001;k=p/(p+.03**2);x+=k*(z-x);p*=1-k;est.append(x)
np.savetxt(DATA/'lab04_filter.csv',np.column_stack([t,truth,raw,est]),delimiter=',',header='t_s,synthetic_truth,raw,kalman',comments='')
plt.figure(figsize=(10,4));plt.plot(t,raw,alpha=.4,label='Raw (seed=42, synthetic Gaussian noise)');plt.plot(t,truth,label='Truth');plt.plot(t,est,label='1D Kalman')
plt.legend();plt.xlabel('Time (s)');plt.ylabel('Velocity (m/s)');plt.tight_layout();plt.savefig(EVID/'lab04_filter.png',dpi=150)
print('raw RMSE',np.sqrt(np.mean((raw-truth)**2)),'filtered RMSE',np.sqrt(np.mean((np.array(est)-truth)**2)))
