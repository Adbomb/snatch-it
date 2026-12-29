# sheet.py <выход> <высота> <столбцов> файлы… — склеить кадры в один лист с подписями
import sys, os
from PIL import Image, ImageDraw
out,h,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); f=sys.argv[4:]
im=[Image.open(p).convert('RGB') for p in f]; im=[x.resize((max(1,round(x.width*h/x.height)),h),Image.LANCZOS) for x in im]
rows=[im[i:i+n] for i in range(0,len(im),n)]; W=max(sum(x.width+4 for x in r) for r in rows)
o=Image.new('RGB',(W,(h+4)*len(rows)),(20,20,24)); d=ImageDraw.Draw(o); k=0
for j,r in enumerate(rows):
    x=0
    for q in r:
        o.paste(q,(x,j*(h+4))); d.text((x+6,j*(h+4)+6),os.path.basename(f[k])[:-4],fill=(255,255,120)); x+=q.width+4; k+=1
o.save(out,quality=90); print(o.size)
