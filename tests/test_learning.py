import numpy as np
import pytest
torch = pytest.importorskip("torch")
from vida_forge import learn
from vida_forge.patterns import ambiguous_pair, make_chart
from vida_forge.restore import KINDS, degrade, forward
from vida_forge.verifier import ambiguity_floor, fit_table, Verifier, PUBLIC
from vida_forge.assessment import cell_score, decode_chart, edit_distance
from scripts.exam import prepare, check_lock, score
from scripts.predict import predict
from scripts.summary import paired, summarize


def test_restorer_initially_equals_classical_and_protects_visible_pixels():
    r, _ = make_chart(203)
    model = learn.ResidualRestore()
    for kind in KINDS:
        obs, p = degrade(r, kind, 89)
        xs = learn.experts(obs, p)
        data = torch.tensor(learn.features(xs, p))[None]
        assert torch.equal(model(data), data[:, :3])
    with torch.no_grad():
        model.body[-1].bias.fill_(.25)
    for kind in ("missing", "exposure"):
        obs, p = degrade(r, kind, 89)
        xs = learn.experts(obs, p)
        changed = learn.proposals(obs, p, [model])[4]
        keep = learn.editable(xs, p) == 0
        assert np.array_equal(changed[keep], xs[2][keep])


def test_penalty_targets_regression_only():
    target = torch.tensor([0., 0., 0.]).view(1, 1, 1, 3)
    pred = torch.tensor([.2, .7, 0.], requires_grad=True)
    initial = torch.tensor([0., .3, .01]).reshape_as(target)
    learn.preservation_loss(pred.reshape_as(target), target, initial).backward()
    assert pred.grad[0] > 0
    assert torch.equal(pred.grad[1:], torch.zeros(2))


def test_ambiguity_certificate_and_repeated_measurement():
    a, b, y = ambiguous_pair(7)
    obs, p = degrade(a, "down2", 3)
    assert np.array_equal(obs, forward(b, p))
    assert (ambiguity_floor(y, p) >= .25).all()
    assert not ambiguity_floor(y*0, p).any()
    obs, p = degrade(a, "missing", 4)
    assert np.isclose((ambiguity_floor(obs, p) > .1).mean(), 1/16)
    assert ambiguity_floor(a, {"kind":"noise"}) is None


def test_known_layout_reader_and_coverage():
    img, key = make_chart(730, 192)
    assert decode_chart(img, key) == key["text"]["value"]
    assert edit_distance("AB12", "A12") == 1
    assert edit_distance("", "H7") == 2
    for risk in (0., 1.):
        result = cell_score(img, np.full((192, 192), risk), key, {"kind":"blur"})
        assert result["bit_correct"] == 256*(1-risk)
        assert result["bit_unknown"] == 256*risk
        if risk:
            assert result["bit_risk"] is None
            assert result["bit_mi"] == 0
        else:
            assert result["bit_mi"] > .9


def test_paired_resampling():
    r = paired([.2, .2, .2])
    assert r["lo"] == r["hi"]
    assert paired([0.])["lo"] is None
    assert paired([-.1, .2]) == paired([-.1, .2])
    with pytest.raises(ValueError):
        paired([np.nan])


def test_exam_is_separate_replayable_and_detects_tampering(tmp_path, monkeypatch):
    monkeypatch.setattr(learn, "TRAIN_COUNT", 2)
    data, run, models = tmp_path/"data", tmp_path/"exam", tmp_path/"models"
    direct = learn.train(tmp_path/"direct", steps=3, threads=1)
    learn.train(models, steps=1, threads=1)
    resumed = learn.train(models, steps=3, threads=1)
    for k in ("plain", "guard"):
        assert resumed["runs"][k]["state_sha256"] == direct["runs"][k]["state_sha256"]
    fit_table(models, count=2)
    prepare(run, data, "synthetic", 1, 1, 128, "ef"*32)
    # Retirar la clave verifica que el reconstructor no depende de ella.
    secret = (run/"vault/key.json").read_bytes()
    (run/"vault/key.json").unlink()
    predict(run/"inbox", models, run/"predictions")
    (run/"vault/key.json").write_bytes(secret)
    check_lock(run)
    with pytest.raises(FileExistsError):
        predict(run/"inbox", models, run/"predictions")
    result = summarize(score(run, data))
    assert result["sources"]["procedural"]["count"] == 8
    assert set(result["twins"]) == set(PUBLIC)
    assert result["twins"]["A"]["pair_mse"] == 1/64
    file = next((run/"predictions").glob("*.npz"))
    file.write_bytes(file.read_bytes()+b"x")
    with pytest.raises(ValueError, match="alterada"):
        check_lock(run)
