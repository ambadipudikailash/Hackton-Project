"""Data generation: room graph, controlled paired interventions, and PNG renderer."""
from collections import deque
from itertools import combinations
import random
from PIL import Image, ImageDraw, ImageFont

SIZE = 768
QUESTION = ("Using only open doorways, what is the minimum number of doors you must pass through "
            "to go from room A to room B? A gap in a wall is a door. Do not cross solid walls or go "
            'outside. Return only an integer or the word "unreachable".')
PALETTES = [
    ((250, 248, 241), (233, 240, 237), (32, 47, 51)),
    ((239, 246, 252), (224, 235, 245), (21, 45, 70)),
    ((248, 236, 249), (237, 219, 245), (47, 31, 63)),
]

def edge(i, j):
    return tuple(sorted((i, j)))

def candidates(w, h):
    return [(i, j) for y in range(h) for x in range(w) for i in [y*w+x]
            for j in [i+1] * (x+1<w) + [i+w] * (y+1<h)]

def distance(doors, a, b):
    neighbors = {}
    for u, v in doors:
        neighbors.setdefault(u, []).append(v)
        neighbors.setdefault(v, []).append(u)
    q, seen = deque([(a, 0)]), {a}
    while q:
        at, d = q.popleft()
        if at == b:
            return d
        for n in neighbors.get(at, ()):
            if n not in seen:
                seen.add(n)
                q.append((n, d+1))
    return "unreachable"

def make_pair(w, h, kind, rng):
    edges = candidates(w,h)
    for _ in range(200):
        shuffled = rng.sample(edges, len(edges))
        groups = list(range(w*h))
        doors, remaining = set(), []
        for u,v in shuffled:
            if groups[u] == groups[v]:
                remaining.append((u,v))
            else:
                old, new = groups[v], groups[u]
                groups = [new if z == old else z for z in groups]
                doors.add((u,v))
        doors.update(remaining[:rng.randint(1, min(4, len(remaining)))])
        edits = sorted(doors); rng.shuffle(edits)
        pairs = list(combinations(range(w*h), 2)); rng.shuffle(pairs)
        for sealed in edits:
            after = doors-{sealed}
            for a,b in pairs:
                before_n = distance(doors,a,b)
                if not 2 <= before_n <= 8:
                    continue
                after_n = distance(after,a,b)
                matches = {"disconnect": after_n == "unreachable",
                           "detour": isinstance(after_n,int) and after_n>before_n,
                           "control": after_n == before_n}
                if matches[kind]:
                    if rng.randrange(2):
                        a,b = b,a
                    return doors, after, a, b, sealed
    raise RuntimeError("Couldn't generate "+kind)

def grid(w,h):
    step = min(620//w, 620//h)
    x,y = (SIZE-w*step)//2, (SIZE-h*step)//2
    return x,y,step

def render(w,h,doors,a,b,style):
    bg, floor, ink = PALETTES[style]
    im = Image.new("RGB",(SIZE,SIZE),bg)
    draw = ImageDraw.Draw(im)
    x,y,s = grid(w,h)
    draw.rectangle((x,y,x+w*s,y+h*s), fill=floor)
    thickness = max(6,s//23)
    gap = s//3
    def wall(x1,y1,x2,y2,opened):
        if not opened:
            draw.line((x1,y1,x2,y2),fill=ink,width=thickness)
        elif x1==x2:
            mid=(y1+y2)//2
            draw.line((x1,y1,x2,mid-gap//2),fill=ink,width=thickness)
            draw.line((x1,mid+gap//2,x2,y2),fill=ink,width=thickness)
        else:
            mid=(x1+x2)//2
            draw.line((x1,y1,mid-gap//2,y2),fill=ink,width=thickness)
            draw.line((mid+gap//2,y1,x2,y2),fill=ink,width=thickness)
    for i in range(w+1):
        for j in range(h):
            c=j*w+i
            wall(x+i*s,y+j*s,x+i*s,y+(j+1)*s,0<i<w and (c-1,c) in doors)
    for i in range(w):
        for j in range(h+1):
            c=j*w+i
            wall(x+i*s,y+j*s,x+(i+1)*s,y+j*s,0<j<h and (c-w,c) in doors)
    radius = min(27,s//4)
    for room,label,fill in [(a,"A",(10,92,104)),(b,"B",(117,49,27))]:
        cx=x+(room%w)*s+s//2; cy=y+(room//w)*s+s//2
        draw.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),fill=fill)
        draw.text((cx,cy),label,anchor="mm",font=ImageFont.load_default(size=34),fill="white")
    return im
