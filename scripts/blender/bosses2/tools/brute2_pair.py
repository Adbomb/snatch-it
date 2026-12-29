# pair.py <pair.png> <выход> <рост пса> <рост с рюкзаком> <макушка> — подписи роста; масштаб 34 студа на ширину, прицел 7,6 студа
import sys, math
from PIL import Image, ImageDraw, ImageFont
src,out=sys.argv[1:3]; dog,top,head=map(float,sys.argv[3:6])
im=Image.open(src).convert('RGB'); d=ImageDraw.Draw(im); w,h=im.size; k=w/34; f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',30)
y=lambda z,p=0: h/2-(z-7.6)*math.cos(.07)*k-p*math.sin(.07)*k
def bar(x,z,text,side,p=0):
    a,b=y(0,p),y(z,p); d.line((x,a,x,b),fill=(255,214,90),width=4)
    for q in (a,b): d.line((x-14,q,x+14,q),fill=(255,214,90),width=4)
    b0=d.textbbox((0,0),text,font=f); tx=x+20 if side>0 else x-20-b0[2]
    d.text((tx,b+6 if side else b-44),text,font=f,fill=(255,236,170),stroke_width=3,stroke_fill=(10,10,14))
n=lambda v:('%.1f'%v).replace('.',',')
bar(70,dog,f'пёс — {n(dog)}',1); bar(w-60,top,f'с рюкзаком — {n(top)}',-1); bar(w-300,head,f'макушка — {n(head)}',-1)
im.save(out,quality=92)
