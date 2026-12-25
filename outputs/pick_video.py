import tkinter as tk
from tkinter import filedialog
import sys,json
app=tk.Tk()
app.withdraw()
app.attributes('-topmost',True)
path=filedialog.askopenfilename(parent=app,title='选择本地录像 · 直接读取原文件',filetypes=[('MP4 录像','*.mp4')])
app.destroy()
sys.stdout.write(json.dumps(path))
