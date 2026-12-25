import json,time,os
from vision import *
import library
from collections import Counter

def examples():
    import nameplate
    conflicts=set(nameplate.conflicts())
    tags=library.annotations()
    for key,_,path,row in library.body_rows():
        name=tags.get(key)
        if key in conflicts or name not in library.catalog:continue
        yield key,name,path,row['t'],True
        folder=lab/'neighbors'/key
        if (folder/'done.json').exists():
            for file in json.loads((folder/'done.json').read_text()):
                yield key,name,folder/file,row['t'],False

def fit(x,y):
    torch.manual_seed(19)
    classes,indices=np.unique(y,return_inverse=True)
    head=Head().to(device)
    classifier=torch.nn.Linear(896,len(classes),bias=False).to(device)
    opt=torch.optim.AdamW([*head.parameters(),*classifier.parameters()],lr=.002)
    inputs=torch.tensor(x,device=device)
    labels=torch.tensor(indices,device=device,dtype=torch.long)
    weight=torch.bincount(labels).float().rsqrt()
    for epoch in range(18):
        for idx in torch.randperm(len(y),device=device).split(192):
            v=head(F.dropout(inputs[idx],.16))
            loss=F.cross_entropy(22*v@norm(classifier.weight).T,labels[idx],weight)
            opt.zero_grad()
            loss.backward()
            opt.step()
    return head.down.weight.detach().cpu().numpy()

def project(x,w):
    z=np.concatenate([x,x@w.T],axis=1)
    return z/np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-8)

def candidates(q,x,z,projected,y,roster):
    # Independent vote from central patches. Always allow non-roster distractors
    # to veto a match when very few heroes have examples.
    cosine=projected@z
    patch=2*(x[:,384:]@q[384:])
    names=np.unique(y)
    scores=sorted([(float(cosine[y==n].max()),str(n)) for n in names],reverse=True)
    other=sorted([(float(patch[y==n].max()),str(n)) for n in names],reverse=True)
    if len(scores)<2:return None
    s,n=scores[0]
    if roster and all(roster) and n not in roster:return None
    gap=other[0][0]-other[1][0]
    accept=(n==other[0][1] and other[0][0]>=.70 and gap>=.085 and s>=.70 and s-scores[1][0]>.035)
    return n,s,gap,accept

def evaluate(x,y,vid,t,orig,kind):
    scores=Counter()
    for group in np.unique(vid):
        for fold in range(1 if kind=='video' else 4):
            test=(vid==group)&orig
            train=vid!=group
            if kind=='interval':
                test&=(t//60%4==fold)
                if not test.any():continue
                train|=np.abs(t[:,None]-t[test]).min(1)>20
            if not test.any():continue
            opts=lab/'samples'/group/'choices.json'
            roster=json.loads(opts.read_text('utf8')) if opts.exists() else []
            w=fit(x[train],y[train])
            z=project(x,w)
            xt,zt,yt=x[train],z[train],y[train]
            sim=z[test]@zt.T
            for i,row in zip(np.where(test)[0],sim):
                label=y[i]
                scores['total']+=1
                if label in yt:
                    scores['seen']+=1
                    scores['top1']+=int(yt[row.argmax()]==label)
                prediction=candidates(x[i],xt,z[i],zt,yt,roster)
                if prediction and prediction[3]:
                    scores['accepted']+=1
                    scores['correct']+=int(prediction[0]==label)
    print(kind,scores,flush=True)
    return dict(scores)

def train():
    rows=list(examples())
    if len(set(r[1] for r in rows))<2:return
    enc=Encoder()
    cache=lab/'features2'
    cache.mkdir(exist_ok=True)
    todo=[]
    for key,name,path,t,orig in rows:
        dst=cache/(key+'_'+path.stem+'.npy')
        if not dst.exists():todo.append((dst,path))
    for i in range(0,len(todo),48):
        batch=todo[i:i+48]
        ims=[]
        for _,path in batch:
            with Image.open(path) as pic:ims.append(body(pic))
        for (dst,_),vec in zip(batch,enc(ims)):
            np.save(dst,vec)
        if i%480==0:print(device,i,len(todo),flush=True)
    packed=lab/'features2.npz'
    if not todo and packed.exists() and np.array_equal(np.load(packed)['files'],[str(r[2]) for r in rows]):
        x=np.load(packed)['x']
    else:
        x=np.stack([np.load(cache/(k+'_'+p.stem+'.npy')) for k,_,p,_,_ in rows])
        np.savez(packed,x=x,files=[str(r[2]) for r in rows])
    keys,y,_,t,orig=map(np.array,zip(*rows))
    vid=np.array([k.split('-')[0] for k in keys])
    report=dict(device=device,frames=len(rows),parents=int(orig.sum()),classes=len(set(y)),updated=time.time())
    if '--evaluate' in sys.argv:
        for kind in ['video','interval']:report[kind]=evaluate(x,y,vid,t,orig,kind)
        (lab/'evaluation.json').write_text(json.dumps(report,indent=2),'utf8')
    w=fit(x,y)
    tmp=lab/'bank.new.npz'
    np.savez(tmp,x=x,y=y,w=w,keys=keys)
    tmp.replace(lab/'bank.npz')
    (lab/'training.json').write_text(json.dumps(report,indent=2),'utf8')
    print(report,flush=True)
if __name__=='__main__':train()
