# Reversible file tickets

[Español and VFT1 field layout](FICHA.md) · [Implementation](../vida_forge/sidecar.py) · [All outcomes](../results/sidecar.json) · [Mathematical model](BLOCKS.md)

An edit can erase information. With both versions still available, create a VFT1 ticket. The exact edited file and its ticket allow you to recover the original file bytes, including metadata. **Keep tickets private. They can contain the complete original, including redacted information. No encryption is provided.** Keep independent backups.

```powershell
python -m pip install -e .
python -m scripts.ficha make --original docs/figures/clock-12583.png --edited docs/figures/clock-12583-after.png --out ../clock.vft
python -m scripts.ficha inspect --ticket ../clock.vft
python -m scripts.ficha restore --edited docs/figures/clock-12583-after.png --ticket ../clock.vft --out ../recovered.png
(Get-FileHash docs/figures/clock-12583.png).Hash -eq (Get-FileHash ../recovered.png).Hash
```

The final expression should return `True`. Outputs must be new paths on a file system with hard-link support. The portable default operates on arbitrary bytes up to 128 MiB per file in Python. It can preserve raw data as a file without developing the raw image. Each new ticket is decoded and verified before release. SHA-256 covers the original, the edit and the ticket body. It detects corruption. An adversary able to replace every hash could substitute a different package. Retain a trusted external digest for provenance.

The optional `--png-exact` flag also tests pixel deltas for matching RGB8 PNG images up to 12.6 megapixels whose original bytes can be reproduced by Pillow. These modes require a compatible encoder. Changing Pillow or its compression library may prevent recovery, which fails closed on digest mismatch. Preserve the environment for any reproducibility work.

Of twelve public synthetic pairs, ten had changed pixels. Two unchanged pairs were excluded from storage savings. We verified all 24 round trips across both configurations and rejected 72 negative controls. The ten originals and edits totalled 3,379,642 bytes. Keeping the edits with portable tickets cost 3,016,560 bytes. Allowing encoder-dependent PNG tickets lowered that to 2,000,172 bytes, a **40.82% reduction** including edits and headers. This was a small local-edit benchmark on 384 × 384 files. It establishes neither general compression performance nor an optimality guarantee. Unrelated edits may require the entire original plus 112 bytes.

```powershell
python -m scripts.ficha_bench --initial docs/figures --corrections docs/figures --out ../ticket.json
python -m pytest -q tests/test_sidecar.py
```

Test environment was Windows, Python 3.11.9, Pillow 12.1.1 with zlib-ng 2.3.2 and Python zlib 1.3.1. The [Spanish specification](FICHA.md#formato-vft1) describes the 80-byte header, the payload and its 32-byte trailer. Portable modes use identity, literal bytes, zlib, XOR followed by zlib, or retaining matching ends. Optional modes use RGB differences modulo 256 and horizontal prediction. Delta encoding has a long history, including [VCDIFF](https://www.rfc-editor.org/info/rfc3284/). This experimental format is independent and has no VCDIFF interoperability.
