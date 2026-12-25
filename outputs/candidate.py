import numpy as np
def patch(a,x,y):
    return a[y-13:y+17,x-32:x+96]
def features(p):
    # Sample the level badge and the full horizontal band independently.
    p=np.asarray(p,dtype='f')/255
    n=len(p)
    badge=p[:,:,:32].reshape(n,10,3,16,2,3).mean((2,4,5))
    band=p[:,:,32:].reshape(n,10,3,16,6,3).mean((2,4))
    return np.concatenate([badge.reshape(n,-1),band.reshape(n,-1)],axis=1)-.32
from pathlib import Path
with np.load(Path(__file__).with_name('badge.npz')) as f:
    W,V,B,C=f.values()
def probs(p):
    return (np.maximum(features(p)@W+B,0)@V+C).ravel()
def valid(patches):
    z=probs(patches)
    a=np.asarray(patches,dtype='i2')
    r,g,b=a[:,:,:32,:].transpose(3,0,1,2)
    gold=(r>130)&(g>102)&(b<g-28)&(r-g<85)
    black=(a[:,9:21,9:25,:].max(3)<90).mean((1,2))
    light=(a[:,8:22,11:24,:].min(3)>125).sum((1,2))
    ring=(gold[:,:,:11].sum((1,2))>=6)&(gold[:,:,23:].sum((1,2))>=6)
    return (z>=-1.09861)|((z>=-6)&ring&(black>.28)&(light>=9))
