"""Stored evaluation time chart; no sensor/model calls."""
import json,sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(sys.argv[1]);folder=root/'temporal-analysis';rows=json.loads((folder/'evaluation-6dof.json').read_text());start=min(r['time'] for r in rows)
fig,ax=plt.subplots(3,1,figsize=(12,8),sharex=True)
for direction,color in [('front','tab:blue'),('left','tab:orange')]:
 for state,marker in [('MEASURED_REAR','.'),('PREDICTED','x')]:
  rr=[r for r in rows if r['direction']==direction and r['state']==state]
  ax[0].scatter([r['time']-start for r in rr],[r['gap_m'] for r in rr],s=14,marker=marker,c=color,label=direction+' '+state)
  ax[1].scatter([r['time']-start for r in rr],[r['error_m'] for r in rr],s=14,marker=marker,c=color)
 rr=[r for r in rows if r['direction']==direction];states={'LOST':0,'AMBIGUOUS':1,'PREDICTED':2,'SIDE_ONLY':3,'MEASURED_REAR':4}
 ax[2].plot([r['time']-start for r in rr],[states[r['state']] for r in rr],label=direction,alpha=.7)
rr=[r for r in rows if r['direction']=='front'];ax[0].plot([r['time']-start for r in rr],[r['reference_6dof_gap_m'] for r in rr],color='black',label='GT bbox rear reference (eval only)')
ax[0].legend(fontsize=7,ncol=2);ax[0].set_ylabel('path gap (m)');ax[1].set_ylabel('estimate - reference (m)');ax[1].axhline(0,color='gray');ax[2].set_yticks(range(5),['LOST','AMBIG','PRED','SIDE','REAR']);ax[2].set_xlabel('observation time (s)');ax[2].legend()
for a in ax:
 a.axvline(2,color='gray',linestyle=':');a.axvline(14,color='gray',linestyle=':');a.grid(alpha=.2)
fig.suptitle('Stationary ego / moving NPC: diagnostic only, control_valid=False')
fig.tight_layout();fig.savefig(folder/'timeline.png',dpi=140);plt.close(fig)
