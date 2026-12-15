from pathlib import Path
import numpy as np, json, time, sys, hashlib,os
from PIL import Image, ImageOps
from vida_forge import rates
from vida_forge.sequence import prediction
from vida_forge.window_policy import constrain,named_seed
from vida_forge.windows import image,blocks
from vida_forge.small_channel import repeated
from scripts.seq_common import sources,context_id
from scripts.rate_transfer import fixed_mask
from scripts.rate_run import calibration
F=Path(os.environ['PYTHONPATH'])
L=F.parent/'vida-forge-lab'/'data'
W=np.array(json.loads((F/'results/sequence/validation.json').read_text(encoding='utf8'))['weights'],np.int64)
meta=json.loads((F/'data/manifest.json').read_text(encoding='utf8'))['items']
def sample(item):
    path=L/item['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
    with Image.open(path) as src:
        x=np.asarray(ImageOps.fit(ImageOps.exif_transpose(src).convert('RGB'),(256,256),Image.Resampling.LANCZOS)).copy()
    y=blocks(x).sum(-1,dtype=np.int64)
    y+=np.random.default_rng(named_seed('seq-validation',item['id'])).integers(-1,2,y.shape)
    return x,y
H=np.array([[1.,-1,1,-1],[1,1,-1,-1],[1,-1,-1,1]])
def components(x):return blocks(x).reshape(-1,3,4).sum(1,dtype=float)
def setup(y):
    base=prediction(y,W)
    T=components(base)
    S=T.sum(1)
    s=np.repeat(S,3)
    q=(T@(H.T*.5+.5))/np.maximum(1,S[:,None])
    q[S==0]=.5
    return base,s,q.ravel()
def feature(y):
    a=y.astype(float)/4
    z=np.pad(a,((1,1),(1,1),(0,0)),mode="reflect")
    d=np.array([z[i:i+128,j:j+128] for i in range(3) for j in range(3)])-a[None]
    u,b,c,e,f,g,h,j,k=d.mean(-1)
    v=np.sqrt((d*d).mean(axis=(0,-1)))
    xval=[v,b-j,e-g,e+g,b+j,c+h-k-u,c-u,k-h,h-u,k-c,g,e,b,j,abs(g)+abs(e),abs(b)+abs(j),a.mean(-1),255-a.mean(-1)]
    zz=np.stack(xval,axis=-1);zz=np.log1p(np.abs(zz))
    zz=np.concatenate([np.ones((128,128,1)),zz,zz**2/5],axis=-1)
    return zz.reshape(16384,-1)
def train():
    fx=[];dy=[]
    for _,x,y in sources(L):
        base,s,q=setup(y)
        residual=(components(x)-components(base))@H.T/12
        fx.append(feature(y));dy.append(abs(residual))
    xx=np.vstack(fx);dd=np.vstack(dy)
    w=np.linalg.solve(xx.T@xx+1.*np.eye(xx.shape[1]),xx.T @ np.log(1+dd))
    sc=np.expm1(xx@w)
    bb=np.vstack([np.quantile(sc,np.linspace(0,1,41),axis=0)])
    code=[]
    for j in range(3):
        b=np.searchsorted(bb[1:-1,j],sc[:,j])
        vals=[]
        for k in range(40):
            d=dd[b==k,j]
            if len(d)<10: d=dd[:,j]
            hi=d[d>1.2*d.mean()]
            vals.append((d.mean(),hi.mean() if hi.size else d.mean()))
        code.append(np.array(vals))
    return w,bb,code
def scales(y,par):
    w,bb,code=par
    sc=np.expm1(feature(y)@w)
    amp=np.stack([code[j][np.searchsorted(bb[1:-1,j],sc[:,j])] for j in range(3)],axis=1).reshape(-1,2)
    return amp
def mse(x,z):
    return ((x.astype(float)-z)**2).mean()

CAP=14336
def new_sender(x,seed):
    T=components(x)
    S=T.sum(1)
    p=(T@(H.T*.5+.5))/np.maximum(1,S[:,None])
    p[S==0]=0.5
    p=p.ravel()
    def make(mode,light,V=1.):
        r=np.random.default_rng(seed)
        count=r.poisson(light,CAP) if mode!='oracle' else np.full(CAP,1)
        def ask(ix,offset,mag,th,q):
            t=p[ix]; n=count[offset:offset+len(ix)]
            null=mag and mode=='wave'
            if null:
                mix=np.sqrt(t*(1-t)*q*(1-q))
                pr=(np.sqrt(t*(1-q))-np.sqrt((1-t)*q))**2+2*(1-V)*mix
                bg=2*(1-V)*q*(1-q)
                ok=np.clip(bg+th**2/np.maximum(4*q*(1-q),.001),0.,1.)
            else:
                pr=t
            if mode=='oracle': obs=pr
            else:
                hits=r.binomial(n,np.clip(pr,0,1))
                obs=hits/np.maximum(1,n)
            if null:return obs>ok
            if mag:return abs(obs-q)>th
            return obs>=q
        return ask
    return make
def pack(answer,noise):
    z=answer.reshape(-1,14)@(1<<np.arange(14))
    words=(3*z+1+noise).astype('>u2')
    return words.tobytes()
def unpack(data):
    z=np.frombuffer(data,dtype='>u2').astype(int)//3
    assert (z<16384).all()
    return ((z[:,None]>>np.arange(14))&1).astype(bool).ravel()
def build(y,par):
    base,s,q=setup(y)
    amp=scales(y,par)
    order=np.argsort(-amp[:,0],kind='stable')
    noise=np.random.default_rng(named_seed('protected',context_id(y))).integers(-1,2,1024)
    def policy(method,ask=None,data=None):
        assert (ask is None)!=(data is None)
        pos=0; packet=bytearray()
        def read(ix,mag):
            nonlocal pos
            assert len(ix)%14==0 and len(ix)==len(np.unique(ix))
            k=pos+len(ix)
            if ask is not None:
                th=6*1.2*amp[ix,0]/np.maximum(s[ix],1)
                answer=ask(ix,pos,mag,th,q[ix])
                buf=pack(answer,noise[pos//14:k//14])
            else:buf=data[pos//7:k//7]
            packet.extend(buf)
            decoded=unpack(buf)
            if ask is not None:assert np.array_equal(decoded,answer)
            pos=k
            return decoded
        coeff=np.zeros(len(q))
        if method=='fixed':
            chosen=order[:CAP]
            accepted=None
            scale=amp[chosen,0]
        else:
            K=(CAP//2 if method=='pair' else 10752)
            first=order[:K]
            flag=read(first,True)
            if method=='pair':
                chosen=first
                scale=amp[chosen,1]*flag
            else:
                hot=first[flag]
                n=min(len(hot),CAP-K)
                chosen=np.r_[hot[:n],order[K:CAP-n]]
                scale=np.r_[amp[hot[:n],1],amp[order[K:CAP-n],0]]
        sign=read(chosen,False)
        coeff[chosen]=(2.*sign-1.)*scale
        assert pos==CAP and len(packet)==2048
        delta=(coeff.reshape(-1,3)@H).reshape(128,128,1,4)
        out=constrain(np.clip(image(blocks(base).astype(float)+delta),0,255),y)
        assert np.max(np.abs(blocks(out).sum(axis=-1,dtype=int)-y))<=1
        return out,bytes(packet)
    return base,policy

def experiment(item,par,draws=3):
    x,y=sample(item)
    rid=item['id']
    base,policy=build(y,par)
    mu=constrain(repeated(y),y)
    mask=fixed_mask(y,rid).repeat(2,0).repeat(2,1)[:,:,None]
    edge=np.where(mask,x,mu)
    order=calibration()
    group=rates.Sender(x,order).encode('group',1,rid)
    assert len(group)==2048
    group0=rates.receive(y,group,'group',1,order)
    group1=rates.receive(y,group,'group',1,order,base)
    means=dict(edge=mse(x,edge),mean=mse(x,mu),ctxedge=mse(x,np.where(mask,x,base)),
               prior=mse(x,base),group=mse(x,group0),ctxgroup=mse(x,group1))
    for j in range(draws):
        sender=new_sender(x,named_seed('2passes'+str(j),rid))
        for name,method,mode,v in [('sign','fixed','direct',1),('pair','pair','wave',1),('classic','adaptive','direct',1),('wave','adaptive','wave',1),('wave99','adaptive','wave',.99),('ideal','adaptive','oracle',1)]:
            if name=='ideal' and j:continue
            out,packet=policy(method,ask=sender(mode,4096,v))
            if j==0 and name=='wave':
                test,copy=policy(method,data=packet)
                assert copy==packet and np.array_equal(test,out)
            means.setdefault(name,[]).append(mse(x,out))
    return {k:float(np.mean(v)) for k,v in means.items()}

lib=L.parent/'env/Lib/site-packages/skimage/data'
files='astronaut.png camera.png cell.png coins.png hubble_deep_field.jpg ihc.png microaneurysms.png moon.png motorcycle_left.png retina.jpg'.split()
newset=[]
used={i['sha256'] for i in meta}
for fn in files:
    path=lib/fn
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    assert h not in used
    used.add(h)
    newset.append({'id':'extra-'+path.stem,'path':str(path),'sha256':h})

def cold(y,par,b):
    # Las decisiones se descodifican a partir de los dos bytes de cada paquete.
    import struct
    assert len(b)==2048
    z=np.array([int(v//3)>>j & 1 for v in struct.unpack('>1024H',b) for j in range(14)])
    a=scales(y,par)
    order=np.argsort(-a[:,0],kind='stable')
    ix=order[:10752][z[:10752].astype(bool)][:3584]
    ext=order[10752:10752+3584-len(ix)]
    delta=np.zeros((16384,3))
    for n,k in enumerate(np.r_[ix,ext]):
        delta[k//3,k%3]=a[k,int(n<len(ix))]*(2*z[10752+n]-1)
    b0=blocks(prediction(y,W)).astype(float)
    h,v,t=delta.T
    r=np.column_stack([h+v+t,-h+v-t,h-v-t,-h-v+t]).reshape(128,128,1,4)
    return constrain(image(np.clip(b0+r,0,255)),y)
def stress(item,par):
    x,y=sample(item)
    s=item['id']; base,pol=build(y,par)
    mk=new_sender(x,named_seed('2passes0',s))
    a,b=pol('adaptive',ask=mk('wave',4096,1.))
    assert np.array_equal(cold(y,par,b),a)
    m=fixed_mask(y,s).repeat(2,0).repeat(2,1)[:,:,None]
    edge=np.where(m,x,constrain(repeated(y),y))
    res={'edge':[mse(x,edge)],'check':[mse(x,a)]}
    for seed in (5171,5172,5173):
        mk=new_sender(x,named_seed('extra'+str(seed),s))
        for name,mode,lam,v in [('direct','direct',4096,1.),('best','wave',4096,1.),('v99','wave',4096,.99),('low','wave',512,1.),('nophase','wave',4096,0.)]:
            z,b=pol('adaptive',ask=mk(mode,lam,v))
            res.setdefault(name,[]).append(mse(x,z))
    return {k:float(np.mean(v)) for k,v in res.items()}

# Evidencia original. Cada entero es el MSE multiplicado por 589824.
evidence="""id,edge,mean,ctxedge,prior,group,ctxgroup,sign,pair,classic,wave,wave99,ideal,check,direct,best,v99,low,nophase
gb82-flowers,99075738,153549999,78149478,115846569,97414056,81452355,74790525,79629808,70354629,70081427,76178606,69018363,70040877,70235284,69950159,75841481,74809259,106627148
gb82-grass,99803181,126606798,87270216,108895926,84836199,77332755,74073236,78160822,69585861,69362003,72727940,68553846,69368172,69670238,69087608,72819010,72984001,102687938
gb82-sand,126584202,161092605,116314965,139488777,116253552,109367313,104030590,113540526,104094711,103792860,109752113,102918840,103797924,104202737,103754593,110289959,109522115,136890094
gb82-sumac,93531738,138889941,46301223,61113978,87037128,49472793,44071372,44437882,38899642,38944245,44287280,37941246,38944734,38834620,38904502,44325597,44450720,73135643
gb82-sunset,2452848,17825142,1837230,9442104,10794138,8413152,6354071,5567691,6137098,5568072,7312336,4930248,5547198,6151541,5551840,7348461,5912468,10758897
gb82-waves,44883186,71338860,31958649,43940814,42104871,34885611,29606214,30770566,27657353,27547255,33715755,26473203,27600357,27589617,27639899,33653870,33170256,51885998
gb82-path,24600192,60340428,22386816,52487451,32939400,32278329,30642500,25193364,24086642,23885103,27263240,23042883,23845467,24085325,23855209,27362874,26471209,45340972
gb82-dog,13676523,31176141,8637924,16243332,17618346,13808316,13895505,11316327,11147750,10863346,17075242,10036656,10827927,11139853,10847520,17055081,13193171,26767431
gb82-bulb,3313167,26974371,1372527,12225375,9705300,9650748,7808176,5621966,6818288,5902486,12007593,5007297,5875374,6775089,5935986,11948547,7391053,18385130
gb82-house,1707849,22980006,1121712,9518013,10191882,9004986,5718936,5410361,6593461,5484238,9193694,4647930,5500893,6660014,5451834,9242094,6796302,13548154
extra-astronaut,54250263,121062732,34663770,60230742,66029169,52108176,35594014,32194351,27763651,27934371,32692575,26906730,27926775,27744987,27968637,32470465,32939761,60888528
extra-camera,19181961,68633856,17281362,43997688,32015052,32400012,22876627,20270144,18799458,18740966,24030288,17016618,18823089,18885362,18633877,23896036,23403937,41976561
extra-cell,607377,2371344,196197,398598,1341519,641772,1592969,462398,1252468,556734,2178508,456846,544248,1233939,549590,2212803,583448,3711064
extra-coins,40251492,97538094,35390478,62698383,51827592,52705977,31040589,31840112,27450426,27236809,34368989,25522809,27232203,27378568,27265746,34346355,33906861,56279546
extra-hubble_deep_field,32731308,94793826,30039372,67548945,47295816,44728098,38220717,34339953,30782789,31103639,31962875,30590760,31096875,30814353,31113249,32049148,32063388,62427612
extra-ihc,56872620,75551643,39953028,48518670,51930522,38672439,37218178,39949220,36180242,35910204,44692283,34647642,35905914,36010861,35914198,44265547,42607876,60804096
extra-microaneurysms,432168,869757,192450,233463,849717,252375,1055441,305485,1169467,392919,2362205,283191,393279,1191543,390879,2349985,355429,2772585
extra-moon,1652535,5703414,1485921,3499542,2926545,2720322,3330564,2845601,3637402,2824961,5695740,2250336,2842779,3595017,2784661,5613596,3293850,7918359
extra-motorcycle_left,107056797,164211570,77629434,108129102,101549439,83813460,62656706,65127011,56562104,56047356,61425253,55019490,56122653,56500054,56135425,61597759,61339419,97887844
extra-retina,3171267,20382807,2586510,8636958,9235710,7626210,6174377,5757279,6265958,5829864,8887914,5379699,5847708,6268827,5843224,8938535,6820118,13100994
earthrise,1084851,19686573,937269,9223374,8204142,8764464,5526629,3790513,3820503,3779062,4223955,3724524,,,,,,"""
def replay():
    ref=evidence.splitlines()
    keys=ref[0].split(',')[1:]
    par=train()
    photos=[i for i in meta if i['source']=='gb82']+newset
    illustration=next(i for i in meta if i['id']=='earthrise')
    assert len(photos)==20 and len(ref)==22
    rows=[]
    for j,item in enumerate(photos+[illustration]):
        z=experiment(item,par)
        if j<20:
            v=stress(item,par)
            assert v.pop('edge')==z['edge']
            z.update(v)
            rows.append([z[k] for k in keys])
        row=[item['id']]+[str(round(589824*z[k])) if k in z else '' for k in keys]
        assert ','.join(row)==ref[j+1],(row,ref[j+1])
        print('OK',item['id'],round(100*(1-z['wave']/z['edge']),4))
    X=np.array(rows)
    g=np.random.default_rng(20261215)
    B=sum(g.multinomial(10,np.full(10,.1),size=100000)@x for x in (X[:10],X[10:]))
    for k in ['wave','classic','best','wave99','sign','pair','low','nophase','ideal']:
        j=keys.index(k)
        u=100*(1-X[:,j]/X[:,0])
        ci=np.percentile(100*(1-B[:,j]/B[:,0]),[2.5,97.5])
        print(k,'MSE',X[:,j].mean(),'reduccion',100*(1-X[:,j].mean()/X[:,0].mean()),'IC',ci,'mediana',np.median(u),'mejor',sum(u>0),'meta',sum(u>=20))
    print('MSE edge',X[:,0].mean(),'evidencia sha256',hashlib.sha256(evidence.encode()).hexdigest())
if __name__=='__main__': replay()
