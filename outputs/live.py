import win32gui as w,win32ui as ui,ctypes,sys
from PIL import Image,ImageTk
from detect import detect
import tkinter as tk
ctypes.windll.user32.SetProcessDPIAware()
def grab():
    h=w.FindWindow(None,'iQOO-Live')
    if not h or w.IsIconic(h):return
    _,_,x,y=w.GetClientRect(h)
    if x<y or x<300 or y<150:return
    dc=w.GetDC(h)
    a=ui.CreateDCFromHandle(dc)
    d=a.CreateCompatibleDC()
    b=ui.CreateBitmap()
    b.CreateCompatibleBitmap(a,x,y)
    old=d.SelectObject(b)
    try:
        if not ctypes.windll.user32.PrintWindow(h,d.GetSafeHdc(),3):return
        im=Image.frombytes('RGB',(x,y),b.GetBitmapBits(True),'raw','BGRX')
    finally:
        d.SelectObject(old)
        w.DeleteObject(b.GetHandle())
        d.DeleteDC()
        a.DeleteDC()
        w.ReleaseDC(h,dc)
    m=min(x/20,y/9)
    return im.crop(((x-20*m)/2,(y-9*m)/2,(x+20*m)/2,(y+9*m)/2))
if __name__!='__main__':pass

elif len(sys.argv)>1:
    im=grab()
    if im:print(im.size);detect(im).resize((600,270)).save(sys.argv[1])
else:
    root=tk.Tk()
    root.title('姬小满 · 训练营血条识别预览')
    panel=tk.Label(root,text='请打开 iQOO-Live 并保持横屏')
    panel.pack()
    def tick():
        im=grab()
        if im:
            panel.img=ImageTk.PhotoImage(detect(im).resize((900,405)))
            panel.configure(image=panel.img)
        else:panel.configure(image='')
        root.after(150,tick)
    tick()
    root.mainloop()

