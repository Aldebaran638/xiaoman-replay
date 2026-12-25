import numpy as np
from candidate import patch,valid

def shield_width(strip):
    # Ignore narrow tick marks and require fill adjacent to HP.
    lit=(strip.max(2)>105).mean(0)>=.6
    end=0
    for i,on in enumerate(lit):
        if i-end>=3:break
        if on:end=i+1
    return end if end>=4 and lit[:end].mean()>.68 else 0

def enemy_bars(im):
    a=np.asarray(im.convert('RGB').resize((1200,540)),dtype=np.int16)
    r,g,b=a.transpose(2,0,1)
    red=(abs(g-b)<55)&(r>130)&(r-g>62)&(r-b>57)
    dark=(r<105)&(g<105)&(b<105)
    # Scan the continuous lower half of a bar, underneath the tick marks.
    start=red & np.roll(red,-1,0) & ~np.roll(red,1,1)
    y,x=np.where(start & np.roll(red,-3,1) & np.roll(red,-5,1))
    keep=(x>30)&(x<1103)&(y>=9)&(y<490)
    keep &= ~(((x<235)&(y<188))|((x<225)&(y>=188)&(y<360)))
    out=[]
    for i,j in zip(y[keep].tolist(),x[keep].tolist()):
        if any(abs(i-Y)<19 and abs(j-X)<95 for X,Y,_,_ in out):continue
        if red[i:i+3,j:j+6].sum()<13:continue
        for _ in range(16):
            if red[i-1:i+5,j-2:j].sum()<4:break
            j-=1
        if j<25 or red[i:i+4,j+95:j+100].mean()>.65:continue
        if (a[i:i+4,j-6:j].max(2)<115).mean()<.15:continue
        badge=a[i-6:i+8,j-23:j-4]
        if (badge[:,4:16].min(2)>135).sum()<10 or (badge.max(2)<90).mean()<.33:continue
        top=dark[i-9:i,j:j+90].mean(1)
        bottom=dark[i+2:i+10,j:j+90].mean(1)
        if min(top.max(),bottom.max())<.68:continue
        # Require a horizontal red band confined between two edges.
        rows=red[i-8:i+12,j:j+92]
        v=rows[:,:6].sum(1)>=4
        lo=hi=8
        while lo>0 and v[lo-1]:lo-=1
        while hi<19 and v[hi+1]:hi+=1
        if not 4<=hi-lo+1<=11:continue
        cols=rows[lo:hi+1].sum(0)>=2
        end=int(np.flatnonzero(cols)[-1])+1 if cols.any() else 0
        if end<12 and i<35:continue
        if end and np.convolve((~cols[:end]).astype(int),np.ones(6),mode="valid").max()>=6:continue
        if end<6 or cols[:end].mean()<.72:continue
        if end<25 and red[i+8:i+14,j:j+20].sum()>12:continue
        if end<80:
            tail=a[i:i+3,j+end+2:j+92]
            if not shield_width(a[i+(lo+hi)//2-9:i+(lo+hi)//2-6,j+end:j+92]) and ((tail.max(2)-tail.min(2)<24)&(tail.max(2)<110)).mean()<.65:continue
        out.append((j,i,end,(lo+hi)//2-8))
    if out:
        # Reject portraits and effects using aligned level badge + HP context.
        patches=[patch(a,max(32,x),max(13,y+dy)) for x,y,w,dy in out]
        scores=valid(patches)
        out=[v for v,z in zip(out,scores) if z]
    return [dict(x=x+34,y=y+dy+2,p=1 if w>=90 else w/92,shieldRatio=shield_width(a[y+dy-1:y+dy+2,x+w:x+92])/92) for x,y,w,dy in out]



class Confirm:
    """Require two distinct frames, never return stale health."""
    def __init__(self):
        self.prev=[]
        self.last=-1
    def push(self,stamp,bars):
        confirmed=[]
        if 0 < stamp-self.last < .35:
            for v in bars:
                near=[u for u in self.prev if (v['x']-u['x'])**2+(v['y']-u['y'])**2<65**2]
                if len(near)!=1:continue
                u=near[0]
                if v.get('hero') and u.get('hero') and v['hero']!=u['hero']:continue
                same=v.get('hero') and v['hero']==u.get('hero')
                a,b=u.get('panel'),v.get('panel')
                consistent=a and b and a['mx']==b['mx'] and a['armor']==b['armor']
                if abs(v['p']-u['p'])>=.08 and not (consistent and same):continue
                item=v.copy()
                if not consistent:item.pop('panel',None)
                if not same:item.pop('hero',None)
                confirmed.append(item)
        self.prev,self.last=bars,stamp
        return confirmed
