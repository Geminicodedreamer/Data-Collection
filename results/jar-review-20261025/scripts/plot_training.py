"""Plot all full GAIN/BRITS loss histories; smoke scores are excluded."""
import argparse,csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args()
rows=list(csv.DictReader((a.root/'analysis/training_curves.csv').open()))
datasets=sorted({r['dataset'] for r in rows});assert len(datasets)==7
fig,axes=plt.subplots(7,2,figsize=(12,19),sharex=True,constrained_layout=True)
colors=['#2064ad','#bc4a2e','#27815d']
for i,d in enumerate(datasets):
 for j,m in enumerate(('gain','brits')):
  ax=axes[i,j]
  for seed in (0,1,2):
   rr=[r for r in rows if r['dataset']==d and r['method']==m and int(r['external_fit_seed'])==seed]
   rr.sort(key=lambda r:int(r['step']));assert len(rr)==256
   x=np.array([int(r['step']) for r in rr]);y=np.array([float(r['loss']) for r in rr])
   ax.plot(x,y,color=colors[seed],alpha=.20,linewidth=.6)
   ax.plot(x[15:],np.convolve(y,np.ones(16)/16,mode='valid'),color=colors[seed],linewidth=1.3,label=f'fit seed {seed}')
  ax.set_title(f'{d} — {m.upper()}',fontsize=10)
  ax.set_ylabel('Training objective');ax.set_xlim(1,256);ax.grid(alpha=.18)
  if i==0:ax.legend(fontsize=8)
  if i==6:ax.set_xlabel('Update')
fig.suptitle('Local GAIN / BRITS adaptations: all 256-update full fits\nFaint: raw loss; solid: 16-update trailing mean. Different objectives are not comparable across methods.',fontsize=12)
out=a.root/'figures';out.mkdir(exist_ok=True)
fig.savefig(out/'deep_training_curves.png',dpi=160)
fig.savefig(out/'deep_training_curves.pdf',metadata={'CreationDate':None,'ModDate':None})
plt.close(fig)
print('Saved full training curves; 42 fits, no smoke curves included')
