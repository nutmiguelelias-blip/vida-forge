"""Smoke tests offline, en CPU, sin ningún peso descargado."""
import pytest

from vida_forge import lora

torch = pytest.importorskip("torch")
pytest.importorskip("diffusers")
pytest.importorskip("peft")


@pytest.fixture(autouse=True)
def cpu():
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        with torch.random.fork_rng(devices=[]):
            yield
    finally:
        torch.set_num_threads(previous)


def test_frozen_backbone_and_gradients():
    model, text, charts = lora._tiny()
    frozen = [(p, p.detach().clone()) for p in model.parameters()]
    params = lora._attach(model)
    assert params and all(not p.requires_grad for p, _ in frozen)
    flow, edges = lora._loss(model, text, charts[0], 0)
    edges.backward()
    assert any(p.grad is not None and p.grad.abs().sum() > 0 for p in params.values())
    torch.optim.AdamW(params.values()).step()
    assert all(p.grad is None and torch.equal(p, before) for p, before in frozen)
    assert torch.isfinite(flow)


def test_resume_and_ablation(tmp_path):
    path = tmp_path / "resumed.pt"
    lora.train(path, steps=1)
    resumed = lora.train(path, steps=3)
    direct = lora.train(tmp_path / "direct.pt", steps=3)
    ablation = lora.train(tmp_path / "edges.pt", steps=3, edge_weight=0.1)
    assert resumed["history"] == direct["history"]
    assert direct["history"][0]["flow"] == ablation["history"][0]["flow"]
    assert direct["history"][0]["grad"] != ablation["history"][0]["grad"]
    state = torch.load(path, weights_only=True, map_location="cpu")
    expected = torch.load(tmp_path / "direct.pt", weights_only=True, map_location="cpu")
    assert state["adapter"] and state["optimizer"]["state"]
    assert all(".lora_" in k and torch.equal(v, expected["adapter"][k])
               for k, v in state["adapter"].items())
    with pytest.raises(ValueError):
        lora.train(path, steps=4, edge_weight=0.1)
    with pytest.raises(ValueError):
        lora.train(path, steps=3, allow_download=True)
    with pytest.raises(ValueError):
        lora.apply_adapter(None, path)
