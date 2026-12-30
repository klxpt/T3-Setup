# Reuse the Strata model on CachyOS (no re-download)

The model data is plain files (GGUF shards, expert profile, tokenizer dir, MTP pack) and is
portable between the Windows and Linux Strata installs. Only the engine binaries are
Windows-specific; the launch configs bake absolute paths and are regenerated per OS.

## Copy from Windows

From CachyOS, mount the NTFS partition (it holds the Strata data disk) and copy both trees,
keeping the exact filenames and layout:

```
Strata-data\models\qwen4-35b-a3b\                      -> ~/.local/share/strata/models/qwen4-35b-a3b/
Strata-data\packs\qwen4-35b-a3b-ad-uncensored-iq3_s\   -> ~/.local/share/strata/packs/qwen4-35b-a3b-ad-uncensored-iq3_s/
```

(~55 GB total. Alternative: point the launcher at the mounted NTFS paths with `--model-path`
instead of copying — untested; copy is the known-good path. Presets and run-defaults live in
`~/.config/strata/` on each OS and are written by Strata itself; only the model trees are
shared.)

## Set up on CachyOS

1. Install Strata Terminal (its `strata update` pulls the Linux engine).
2. Launch with the same family/model flags as Windows, or `--model-path` at the copied
   `models/qwen4-35b-a3b/` tree; let Strata write its own Linux launch json.
3. Smoke-check: engine loads, `/metrics` answers on the usual port, then reuse as normal
   (OpenCode `strata` provider, strata-panel, this repo's checks).

## Gotchas

- ext4 is case-sensitive: copy with exact filenames, don't retype paths.
- Windows launch jsons contain absolute Windows paths — never copy them across, regenerate.
- Engine binaries are the only Windows-specific part of the install.

Open item from `docs/PLAN.md`: confirm the exact minimal file list and `--model-path`
semantics against the Strata research memo before switching from copy to mount.
