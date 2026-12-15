"""Compara seis ramas simultáneas con seis inferencias aisladas."""
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("diffusers")
from scripts.generate_base import delta_hook, guidance, schedule, velocity


class Mini(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.proj_out = torch.nn.Linear(4, 4, bias=False)
        with torch.no_grad():
            self.proj_out.weight.copy_(torch.eye(4))

    def forward(self, hidden_states, timestep, encoder_hidden_states, img_ids, **kwargs):
        values = (hidden_states + encoder_hidden_states[:, :1] + timestep[:, None, None]
                  + img_ids.to(hidden_states.dtype))
        return (self.proj_out(values),)


def test_batched_guidance_does_not_mix_trajectories():
    torch.manual_seed(222)
    net = Mini()
    heads = dict(plain=lambda x: x*.10, protected=lambda x: x*(-.25))
    hook = net.proj_out.register_forward_hook(delta_hook(heads))
    pipe = SimpleNamespace(transformer=net, _prepare_text_ids=lambda x: torch.zeros_like(x))
    x = torch.randn(3, 5, 4)
    t = torch.tensor(500.)
    a = torch.randn(3, 3, 4)
    b = torch.randn(3, 3, 4)
    ids = torch.arange(60, dtype=torch.int64).reshape(x.shape)
    together = velocity(pipe, x, a, b, ids, t, True)
    apart = velocity(pipe, x, a, b, ids, t, False)
    hook.remove()
    assert torch.equal(apart, together)
    for i, factor in enumerate((0., .10, -.25)):
        def isolated(caption):
            z = net(x[i:i+1], t[None]/1000, caption[i:i+1], ids[i:i+1])[0]
            return z + z*factor
        expected = guidance(isolated(a), isolated(b))
        torch.testing.assert_close(expected, together[i:i+1], rtol=0, atol=0)
    with pytest.raises(ValueError):
        delta_hook(heads)(None, (x[:2],), x[:2])


def test_schedule_resume_matches_no_interruption():
    from diffusers import FlowMatchEulerDiscreteScheduler
    def runner(start, end, x):
        p = SimpleNamespace(scheduler=FlowMatchEulerDiscreteScheduler(
            use_dynamic_shifting=True, time_shift_type="exponential"))
        times = schedule(p, 256, 50, torch.device("cpu"))
        assert len(times) == 50 and (times[1:] < times[:-1]).all()
        p.scheduler.set_begin_index(start)
        for i in range(start, end):
            pred = x*.2 + times[i]*.001
            x = p.scheduler.step(pred, times[i], x, return_dict=False)[0]
        return x
    x = torch.ones(3, 8, 4)
    full = runner(0, 50, x)
    half = runner(0, 23, x)
    assert torch.equal(full, runner(23, 50, half.clone()))
