# cython: language_level=3
"""Optional CPU scan converter. All arrays are checked Python buffer views.

The Python renderer owns geometry, texture layout, projection and compositing.
Keep bounds checks on even in release builds. Only these inner loops need to
run at native speed. No SDL or OpenGL state crosses this boundary.
"""

from libc.math cimport ceil, sin, fmin, fmax
from libc.stdint cimport uint32_t


cdef class Paint:
    cdef double x, y, eye, scale, horizon
    cdef int step, width, height, clock, biome
    cdef double[:] dx, dy
    cdef float[:, :] depth
    cdef uint32_t[:, :] color
    cdef uint32_t[:, :, :] wall, deck, water, site
    cdef double[:, :] level
    cdef signed char[:, :] material

    def __init__(self, view, cast, banks, materials):
        self.x, self.y, self.eye = view.x, view.y, view.eye
        self.scale, self.horizon = view.scale, view.horizon
        self.step, self.width, self.height = view.step, view.width, view.height
        self.clock, self.biome = cast.land.clock, cast.land.index
        self.dx, self.dy = view.dx, view.dy
        self.depth, self.color = view.depth, view.color
        self.wall, self.deck = cast.wall_bank, cast.deck_bank
        self.water, self.site = banks
        self.material, self.level = materials, cast.land.z
        if self.scale <= 0 or self.step <= 0:
            raise ValueError("Invalid projection scale")

    cdef inline int edge(self, double height, double at) except -1:
        cdef double screen = self.horizon + height / fmax(0.001, at)
        return <int>ceil(fmin(self.height, fmax(0, screen / self.step)))

    cdef void surface(self, int col, int top, int bottom, int tile_x,
                      int tile_y, double near, double height) except *:
        cdef int row, u, v, light, shade, flow
        cdef uint32_t pixel
        cdef double delta, depth, z
        cdef bint face
        cdef int layer = self.material[tile_y, tile_x]
        flow = self.clock // (6 if self.biome == 2 else 2)
        for row in range(top, bottom):
            delta = row*self.step - self.horizon
            depth = height / fmax(1, delta)
            face = delta <= 0 or depth < near
            if face:
                depth = near
            u = (<int>((self.x + self.dx[col]*depth)*256)) & 255
            v = (<int>((self.y + self.dy[col]*depth)*256)) & 255
            light = <int>fmax(0, 12 - depth*0.58)
            shade = light
            if face:
                if u == 0:
                    shade = <int>fmax(0, light-2)
                u = (u+v) & 255
                z = self.eye - delta*depth/self.scale
                v = (<int>((self.level[tile_y,tile_x]-z)*256)) & 255
            if layer >= 8:
                pixel = self.site[layer-6, u, v]
            elif layer == 0 or face:
                pixel = self.wall[shade,u,v]
            elif layer == 1:
                pixel = self.deck[light,u,v]
            elif layer == 5:
                pixel = self.water[3,u,v]
            else:
                pixel = self.water[self.biome,(u+flow)&255,v]
            self.color[col,row] = pixel
            self.depth[col,row] = <float>depth

    cdef void ground(self, int col, signed char[:, :] grid) except *:
        cdef int x = <int>self.x
        cdef int y = <int>self.y
        cdef int sx = 1 if self.dx[col] > 0 else -1
        cdef int sy = 1 if self.dy[col] > 0 else -1
        cdef double edge_x = (x + (sx>0) - self.x)/self.dx[col]
        cdef double edge_y = (y + (sy>0) - self.y)/self.dy[col]
        cdef double near = 0, far, height
        cdef int bottom = self.height, top
        while bottom > 0 and 0 <= x < grid.shape[1] and 0 <= y < grid.shape[0]:
            far = fmin(edge_x,edge_y)
            if far > near:
                height = (self.eye - (self.level[y,x] + (grid[y,x]!=0)))*self.scale
                top = self.edge(height,far if height>0 else near)
                if top < bottom:
                    self.surface(col,top,bottom,x,y,near,height)
                    bottom = top
            if edge_x <= far:
                edge_x = (x + sx + (sx>0) - self.x)/self.dx[col]
                x += sx
            if edge_y <= far:
                edge_y = (y + sy + (sy>0) - self.y)/self.dy[col]
                y += sy
            near = far

    cdef void box(self, int col, int layer, double near, double far,
                  double high, double low) except *:
        cdef int top = self.edge(high,far if high>0 else near)
        cdef int bottom = self.edge(low,near if low>0 else far)
        cdef int row, s, t
        cdef double delta, plane, u, v, z
        cdef float depth
        for row in range(top,bottom):
            delta = row*self.step - self.horizon
            plane = ((high if delta>0 else low)/delta) if delta else 0
            depth = <float>fmax(near,plane)
            if depth > self.depth[col,row]:
                continue
            u = self.x + depth*self.dx[col]
            v = self.y + depth*self.dy[col]
            z = self.eye - delta*depth/self.scale
            if plane <= near:
                u += v
                v = -z
            if layer == 1:
                u += 0.018*sin(z*7+self.clock*0.07)
                v = -z*0.39 - self.clock*0.009
            s, t = (<int>(u*256)) & 255, (<int>(v*256)) & 255
            self.color[col,row] = self.site[layer,s,t]
            self.depth[col,row] = depth

    cdef void gallery(self, int col, double[:, :] low, double[:, :] high,
                      int[:] layers) except *:
        cdef int i
        cdef double x0,x1,y0,y1,near,far
        for i in range(layers.shape[0]):
            x0 = (low[0,i]-self.x)/self.dx[col]
            x1 = (high[0,i]-self.x)/self.dx[col]
            y0 = (low[1,i]-self.y)/self.dy[col]
            y1 = (high[1,i]-self.y)/self.dy[col]
            near = fmax(0.03, fmax(fmin(x0,x1), fmin(y0,y1)))
            far = fmin(fmax(x0,x1), fmax(y0,y1))
            if far > near:
                self.box(col,layers[i],near,far,(self.eye-high[2,i])*self.scale,
                         (self.eye-low[2,i])*self.scale)

    def draw(self, signed char[:, :] grid, bounds):
        """Draw one frame into the supplied depth and colour buffers."""
        cdef int col
        cdef double[:, :] low, high
        cdef int[:] layers
        if bounds is not None:
            low, high, layers = bounds
        for col in range(self.width):
            self.ground(col, grid)
            if bounds is not None:
                self.gallery(col, low, high, layers)


cdef inline bint blocks(double[:, :] boxes, int i, double x, double y, double z,
                        double dx, double dy, double dz) except -1:
    """Clip against all three closed intervals of a gallery volume."""
    cdef double lo=0, hi=1, a,b,origin,delta
    cdef int axis
    for axis in range(3):
        origin = x if axis == 0 else y if axis == 1 else z
        delta = dx if axis == 0 else dy if axis == 1 else dz
        a,b = boxes[i,axis]-origin,boxes[i,axis+3]-origin
        if delta == 0:
            if a>0 or b<0:
                return False
            continue
        a,b = a/delta,b/delta
        lo=fmax(lo,fmin(a,b))
        hi=fmin(hi,fmax(a,b))
        if lo>hi:
            return False
    return True


def sight(list grid, double[:, :] land, double[:, :] boxes, double x, double y,
          double z, double u, double v, double h):
    """The finite segment visits both cells when it grazes a grid corner."""
    cdef double dx=u-x, dy=v-y, dz=h-z
    cdef int i=<int>x, j=<int>y, n=len(grid), a
    cdef int sx=1 if dx>0 else -1
    cdef int sy=1 if dy>0 else -1
    cdef double tx=(i+(sx>0)-x)/dx if dx else 2.
    cdef double ty=(j+(sy>0)-y)/dy if dy else 2.
    cdef double step_x=sx/dx if dx else 2.
    cdef double step_y=sy/dy if dy else 2.
    cdef double start=0,t,low
    while 0<=i<n and 0<=j<n:
        t=fmin(tx,ty)
        if grid[j][i]:
            return False
        if land is not None:
            low=z+dz*(start if dz>=0 else fmin(1,t))
            if land[j,i]>low:
                return False
        if t>1:
            if boxes is not None:
                for a in range(boxes.shape[0]):
                    if blocks(boxes,a,x,y,z,dx,dy,dz):
                        return False
            return True
        if tx<=t+1e-10 and ty<=t+1e-10:
            if not (0<=i+sx<n and 0<=j+sy<n):
                return False
            if grid[j][i+sx] or grid[j+sy][i]:
                return False
            if land is not None and fmax(land[j,i+sx],land[j+sy,i])>z+dz*t:
                return False
        if tx<=t+1e-10:
            tx+=step_x
            i+=sx
        if ty<=t+1e-10:
            ty+=step_y
            j+=sy
        start=t
    return False


def present(uint32_t[:,:] texture,float[:,:] source,
            uint32_t[:,:] pixels,float[:,:] depth,int step):
    """Expand colour and depth together, leaving the full-size sky intact."""
    cdef int x,y,u,v,xx,yy
    cdef uint32_t color
    cdef float d
    if step<1 or pixels.shape[0]!=source.shape[0]*step or pixels.shape[1]!=source.shape[1]*step:
        raise ValueError("Invalid framebuffer size")
    for y in range(source.shape[1]):
        for x in range(source.shape[0]):
            d=source[x,y]
            color=texture[x,y]
            yy=y*step
            xx=x*step
            for v in range(yy,yy+step):
                for u in range(xx,xx+step):
                    depth[u,v]=d
                    if d<1e6:
                        pixels[u,v]=color
