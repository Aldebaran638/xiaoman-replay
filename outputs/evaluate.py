from library import rows,annotations,catalog,root
import numpy as np,json
from PIL import Image
from collections import Counter
from sklearn.svm import SVC

def feature(path,face):
    # The field model sees no top portrait or health bar.
    a=Image.open(path).convert('RGB')
    if face:a=a.crop((4,4,30,30)).resize((16,16))
    else:a=a.crop((20,48,128,154)).resize((24,24))
    x=np.asarray(a,dtype='f').reshape(-1,3)
    x=x-x.mean(0)
    return (x/(np.linalg.norm(x)+1e-6)).flatten()
def evaluate():
    labels=annotations()
    data=[(k.split('-')[0],v['t'],labels[k],f,b) for k,f,b,v in rows() if labels.get(k) in catalog]
    if len(data)<3 or len(set(r[2] for r in data))<2:return
    tags,t,n,faces,bodies=map(np.array,zip(*data))
    face=np.stack([feature(p,True) for p in faces])
    body=np.stack([feature(p,False) for p in bodies])
    correct=portrait=total=0;per={}
    for i in range(len(n)):
        # Hold out entire recordings once multiple matches exist.
        train=tags!=tags[i] if len(set(tags))>1 else abs(t-t[i])>20
        if n[i] not in n[train] or len(set(n[train]))<2:continue
        pred=SVC(C=4,kernel='rbf',gamma=1,class_weight='balanced').fit(body[train],n[train]).predict(body[i:i+1])[0]
        best=n[train][(face[train]@face[i]).argmax()]
        correct+=int(pred==n[i]);portrait+=int(best==n[i]);total+=1
        per.setdefault(str(n[i]),[0,0,0]);per[n[i]][0]+=int(pred==n[i]);per[n[i]][1]+=int(best==n[i]);per[n[i]][2]+=1
    stats=dict(samples=len(n),matches=len(set(tags)),tested=total,body=correct,face=portrait,per=per)
    print(stats)
    (root/'evaluation.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
    np.savez_compressed(root/'body-experiment.npz',features=body,classes=n)
if __name__=='__main__':evaluate()
