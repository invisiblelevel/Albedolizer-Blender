# Changelog

## 1.1.0

### Fixed

- Corrected Albedo is now saved (`--corrected-albedo`) and wired into Base Color for AI/Math correction.
- Generated AO is multiplied into Base Color; AO/Roughness/Metallic can fall back to ORM channels when separate maps are absent.
- Normal/Height now use proper Normal Map/Bump nodes; Albedo uses sRGB and PBR data maps use Non-Color.
- Regeneration adopts add-on 1.0.0 texture nodes and reuses tagged nodes instead of adding duplicates.
- Legacy Normal Map helpers and stale maps from removed outputs are cleaned up during migration.
- Cached image datablocks reload when regenerated files change on disk; failed report paths are validated before the existing node graph is touched.
- Materials without a Principled BSDF are only auto-wired when Material Output is free; an existing non-Principled shader is left intact with a clear error.
- CLI runs use a unique temporary report, so a failed run cannot read a stale `report.json` as success.
- CLI timeout and cancellation now work while the process is silent; stderr can no longer deadlock the pipes, and Windows child processes are stopped with the process tree.
- Cancelling/failing does not create a material; Cancel button/Esc clears progress, stale progress is reset on file load, and the busy lock is held until the worker actually stops.
- Preset auto-detection prefers `oxidized_metal`, `painted_metal`, `roof_tiles` and avoids short substring false positives.
- Empty/escaping output-subfolder preferences are rejected; batch reports real success/failure counts.
- Blender extension manifest tags are now valid (`Material`, `Node`, `Paint`, `Bake`), so `extension validate` passes.

### Added

- Advanced generation override panel (Height, Normal, AO, Roughness parameters).
- Custom Metallic and Roughness map inputs.
- Per-map 8/16-bit output depth.
- Save-corrected-Albedo and AO-to-Base-Color toggles.
- Progress cancel button, busy-state guard, and reset-on-load handler.
- Unit tests, bundled-CLI integration tests, and a Blender node/material smoke test.
