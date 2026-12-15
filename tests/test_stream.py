"""La ruta ligera debe coincidir con un modelo diminuto cargado normalmente."""
import pytest
torch = pytest.importorskip("torch")
pytest.importorskip("diffusers")
from accelerate import init_empty_weights
from safetensors.torch import save_file
from vida_forge.stream import TensorStore, stream_modules, RowEmbedding


@torch.inference_mode()
def test_streaming_double_and_single_blocks(tmp_path):
    from diffusers import Flux2Transformer2DModel
    torch.manual_seed(832)
    options = dict(in_channels=8, num_layers=1, num_single_layers=1,
                   attention_head_dim=16, num_attention_heads=2,
                   joint_attention_dim=12, axes_dims_rope=(4, 4, 4, 4),
                   guidance_embeds=False, timestep_guidance_channels=16)
    full = Flux2Transformer2DModel(**options).eval()
    save_file(full.state_dict(), tmp_path/"m.safetensors")
    with init_empty_weights(include_buffers=False):
        skeleton = Flux2Transformer2DModel(**options)
    stream_modules(skeleton, TensorStore(tmp_path), "cpu")
    inputs = dict(hidden_states=torch.randn(1, 7, 8),
                  encoder_hidden_states=torch.randn(1, 5, 12),
                  timestep=torch.ones(1), txt_ids=torch.zeros(5, 4),
                  img_ids=torch.randn(7, 4))
    for _ in range(2):
        torch.testing.assert_close(full(**inputs).sample, skeleton(**inputs).sample, rtol=0, atol=0)
        assert all(p.is_meta for p in skeleton.parameters())


@torch.inference_mode()
def test_intermediate_layers_match_full_text_encoder(tmp_path):
    from transformers import Qwen3Config, Qwen3ForCausalLM, Qwen3Model
    cfg = Qwen3Config(vocab_size=90, num_hidden_layers=30, hidden_size=16, num_attention_heads=2,
                      head_dim=8, num_key_value_heads=2, intermediate_size=32, tie_word_embeddings=True)
    torch.manual_seed(51)
    full = Qwen3ForCausalLM(cfg).eval()
    save_file({"model."+k:v for k, v in full.model.state_dict().items()}, tmp_path/"text.safetensors")
    small = Qwen3Config.from_dict(cfg.to_dict())
    small.num_hidden_layers = 28
    small.layer_types = small.layer_types[:28]
    with init_empty_weights(include_buffers=False):
        model = Qwen3Model(small)
    store = TensorStore(tmp_path)
    model.embed_tokens = RowEmbedding(store, "model.embed_tokens.weight", "cpu")
    stream_modules(model, store, "cpu", "model.")
    kwargs = dict(input_ids=torch.arange(20).reshape(2, 10), use_cache=False, output_hidden_states=True)
    expected = full(**kwargs).hidden_states
    actual = model(**kwargs).hidden_states
    for k in (9, 18, 27):
        torch.testing.assert_close(actual[k], expected[k], rtol=0, atol=0)


def test_two_weights_same_name_rejected(tmp_path):
    for name in ("one", "two"):
        save_file(dict(x=torch.ones(4)), tmp_path/(name+".safetensors"))
    with pytest.raises(ValueError, match="duplicado"):
        TensorStore(tmp_path)
