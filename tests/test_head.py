import pytest

torch = pytest.importorskip("torch")
from vida_forge.head import LastLayerLoRA, fit_head, head_loss


def test_low_rank_update_and_protection_are_differentiable():
    torch.manual_seed(31)
    h=torch.randn(3, 20, 24)
    base=torch.randn(3, 20, 8)
    original=base.clone()
    target=torch.randn_like(base)
    model=LastLayerLoRA(24, 8, 3)
    assert torch.equal(base+model(h),base)
    with torch.no_grad():
        model.up.weight.normal_(0,.2)
    update = model(h)
    assert torch.linalg.matrix_rank(update.flatten(0,1)).item() <= 3
    loss,mse,damage = head_loss(base+update, target, base, 4.)
    assert loss >= mse and damage > 0
    loss.backward()
    assert model.down.weight.grad.abs().sum() > 0
    assert torch.equal(original,base)


def test_training_does_not_touch_the_features():
    g=torch.Generator().manual_seed(71)
    data = dict(hidden=torch.randn(3,18,24,generator=g),
                target=torch.randn(3,18,8,generator=g), frozen=torch.randn(3,18,8,generator=g))
    copy = {k:x.clone() for k,x in data.items()}
    x,h = fit_head([data], steps=3, coefficient=4)
    y,j = fit_head([data], steps=3, coefficient=4)
    assert h == j and all(torch.equal(x.state_dict()[k],v) for k,v in y.state_dict().items())
    assert all(torch.equal(data[k],copy[k]) for k in data)
