"""Image-only OpenCV-style heuristic (Pillow): infer grid and A/B markers from pixels.
This is specialized to DoorCheck's rendering conventions, not a general floor-plan parser.
"""
from itertools import groupby
from PIL import Image
from .verify import raster_answer

def segments(flags):
    return [g[len(g)//2] for dark,items in groupby(enumerate(flags),key=lambda x:x[1])
            if dark and len(g:=[i for i,_ in items])>=2]

def image_baseline(im):
    v=im.convert("RGB")
    if v.size!=(768,768):
        v=v.resize((768,768),Image.Resampling.BILINEAR)
    px=v.load()
    dark=lambda x,y: sum(px[x,y])<225
    hit_y=[y for y in range(768) if dark(384,y)]
    hit_x=[x for x in range(768) if dark(x,384)]
    if not hit_x or not hit_y: raise ValueError("No perimeter detected")
    xs=segments(dark(x,hit_y[0]+16) for x in range(768))
    ys=segments(dark(hit_x[0]+16,y) for y in range(768))
    w,h=len(xs)-1,len(ys)-1
    if not 2<=w<=8 or not 2<=h<=8: raise ValueError("Grid could not be reconstructed")
    labels={}
    colors={"A":(10,92,104),"B":(117,49,27)}
    for j in range(h):
        cy=(ys[j]+ys[j+1])//2
        for i in range(w):
            cx=(xs[i]+xs[i+1])//2
            c=px[cx+20,cy]
            for label,target in colors.items():
                if sum((aa-bb)**2 for aa,bb in zip(c,target))<25**2:
                    if label in labels: raise ValueError("Duplicate room label")
                    labels[label]=j*w+i
    if set(labels)!={"A","B"}: raise ValueError("Room marker not recognized")
    return raster_answer(v,w,h,labels["A"],labels["B"])
