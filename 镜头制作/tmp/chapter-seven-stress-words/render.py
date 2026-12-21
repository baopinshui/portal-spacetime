from pathlib import Path
import sys
import cv2
import numpy as np
from numba import njit
from PIL import Image, ImageDraw, ImageFont
from continue_solid import folder, path, halfway
import draw as previous
from analytic_dust import DustImpact
from dust_density import impact_tables, relative_density
import solve

WIDTH, HEIGHT = 1920, 1080
WORD_FLIGHT_FRAMES = 8
ZOOM = 10.65
TEX = 2048
center = np.array([WIDTH/2, HEIGHT/2])
offset = np.array([previous.right_x, previous.origin_y])
data = np.load(path)
pos, stress, ball, times = (data[key] for key in
    ('solid_xy_m', 'solid_von_mises_Pa', 'ball_solid_xy_m', 'time_s'))
rest, tri, mass = (data[key] for key in ('nodes', 'triangles', 'mass_kg'))
uv = np.ascontiguousarray((rest + [.5,0]) * (TEX-1))
weight = mass / mass.sum()
com = np.einsum('fni,n->fi', pos, weight)
initial = rest - weight @ rest
cov = np.einsum('ni,n,fnj->fij', initial, weight, pos - com[:,None,:])
angle = np.unwrap(np.arctan2(cov[:,0,1]-cov[:,1,0], cov[:,0,0]+cov[:,1,1]))
corners = np.array([[0,0],[WIDTH-1,0],[WIDTH-1,HEIGHT-1],[0,HEIGHT-1]],np.float64)
model = DustImpact(solve.L, solve.RHO*solve.THICKNESS, solve.BALL_MASS,
                   solve.BALL_R, solve.BALL_START, solve.BALL_V[1], solve.DAMPING_RATIO, times[-1])
names = ['第七节_弹性方块急停与词头飞字','第七节_共动方块平息与词头飞字']
cv2.setNumThreads(4)

def camera(f):
    # A straight dolly in xyz: during the move x, y and height all change as t^3.
    progress = min((f+1)/(ARRIVAL+1),1.)
    travel = progress**3
    z = 1/(1-(1-1/ZOOM)*travel)
    target = com[max(f, ARRIVAL)] * previous.scale + offset
    xy = center + travel*(target-center)
    a = angle[max(f, ARRIVAL)] * travel**2
    matrix = z*np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
    return z, np.column_stack((matrix, center-matrix@xy))

def project(xy, transform):
    return xy @ transform[:,:2].T + transform[:,2]

def boundary(points):
    g = points.reshape(50,50,2)
    return np.concatenate((g[0],g[1:,-1],g[-1,-2::-1],g[-2:0:-1,0]))

def paper(f, transform):
    # Calculate only the visible part of the analytic dust field, in the
    # coordinate system used in the preceding shot, then project the paper.
    back = previous.bg.copy()
    view = project(corners, cv2.invertAffineTransform(transform))
    left = np.array([previous.left_x,previous.origin_y])
    t = times[f]
    support = np.concatenate(model.contours(t))*previous.scale + left
    lo = np.maximum([0,0], np.floor(np.maximum(view.min(0),support.min(0))).astype(int)-3)
    hi = np.minimum([WIDTH,HEIGHT], np.ceil(np.minimum(view.max(0),support.max(0))).astype(int)+3)
    w,h = hi-lo
    y = model.center_y(t)
    if w>0 and h>0:
        xs = (lo[0]+(np.arange(w*2)+.5)/2-left[0])/previous.scale
        ys = (lo[1]+(np.arange(h*2)+.5)/2-left[1])/previous.scale
        D,B = impact_tables(model,t)
        rho = relative_density(xs,ys,model.x,y,model.R,model.L,D,B)
        ink = previous.lut[np.rint(np.clip((rho-1)*model.e,0,1)*255).astype(np.uint8)]
        alpha = np.minimum(1.,rho)
        color = cv2.resize(ink*alpha[:,:,None],(w,h),interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(alpha,(w,h),interpolation=cv2.INTER_AREA)
        roi = back[lo[1]:hi[1],lo[0]:hi[0]]
        roi[:] = np.rint(roi*(1-alpha[:,:,None])+color).clip(0,255).astype(np.uint8)
    previous.ball(back, np.array([model.x,y]), previous.left_x)
    previous.ball(back, ball[f], previous.right_x)
    return cv2.warpAffine(back,transform,(WIDTH,HEIGHT),flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)

def make_words():
    # 4.6 characters/s within each subtitle. The trailing half-second is a pause.
    layout = [(['广义相对论时空','下的'],0,len('为此我进行了真实的完整'),.391),
              (['相对论性'],291,0,.487),
              (['有限元','介质','数值计算'],291,len('相对论性'),.584)]
    font = ImageFont.truetype(previous.fontpath,103)
    words = []
    for parts, start, spoken, row in layout:
        x = (TEX-sum(font.getlength(p) for p in parts))/2
        for part in parts:
            length = font.getlength(part)
            # Common ideographic baseline across all pieces of this row.
            l,t,r,b = font.getbbox(part,anchor='ls')
            pad = 7
            glyph = Image.new('L',(r-l+2*pad,b-t+2*pad))
            ImageDraw.Draw(glyph).text((pad-l,pad-t),part,font=font,fill=255,anchor='ls')
            pixels = np.asarray(glyph)
            dist = cv2.distanceTransform((pixels<128).astype('uint8'),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
            ramp = np.clip(1-dist/3.0,0,1)
            mask = np.maximum(pixels,np.rint(255*ramp*ramp*(3-2*ramp))).astype(np.uint8)
            dest = np.rint([x+l-pad,row*TEX+38+t-pad]).astype(int)
            words.append((start+round(spoken*60/4.6), part, dest, mask))
            spoken += len(part)
            x += length
    return words

words = make_words()
ARRIVAL = words[0][0]
def material_ink(f):
    tex = np.zeros((TEX,TEX),np.uint8)
    vp = np.array([.5,.49])*TEX
    flight = WORD_FLIGHT_FRAMES
    for onset, part, dest, mask in words:
        if f < onset:
            continue
        if f >= onset+flight:
            y,x = dest[1],dest[0]
            region = tex[y:y+mask.shape[0],x:x+mask.shape[1]]
            np.maximum(region,mask,out=region)
        else:
            # Perspective growth along a ray towards the viewer. An exact hard
            # stop on the material surface eight frames after the word begins.
            t = (f-onset)/flight
            factor = 1/(1+(1-t)*6)
            origin = vp+(dest-vp)*factor
            size = np.maximum(1,np.rint(np.array(mask.shape[::-1])*factor).astype(int))
            small = cv2.resize(mask,tuple(size),interpolation=cv2.INTER_AREA)
            x,y = np.rint(origin).astype(int)
            region = tex[y:y+size[1],x:x+size[0]]
            np.maximum(region,small,out=region)
    return tex

@njit(cache=True)
def surface(image, pts, triangles, coords, values, lookup, tex, draw_words, zoom, grid_opacity):
    for e in range(len(triangles)):
        a,b,c = triangles[e]
        x,y = pts[a]
        bx,by = pts[b]-pts[a]
        cx,cy = pts[c]-pts[a]
        invdet = 1/(bx*cy-by*cx)
        u0,v0 = coords[a]
        ub,vb = coords[b]-coords[a]
        uc,vc = coords[c]-coords[a]
        s0 = values[a]
        sb,sc = values[b]-s0,values[c]-s0
        for j in range(max(0,int(np.ceil(min(y,y+by,y+cy)-1e-7))),
                       min(HEIGHT,int(np.floor(max(y,y+by,y+cy)+1e-7))+1)):
            for i in range(max(0,int(np.ceil(min(x,x+bx,x+cx)-1e-7))),
                           min(WIDTH,int(np.floor(max(x,x+bx,x+cx)+1e-7))+1)):
                p = ((i-x)*cy-(j-y)*cx)*invdet
                q = ((j-y)*bx-(i-x)*by)*invdet
                if p < -1e-7 or q < -1e-7 or p+q > 1.0000001:
                    continue
                ink = 0.
                u,v = u0+p*ub+q*uc,v0+p*vb+q*vc
                if draw_words:
                    ix = min(TEX-2,max(0,int(u)))
                    iy = min(TEX-2,max(0,int(v)))
                    fx,fy = u-ix,v-iy
                    ink = ((1-fy)*((1-fx)*tex[iy,ix]+fx*tex[iy,ix+1])+
                           fy*((1-fx)*tex[iy+1,ix]+fx*tex[iy+1,ix+1]))
                index = int(round(max(s0+p*sb+q*sc,ink)))
                # Four sparse material grid lines in each direction match the previous plate.
                gu,gv = 49*u/(TEX-1),49*v/(TEX-1)
                du,dv = min(gu,49-gu),min(gv,49-gv)
                d = min(abs(du-10),abs(du-20),abs(dv-10),abs(dv-20))*229*zoom/49
                alpha = grid_opacity*max(0.,1-d/(.95*zoom**.35))*(1-ink/255)
                ixcol = max(0,min(255,index))
                for ch in range(3):
                    image[j,i,ch] = round((1-alpha)*lookup[ixcol,ch]+alpha*(213,229,225)[ch])

def frame(f):
    zoom,matrix = camera(f)
    pts = project(pos[f]*previous.scale+offset,matrix)
    if f < ARRIVAL:
        image = paper(f,matrix)
    else:
        image = np.zeros((HEIGHT,WIDTH,3),np.uint8)
    values = sum(np.bincount(tri[:,j],weights=stress[f],minlength=len(rest))
                 for j in range(3))/previous.count*(255/previous.limit)
    ink = material_ink(f)
    fade = np.clip((f-halfway)/120.,0.,1.)
    grid_opacity = .24*(1-fade*fade*(3-2*fade))
    surface(image,pts,tri,uv,values,previous.lut,ink,f>=ARRIVAL,zoom,grid_opacity)
    previous.line(image,boundary(pts),(105,49,33),max(2,round(2*zoom)),True)
    return image

def check_framing():
    clearance = np.inf
    for f in range(ARRIVAL,len(pos)):
        z,matrix = camera(f)
        outline = boundary(project(pos[f]*previous.scale+offset,matrix)).astype('float32')
        margin = min(cv2.pointPolygonTest(outline,tuple(pt),True) for pt in corners)
        # Excludes boundary incursions between corners as well, even for a concave outline.
        margin = min(margin, min(max(-x,x-WIDTH,-y,y-HEIGHT) for x,y in outline))
        assert margin > 40, (f,margin)
        clearance = min(clearance,margin)
    print('Minimum frame clearance (pixels)',round(clearance,1),'Word onsets',[(w,t) for t,w,_,_ in words],flush=True)

if __name__ == '__main__':
    check_framing()
    if '--sample' in sys.argv:
        ids = [ARRIVAL,ARRIVAL+8,243,299,351,390,408,416,489]
        images = [cv2.resize(frame(f),(480,270),interpolation=cv2.INTER_AREA) for f in ids]
        cv2.imencode('.jpg',np.vstack([np.hstack(images[i:i+3]) for i in (0,3,6)]))[1].tofile(folder/'分镜预览.jpg')
    else:
        for name,frames in zip(names,[range(291),range(291,490)]):
            previous.encode(name,(frame(f) for f in frames))
            print(name,len(frames),flush=True)
