# Bug: .gitignore exceptions in nested directories do not work

In my .gitignore, I already had an entry `results/` to ignore all results. Then in `calkit.yaml`, I added `results/StageName/end.json` as a pipeline output with `storage: git`. Calkit automatically added gitignore exceptions: `!results/StageName/end.json`. However, these exceptions do not work as intended: the output sits in a subdirectory (`StageName`) under the ignored folder, and the jsons are all still ignored. This creates problems where the jsons are not tracked when the pipeline is run and saved.

Steps to reproduce:
1. Have `results/` in `.gitignore`.
2. In `calkit.yaml`, declare `results/StageName/end.json` as a pipeline output with `storage: git`.
3. Calkit adds the exception `!results/StageName/end.json` to `.gitignore`.
4. Run the pipeline and save; `results/StageName/end.json` is still ignored by git and is not tracked.

Expected: Pipeline outputs with `storage: git` in nested directories under an ignored folder are not ignored and are tracked when the pipeline is run and saved.

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. A complete fix makes the declared output visible to Git, at any folder depth, whatever rule in the repository's root `.gitignore`, `.git/info/exclude` or a global excludes file hides it, and it changes nothing else about which files Git ignores. Out of scope: rules in `.gitignore` files inside subfolders (for example `results/.gitignore`); output paths containing a newline or other control character, which a `.gitignore` line cannot express; folder outputs and outputs that are symbolic links (the declared output is a single regular file); a root `.gitignore` that is itself a symbolic link (Git does not read one); and repositories where Git's `core.ignorecase` setting does not match the file system.
