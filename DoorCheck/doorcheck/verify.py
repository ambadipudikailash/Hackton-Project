"""Independent answer check: recover adjacency from the actual PNG, then Floyd–Warshall."""
from PIL import Image
from .geometry import grid

def raster_answer(image, w, h, a, b):
    x,y,s=grid(w,h)
    px=image.convert("RGB").load()
    def open_at(cx,cy,dx,dy):
        # Require all three probes along the expected opening to agree.
        bits=[sum(px[cx+k*dx,cy+k*dy])>420 for k in (-s//12,0,s//12)]
        if len(set(bits))!=1:
            raise ValueError("Ambiguous doorway pixels")
        return bits[0]
    n=w*h
    inf=n+1
    d=[[0 if i==j else inf for j in range(n)] for i in range(n)]
    for yroom in range(h):
        for xroom in range(w):
            u=yroom*w+xroom
            cx=x+xroom*s+s//2; cy=y+yroom*s+s//2
            if xroom==0 and open_at(x,cy,0,1): raise ValueError("Exterior wall is open")
            if xroom==w-1 and open_at(x+w*s,cy,0,1): raise ValueError("Exterior wall is open")
            if yroom==0 and open_at(cx,y,1,0): raise ValueError("Exterior wall is open")
            if yroom==h-1 and open_at(cx,y+h*s,1,0): raise ValueError("Exterior wall is open")
            if xroom+1<w and open_at(x+(xroom+1)*s,cy,0,1):
                d[u][u+1]=d[u+1][u]=1
            if yroom+1<h and open_at(cx,y+(yroom+1)*s,1,0):
                d[u][u+w]=d[u+w][u]=1
    for k in range(n):
        for i in range(n):
            for j in range(n):
                via=d[i][k]+d[k][j]
                if via<d[i][j]: d[i][j]=via
    return d[a][b] if d[a][b]!=inf else "unreachable"

def verified_answer(image,w,h,a,b,reference):
    result=raster_answer(image,w,h,a,b)
    if result!=reference or type(result)!=type(reference):
        raise ValueError(f"Graph/reference {reference!r} disagrees with pixel verifier {result!r}")
    return result
