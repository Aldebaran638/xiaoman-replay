"""DINOv2 ViT-S/14 frozen features and a trainable residual projection."""
from pathlib import Path
import os,sys
lab=Path('D:/XiaomanLab')
if not (lab/'env/Lib/site-packages').exists():raise ImportError('missing D drive environment')
sys.path.insert(0,str(lab/'env/Lib/site-packages'))
import torch
from torch.nn import functional as F
import numpy as np
from PIL import Image
torch.set_num_threads(3)
device='cuda' if torch.cuda.is_available() else 'cpu'
def norm(x):return F.normalize(x.float(),dim=-1)

class Encoder:
    def __init__(self):
        w=torch.load(lab/'dinov2.pth',map_location='cpu',weights_only=True)
        self.w={k:v.to(device=device,dtype=torch.float16 if device=='cuda' else torch.float32) for k,v in w.items()}
        p=self.w['pos_embed']
        grid=F.interpolate(p[:,1:].float().reshape(1,37,37,384).permute(0,3,1,2),size=(12,12),mode='bicubic',align_corners=False)
        self.pos=torch.cat([p[:,:1],grid.flatten(2).transpose(1,2).to(p.dtype)],1)
        self.mean=torch.tensor([.485,.456,.406],device=device)
        self.std=torch.tensor([.229,.224,.225],device=device)

    @torch.inference_mode()
    def __call__(self,images):
        w=self.w
        a=torch.as_tensor(np.stack([np.asarray(im.resize((168,168),Image.Resampling.BILINEAR)) for im in images]),device=device)
        x=((a.float()/255-self.mean)/self.std).permute(0,3,1,2).to(self.pos.dtype)
        def params(k):return w[k+'.weight'],w[k+'.bias']
        def ln(x,k):return F.layer_norm(x,(384,),*params(k),eps=1e-6)
        x=F.conv2d(x,*params('patch_embed.proj'),stride=14).flatten(2).transpose(1,2)
        b=len(images)
        x=torch.cat([w['cls_token'].expand(b,-1,-1),x],1)+self.pos
        for i in range(12):
            p=f'blocks.{i}.'
            qkv=F.linear(ln(x,p+'norm1'),*params(p+'attn.qkv')).reshape(b,145,3,6,64).permute(2,0,3,1,4)
            z=F.scaled_dot_product_attention(*qkv.unbind()).transpose(1,2).reshape(b,145,384)
            x=x+w[p+'ls1.gamma']*F.linear(z,*params(p+'attn.proj'))
            z=F.gelu(F.linear(ln(x,p+'norm2'),*params(p+'mlp.fc1')))
            x=x+w[p+'ls2.gamma']*F.linear(z,*params(p+'mlp.fc2'))
        x=ln(x,'norm')
        center=x[:,1:].reshape(b,12,12,384)[:,2:10,3:9].mean((1,2))
        return norm(torch.cat((norm(x[:,0]),norm(center)),1)).cpu().numpy()

def body(im,x=74,y=18):
    return im.crop((x-41,y+15,x+41,y+97)).convert('RGB')

class Head(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.down=torch.nn.Linear(768,128,bias=False)
    def forward(self,x):return norm(torch.cat([x,self.down(x)],1))

if __name__=='__main__':
    print(torch.__version__,device)
    enc=Encoder()
    print(enc([Image.new('RGB',(88,88))]).shape)
