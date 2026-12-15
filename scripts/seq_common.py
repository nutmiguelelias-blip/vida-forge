"""Utilidades del receptor de G33. El catálogo solo usa siete fuentes conocidas."""
from hashlib import sha256
from time import perf_counter

import numpy as np
from PIL import Image, ImageOps

from scripts.window_input import ROOT, read
from vida_forge.sequence import Bank, Planner, hypotheses, check, PAID
from vida_forge.sequence_wire import Dialogue, PaidDialogue
from vida_forge.window_policy import SENSOR, named_seed
from vida_forge.windows import blocks

POLICIES = ("prior","same_sum","repeat","random","fixed_one","fixed_two","adaptive",
            "paid","plain_prior","plain_one","plain_two","plain_adaptive")
HISTORY = ("group","sparse","packet","ideal")
EXTRA = ("ctx_edge","ctx_group","ctx_sparse","ctx_packet")
ALL = ("mean","edge",*HISTORY,*EXTRA,*POLICIES)
PARS = {True: ("prior","same_sum","repeat","random","fixed_one","fixed_two"),
        False:("prior","fixed_one","fixed_two")}


def sources(folder, calibration=True):
    """Centro de 256² como en el ensayo previo. No se entrenan recortes del examen."""
    meta = read(ROOT/"data/manifest.json")["items"]
    cases = [s for s in meta if s["split"]=="dev"] if calibration else sorted(
        (x for x in meta if x["id"].startswith("gb82-")),key=lambda x:x["id"])[:4]
    check(len(cases) == (7 if calibration else 4), "Cambió el conjunto de desarrollo")
    for item in cases:
        source = folder/item["path"]
        check(sha256(source.read_bytes()).hexdigest()==item["sha256"], "Fuente modificada")
        with Image.open(source) as src:
            photo = ImageOps.fit(ImageOps.exif_transpose(src).convert("RGB"),(256,256),
                                 Image.Resampling.LANCZOS)
            ref = np.asarray(photo).copy()
        name = item["id"]
        a = SENSOR.primary(blocks(ref))
        label = "seq-train" if calibration else "seq-validation"
        y = a + np.random.default_rng(named_seed(label,name)).integers(-1,2,a.shape)
        yield name, ref, y


def training(folder):
    return Bank.fit([(ref,y) for _,ref,y in sources(folder)])


def context_id(y):
    """Semilla y desempate deducibles por ambas partes a partir del primer registro."""
    return sha256(y.astype("<i2").tobytes()).hexdigest()[:24]


def play(bank, y, *, oracle=None, packet=None):
    """Adquisición o reproducción. El único acceso del planificador al emisor es un bit."""
    check((oracle is None)!=(packet is None), "Se requiere un único modo de diálogo")
    started = perf_counter()
    key = context_id(y)
    p,d = bank.condition(y)
    times = {"context":perf_counter()-started}
    results, messages, logs = {}, {}, {}

    def open_channel(name):
        if packet is None:
            return Dialogue(key, oracle=oracle)
        return Dialogue(key,data=packet(name))

    def close_channel(name, wire):
        messages[name], logs[name] = wire.finish()

    for paired in (True,False):
        t = perf_counter()
        planner = Planner(y,p,hypotheses(d,paired),need_two=True)
        times["paired_setup" if paired else "plain_setup"] = perf_counter()-t
        for mode in PARS[paired]:
            name = mode if paired else "plain_"+mode.removeprefix("fixed_")
            t = perf_counter()
            channel = None if mode=="prior" else open_channel(name)
            results[name] = planner.static(mode,key,channel)
            if channel is not None:
                results[name][1].update(channel.agreement(results[name][0]))
                close_channel(name,channel)
            else:
                results[name][1].update(checked=0,inconsistent=0,inconsistent_blocks=0)
            times[name] = perf_counter()-t
        name = "adaptive" if paired else "plain_adaptive"
        t = perf_counter()
        wire = open_channel(name)
        results[name], prefix = planner.adaptive(wire,paid_prefix=paired)
        results[name][1].update(wire.agreement(results[name][0]))
        close_channel(name,wire)
        times[name] = perf_counter()-t
        if paired:
            t = perf_counter()
            if packet is None:
                back, reply = wire.charged()
            else:
                back, reply = packet("return"),packet("paid")
            short = PaidDialogue(key,back,reply)
            paid, _ = planner.adaptive(short,limit=PAID)
            b, log = short.finish()
            check(np.array_equal(paid[0],prefix[0]) and paid[1]==prefix[1]
                  and np.array_equal(paid[2],prefix[2]) and b==messages[name][:len(b)],
                  "El plan pagado necesitó respuestas extra")
            messages.update({"return":back,"paid":reply})
            logs["paid"] = log
            paid[1].update(short.agreement(paid[0]))
            results["paid"] = paid
            times["paid"] = perf_counter()-t
    check(set(results)==set(POLICIES), "Planes incompletos")
    return results, messages, logs, times
