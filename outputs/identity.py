from pathlib import Path
import numpy as np
from PIL import Image
def vector(im):
    a=np.asarray(im.convert('RGB').resize((20,20)),dtype='f')
    y,x=np.ogrid[-10:10,-10:10]
    a=a[(x+.5)**2+(y+.5)**2<78]
    a=a-a.mean(0)
    return (a/(np.linalg.norm(a)+1e-6)).flatten()
def avatar(im):
    w,h=im.size
    return im.crop((round(w*812/1200),round(h*5/540),round(w*846/1200),round(h*39/540)))
def roster(im):
    im=im.resize((1600,720))
    return [im.crop((x-26,y-26,x+26,y+26)) for x in [290,898] for y in range(98,660,62)]
def match(im):
    # compare central portrait; reject uncertain neighbors
    scores=templates@vector(im)
    i=scores.argmax()
    return str(labels[i]),float(scores[i]),float(scores[i]-np.partition(scores,-2)[-2])
def identify(im):
    name,score,margin=match(im)
    return name if score>.66 and margin>.15 else None
if __name__=='__main__':
    labels='海诺 姬小满 西施 吕布 橘右京 甄姬 王昭君 廉颇 朵莉亚 杨戬 女娲 嬴政 孙悟空 项羽 关羽 西施 大司命 王昭君 姬小满 马可波罗'.split()
    ref=roster(Image.open('outputs/score-0225.jpg'))
    lookup={n:vector(a) for n,a in zip(labels,ref)}
    np.savez('outputs/portraits.npz',labels=list(lookup),templates=list(lookup.values()))
with np.load(Path(__file__).with_name('portraits.npz')) as d:
    labels,templates=d.values()
