"""Medidas independientes del generador. Escala de intensidades de 0 a 255."""
import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.metrics import structural_similarity

from vida_forge.evaluator import _repetition
from vida_forge.windows import blocks
from vida_forge.window_policy import SENSOR

ERR_TOL=1e-7


def validate(rgb):
    if (rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.dtype.kind not in "fui"
            or not np.isfinite(rgb).all() or rgb.min()<-ERR_TOL or rgb.max()>255+ERR_TOL):
        raise ValueError("Imagen no válida")
    return rgb.astype(np.float64,copy=False)


def luma(rgb):
    return rgb @ np.array([.2126,.7152,.0722])


def compare(before,after):
    """Pasos de bueno a malo y viceversa con la definición previa en la escala de bytes."""
    return (float(np.mean((before<=.025*255)&(after>.05*255))),
            float(np.mean((before>.05*255)&(after<=.025*255))))


def channel_sse(x,ref):
    return (blocks(x.astype(float)-ref)**2).sum(axis=-1)


def repetition(high):
    return float(_repetition(high)[0])


class Reader:
    def __init__(self,ref,y):
        self.ref=validate(ref)
        self.y=y
        self.true=blocks(self.ref)
        if self.true.shape[:-1]!=y.shape or (np.abs(self.true.sum(-1)-y)>1).any():
            raise ValueError("La verdad no es compatible con la medida")
        self.determined=np.all(SENSOR.count(y)==1,axis=-1)
        self.gray=luma(self.ref)
        self.detail=self.gray-gaussian_filter(self.gray,1)
        self.rep=repetition(self.detail)

    def assess(self,candidate,raw_error,anchor_error,base_loss,mask):
        ref=self.ref
        x=validate(candidate)
        b=blocks(x)
        d=x-ref
        loss=(b-self.true)**2
        if np.any(loss[mask]!=0):
            raise ArithmeticError("Una respuesta consultada no coincide con la reserva")
        per_pixel=np.abs(d).mean(axis=-1)
        mse=float(np.mean(d*d))
        cause,fix=compare(raw_error,per_pixel)
        vs_frozen,fix_frozen=compare(anchor_error,per_pixel)
        gray=luma(x)
        fine=gray-gaussian_filter(gray,1)
        extra=np.maximum(np.abs(fine)-np.abs(self.detail),0)
        rep=repetition(fine)
        channel_loss=loss.sum(axis=-1)
        excess=np.maximum(np.abs(b.sum(axis=-1)-self.y)-1,0)
        known=self.determined|mask
        correct=(channel_loss==0).all(axis=-1)
        high_zeros=correct&~known
        known_ok=known&correct
        local_mean_loss=loss.mean(axis=(-2,-1))
        unknown=~known
        return dict(mse=mse,mae=float(per_pixel.mean()),
            psnr=float(10*np.log10(255**2/mse)) if mse else None,
            ssim=float(structural_similarity(ref,x,data_range=255.,channel_axis=-1,win_size=7)),
            violation=float((excess>ERR_TOL).mean()),sum_excess=float(excess.mean()),
            extra_detail=float(extra.mean()),unsupported=float((extra>12.75).mean()),
            lost_detail=float(np.maximum(np.abs(self.detail)-np.abs(fine),0).mean()),
            repetition=rep,extra_repeat=max(rep-self.rep,0),
            damage=cause,repair=fix,relative_damage=vs_frozen,relative_repair=fix_frozen,
            quad_hurt=int((channel_loss>base_loss+ERR_TOL).sum()),
            quad_improved=int((channel_loss<base_loss-ERR_TOL).sum()),
            fully_recovered=float(correct.mean()),covered=float(known.mean()),
            covered_correct=float(known_ok.mean()),unproved_equal=float(high_zeros.mean()),
            unknown_mse=float(local_mean_loss[unknown].mean()) if unknown.any() else None,
            visible_error=float((per_pixel>25.5).mean()),queries=int(mask.sum()))


def evaluate_chart(ref,candidate,ocr):
    """Se conoce el original en esta tarea condicionada. Nunca en generación desde texto."""
    from vida_forge.window_read import radial, cross, word, diagonals, slanted
    def average(g):
        return g[16:112,16:112].reshape(16,6,16,6)[:,1:5,:,1:5].mean(axis=(1,3))
    g=luma(candidate)
    truth=average(luma(ref))>127.5
    score=average(g)
    known=(score<=.35*255)|(score>=.65*255)
    match=truth==(score>127.5)
    guess=word(g,ocr)
    return dict(cell_correct=int((known&match).sum()),cell_false=int((known&~match).sum()),
                cell_abstain=int((~known).sum()),cell_coverage=float(known.mean()),
                star72=int(radial(g)["ok"]),plus=int(cross(g)["ok"]),cer=float(guess["cer"]),
                digits_exact=int(guess["ok"]),stripes_ok=int(diagonals(g)["ok"]),
                slant_ok=int(slanted(g)["ok"]))


def diversity(a,b,unknown):
    error=np.abs(blocks(a).astype(float)-blocks(b))
    delta=error.mean(axis=(-2,-1))
    return dict(seed_gap=float(delta.mean()),unqueried_gap=float(delta[unknown].mean()) if unknown.any() else None,
                unqueried_different=float((delta[unknown]>ERR_TOL).mean()) if unknown.any() else None)


def coverage(ref,candidate,y,seed):
    """Curvas de error observado al aceptar un porcentaje fijo de posiciones."""
    loss=channel_sse(candidate,ref).mean(axis=-1)/4.
    ranking=SENSOR.log_volume(y)
    tie=np.random.default_rng(seed).random(loss.size)
    order=np.lexsort((tie,ranking.ravel()))
    quality={}
    for rate in (10,50,90,100):
        k=loss.size*rate//100
        quality["mse_low_"+str(rate)]=float(np.mean(loss.ravel()[order[:k]]))
    return quality
