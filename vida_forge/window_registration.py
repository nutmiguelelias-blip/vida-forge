"""Suplemento de lectura. Busca el centro sin conocer de antemano el número de pares."""
import numpy as np
from scipy.ndimage import map_coordinates

from .window_read import cross, grey, matrix, radial


def center(gray, radius=6):
    """Busca un pico angular consistente en tres anillos, con cualquier frecuencia."""
    angle=np.arange(360)*2*np.pi/360
    r=np.array([40,45,50])[:,None]
    x=191.5+r*np.cos(angle)
    y=63.5+r*np.sin(angle)
    grid=np.arange(-radius,radius+1)
    dy,dx=np.meshgrid(grid,grid,indexing="ij")
    dx=dx.ravel()[:,None,None]
    dy=dy.ravel()[:,None,None]
    samples=map_coordinates(gray,[y+dy,x+dx],order=1)
    spectrum=np.fft.rfft(samples,axis=2)[:,:,1:]
    power=np.abs(spectrum)**2
    # El mínimo exige que la misma frecuencia esté presente en los tres radios.
    score=power.min(axis=1).max(axis=1)
    win=int(np.argmax(score))
    return int(dx[win,0,0]),int(dy[win,0,0])


def find_star(rgb):
    gray=grey(rgb)
    dx,dy=center(gray)
    # Las regiones de lectura están lejos del borde. El desplazamiento no introduce datos.
    corrected=np.roll(gray,(-dy,-dx),axis=(0,1))
    radial_read=radial(corrected)
    plus=cross(corrected)
    return dict(dx=dx,dy=dy,radial=radial_read,cross=plus,ok=radial_read["ok"] and plus["ok"])


def symmetry(rgb):
    gray=grey(rgb)
    base=matrix(gray)
    bits=gray[16:112,16:112].reshape(16,6,16,6)[:,1:5,:,1:5].mean(axis=(1,3))>127.5
    match=float((bits==bits[::-1,::-1]).mean())
    return dict(agreement=match,ok=base["ok"] and .1<match<.9,
                flag=bool(match<=.1 or match>=.9))
