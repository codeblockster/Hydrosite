import numpy as np
def features(z):
    mid=z[1:-1,1:-1]
    n,s,e,w=z[:-2,1:-1],z[2:,1:-1],z[1:-1,2:],z[1:-1,:-2]
    dx=(e-w)/27.2
    dy=(n-s)/30.8
    grad=np.hypot(dx,dy)
    curve=(n+s+e+w)*.25-mid
    yield np.clip(mid/3000,0,1)
    yield np.clip((mid-1500)/2000,0,1)
    yield np.clip((mid-3500)/1500,0,1)
    yield np.clip(dx,-1,1)
    yield np.clip(dy,-1,1)
    yield np.minimum(grad,1)
    yield np.minimum(grad,.25)
    yield np.clip(curve,-3,3)
    yield np.clip(curve,-3,3)*np.minimum(grad,1)
    yield np.minimum(grad,1)*np.clip((mid-2000)/1500,0,1)

