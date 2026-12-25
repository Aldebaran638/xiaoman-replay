from PIL import Image,ImageDraw,ImageFont
import numpy as np, sys
def detect(im, enemies=None):
    im=im.convert('RGB').resize((1200,540))
    a=np.asarray(im).astype('int16')
    r,g,b=a.transpose(2,0,1)
    dark=a.max(2)<90
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',15)
    hits=[]
    candidates=[]
    for label,mask,color in [('自己',(g>135)&(g>r+48)&(g>b+48),'#72ff88'),('友方',(b>155)&(b>r+70)&(b>g+20),'#56dcff'),('敌方',(r>165)&(r>g+90)&(r>b+85),'#ff6555')]:
        y,x=np.where(mask & ~np.roll(mask,1,1))
        for i,j in zip(y.tolist(),x.tolist()):
            if not (50<i<475 and 30<j<1103):continue
            if any(abs(i-Y)<10 and abs(j-X)<95 for X,Y in hits):continue
            if mask[i:i+5,j:j+6].mean()<.65:continue
            if dark[i-5:i+11,j-22:j-3].mean()<.43:continue
            if dark[i-4:i,j:j+90].mean(1).max()<.6:continue
            if dark[i+6:i+11,j:j+90].mean(1).max()<.6:continue
            if not (a[i-3:i+11,j-19:j-7].min(2)>120).any():continue
            col=mask[i:i+6,j:j+94].sum(0)>=3
            end=next((k for k in range(94) if not col[k:k+5].any()),94)
            if end<6:continue
            if label=="友方":
                if dark[i+6:i+11,j:j+90].mean(1).max()<.85:continue
                if (a[i-3:i+11,j-19:j-7].min(2)>150).sum()<9:continue
                if dark[i-4:i,j:j+90].mean(1).max()<.8:continue
                if dark[i-4:i+16,j-24:j-4].mean()<.45:continue
                if any(abs(i-Y)<16 and abs(j-X)<30 for X,Y in hits):continue
            hits.append((j,i))
            candidates.append((j,i,label,color,end))
    def score(c):
        j,i=c[:2]
        bar=a[i+9:i+14,j:j+90]
        blue=((bar[:,:,2]-bar[:,:,0]>95)&(bar[:,:,2]>145)).mean()
        return abs(j-559)+abs(i-177)*.5+blue*300
    own=min((c for c in candidates if c[2]=="自己"),key=score,default=None)
    for c in candidates:
            j,i,label,color,end=c
            if label=="自己" and (c!=own or score(c)>90):
                label,color="友方人偶","#56dcff"
            if enemies is not None and label=="敌方": enemies.append(dict(x=j+34,y=i+6,p=min(1,end/92)))
            draw.rounded_rectangle((j-29,i-9,j+97,i+21),6,outline=color,width=2)
            t=f'{label} ~{min(100,round(end/92*100))}%'
            left=j-142 if j>990 or any(j+96<x+98 and j+208>x-30 and abs(y-i)<25 for x,y in hits if x!=j) else j+99
            draw.rectangle((left,i-6,left+117,i+16),fill='#101625')
            draw.text((left+2,i-6),t,font=font,fill=color)
    return im
if __name__=='__main__':detect(Image.open(sys.argv[1])).save(sys.argv[2])



