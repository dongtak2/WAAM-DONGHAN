# Provenance

- WAAM Validator: https://github.com/Ha-An/WAAM_Validator, supplied v1.0.2 snapshot. Original LICENSE and NOTICE are retained for the Validator.
- BAHS solver development source: `fc7fac37626674726ea289dda636611e4ad7542d`. The 20 Python engine modules in `scripts/bahs/` are byte-identical to the prior verified release ZIP. The old submission adapter is replaced by `scripts/run_bahs.py` to match this layout.
- Solver lineage: https://github.com/hosukim03/waam-icpbl. The geometry, scheduling and collision foundations were reused; CAPS, ACPC, ILS, LACS and adaptive budget allocation extend them. No claim of entirely independent authorship. An upstream root license was not identified in the prior snapshot. Confirm permission for reuse and redistribution before publication; Validator's Apache-2.0 license does not automatically license these added solver files.
- The recorded Windows experiment CSVs are historical evidence, not newly measured in this integrated folder.
- `portfolio.py` is retained for source fidelity only; its legacy paths are not the supported BAHS entry point.
