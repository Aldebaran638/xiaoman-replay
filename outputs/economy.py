from pathlib import Path
import numpy as np
from PIL import Image
def glyph(a,x,y):
 q=a[y-9:y+9,x-5:x+5].astype('f').flatten()
 return (q-q.mean())/(q.std()+.001)/np.sqrt(len(q))
def loc(side,n):
 if side==0:return [731-11*i for i in reversed(range(n-1))]+[747]
 if side==1:return [927+11*i for i in range(n-1)]+[943+11*(n-2)]
 return [round(713+(i-(n-1)/2)*9.3) for i in range(n)]
def crop(im,b):
 return np.array(im)[:,:,1],81+62*b['me']
def read(im,b):
 a,y=crop(im,b)
 out=[]
 for side in range(3):
  if side==2 and b['kind']!='gear':out.append(None);continue
  pos=30 if side<2 else y
  choices=[]
  for n in ([2,3,4] if side<2 else [3,4,5]):
   xx=loc(side,n)
   if side==0 and n<4 and a[22:38,xx[0]-13:xx[0]-5].max()>155:continue
   if side==2 and a[pos-7:pos+8,xx[0]-10:xx[0]-5].max()>155:continue
   if side==1 and a[22:38,xx[-1]+5:xx[-1]+10].max()<138:continue
   bank,labels=banks[int(side==2)]
   m=np.array([glyph(a,x+j,pos) for x in xx for j in (-1,0,1)],dtype='f')@bank.T
   s=np.stack([m[:,labels==i].max(1) for i in range(10)],1).reshape(n,3,10).max(1)
   ds=s.argmax(1)
   if not ds[0] or s.max(1).min()<.70:continue
   choices.append((s.max(1).mean(),int(''.join(map(str,ds)))*(1 if side==2 else 100)))
  out.append(int(max(choices)[1]) if choices else None)
 return out
file=Path(__file__).with_name('economy.npz')
if __name__=='__main__':
 import json
 items=json.load(open('work/train-gold.json'))
 data=[[],[]]
 refs=['57 60 717','58 61','230 202 2153','406 363 4682','408 364 4697','516 470 6136','533 488 6322','552 504 6676','662 685 8016','666 691 8020','678 704 8068','877 877 9936','916 921 10175','922 932 10207','80 86 1218','80 87','81 89 1230','120 115 1649','215 214 3005','277 276 3476','284 277','287 279 3550','287 280','295 290','296 293','352 329 4340','353 329','404 367 4921','409 371','411 372','623 572 7115','673 608 7556','674 610','700 636 7848','731 672 7946','731 673','732 681','881 856 9274','884 865','899 890 9424','901 891','938 935 9600','939 936','1085 1028']
 for (p,t,b),ref in zip(items,refs):
  a,y=crop(Image.open(p),b)
  for side,val in enumerate(ref.split()):
   for x,d in zip(loc(side,len(val)),val):data[int(side==2)].append((glyph(a,x,30 if side<2 else y),int(d)))
 np.savez(file,**{str(i):np.array(v,dtype='f') for i,v in enumerate([z for group in data for z in zip(*group)])})
with np.load(file) as f:banks=[(f['0'],f['1']),(f['2'],f['3'])]
if __name__=='__main__':
 for i,((p,t,b),ref) in enumerate(zip(items,refs)):
  got=read(Image.open(p),b)
  if [v for v in got if v]!=[int(x)*(100 if j<2 else 1) for j,x in enumerate(ref.split())]:print(i,got,ref)

