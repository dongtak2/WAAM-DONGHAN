# Integration verification

- Supplied Validator v1.0.2 archive: 91 original files, all matched prior Validator snapshot hashes before integration. 89 files are byte-identical in the integrated archive. Only README.md (added BAHS section) and .gitignore (public test fixture exceptions) were extended.
- All 20 preserved BAHS solver Python modules match the previous release byte for byte. The old export adapter was replaced by scripts/run_bahs.py. All Python source files compile.
- Mock tests passed for the new adapter: all six model dispatches, exact solver flags, CPU affinity restoration, CSV summary, timeout handling, FAIL handling, and no battery condition. These tests are not physical or numerical validation.
- Original tests/01–06 config.yaml and target.stl files are preserved and Git-trackable. Git-staged solver normalized hashes match the manifest.
- Actual integrated folder generation and WAAM validation have not been run here: the available Python environment is not the original Python 3.11.9 environment and lacks Validator dependencies. The three CSVs are prior measured results, not new measurements. Re-run the six public models using the README.
