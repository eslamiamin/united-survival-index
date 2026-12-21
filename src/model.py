import numpy as np, pandas as pd
from itertools import permutations
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
cur=pd.read_csv(ROOT/'data/current.csv',parse_dates=['Date']).sort_values('Date',kind='stable')
prev=pd.read_csv(ROOT/'data/previous.csv',parse_dates=['Date'])
assert len(set(cur.HomeTeam)|set(cur.AwayTeam))==20
assert not cur.duplicated(['HomeTeam','AwayTeam']).any()
assert cur[['FTHG','FTAG']].notna().all().all() and (cur[['FTHG','FTAG']]>=0).all().all()
assert (cur[['FTHG','FTAG']]%1==0).all().all()
def table(d,teams):
 p=np.zeros(len(teams)); g=p.copy(); f=p.copy(); n=p.copy(); idx={t:i for i,t in enumerate(teams)}
 for _,h,a,x,y in d.itertuples(index=False,name=None):
  i,j=idx[h],idx[a];p[i]+=3*(x>y)+(x==y);p[j]+=3*(y>x)+(x==y);g[i]+=x-y;g[j]+=y-x;f[i]+=x;f[j]+=y;n[i]+=1;n[j]+=1
 return p,g,f,n

from scipy.optimize import minimize
import json
teams=sorted(set(cur.HomeTeam)|set(cur.AwayTeam)); k=len(teams); ix={t:i for i,t in enumerate(teams)}; j=ix['Man United']; p,g,f,n=table(cur,teams)
train=pd.concat([prev,cur]);train=train[train.HomeTeam.isin(teams)&train.AwayTeam.isin(teams)]; h=train.HomeTeam.map(ix).to_numpy();a=train.AwayTeam.map(ix).to_numpy();x=train.FTHG.to_numpy();y=train.FTAG.to_numpy();w=2**(-(cur.Date.max()-train.Date).dt.days.to_numpy()/365)
U=np.zeros((len(h),42));V=U.copy(); rr=np.arange(len(h));U[rr,h]=1;U[rr,k+a]=-1;U[:,-2:]=1;V[rr,a]=1;V[rr,k+h]=-1;V[:,-2]=1
reg=np.r_[np.full(40,8),0,0]
def obj(b):
 u=U@b;v=V@b; eu=np.exp(u);ev=np.exp(v);return np.sum(w*(eu-x*u+ev-y*v))+.5*np.sum(reg*b*b), U.T@(w*(eu-x))+V.T@(w*(ev-y))+reg*b
b=minimize(obj,np.r_[np.zeros(40),.2,.2],jac=True,method='L-BFGS-B',options={'ftol':1e-12}).x
H=U.T@((w*np.exp(U@b))[:,None]*U)+V.T@((w*np.exp(V@b))[:,None]*V)+np.diag(reg)
N=100000
played=set(zip(cur.HomeTeam,cur.AwayTeam)); fixtures=[(ht,at) for ht,at in permutations(teams,2) if (ht,at) not in played];assert len(fixtures)==380-len(cur)
out={}
for uncertain in [False,True]:
 rng=np.random.default_rng(42); B=rng.multivariate_normal(b,np.linalg.inv(H),N) if uncertain else np.broadcast_to(b,(N,42)); P=np.tile(p,(N,1));G=np.tile(g,(N,1));F=np.tile(f,(N,1)); outcomes={}
 for ht,at in fixtures:
  i,l=ix[ht],ix[at]; X=rng.poisson(np.exp(B[:,-2]+B[:,-1]+B[:,i]-B[:,k+l]));Y=rng.poisson(np.exp(B[:,-2]+B[:,l]-B[:,k+i])); P[:,i]+=3*(X>Y)+(X==Y);P[:,l]+=3*(Y>X)+(X==Y);G[:,i]+=X-Y;G[:,l]+=Y-X;F[:,i]+=X;F[:,l]+=Y
  if j in (i,l):outcomes[(ht,at)]=np.sign(X-Y)*(1 if j==i else -1)
 ranks=np.argsort(np.argsort(-(P*1000000+G*1000+F+rng.random(P.shape)*.01),axis=1),axis=1)+1; R=ranks[:,j]>=18
 rows=[]
 for (ht,at),o in outcomes.items():
  risks=[float(R[o==v].mean()) if (o==v).any() else None for v in [1,0,-1]];rows.append(dict(home=ht,away=at,win=risks[0],draw=risks[1],loss=risks[2],criticality=risks[2]-risks[0] if risks[2] is not None and risks[0] is not None else 0))
 schedule=pd.read_csv(ROOT/'data/fixtures.csv'); keys=[(h,a) for h,a in zip(schedule.HomeTeam,schedule.AwayTeam) if (h,a) in outcomes][:3]; scenarios=[]
 from itertools import product
 for seq in product([1,0,-1],repeat=len(keys)):
  mask=np.logical_and.reduce([outcomes[key]==v for key,v in zip(keys,seq)]) if keys else np.ones(N,dtype=bool);scenarios.append(dict(scenario=''.join({1:'W',0:'D',-1:'L'}[v] for v in seq),count=int(mask.sum()),risk=float(R[mask].mean()) if mask.any() else None))
 out[str(uncertain)]=dict(fixtures=keys,teams=[dict(name=t,risk=float((ranks[:,i]>=18).mean()),points=int(p[i]),played=int(n[i]),gd=int(g[i])) for i,t in enumerate(teams)], ranks=[float((ranks[:,j]==r).mean()) for r in range(1,21)], curve=[dict(points=int(v),count=int((P[:,j]==v).sum()),survival=float((~R[P[:,j]==v]).mean())) for v in np.unique(P[:,j]) if (P[:,j]==v).sum()>=100], quantiles=np.quantile(P[:,j],[.1,.5,.9]).tolist(), risk=float(R.mean()),points=float(P[:,j].mean()),criticality=sorted(rows,key=lambda a:-a['criticality']),scenarios=scenarios)

assert abs(sum(t['risk'] for t in out['True']['teams'])-3)<1e-9
assert sum(s['count'] for s in out['True']['scenarios'])==N
from render import render
render(out,cur.Date.max().strftime('%Y-%m-%d'),len(cur))
