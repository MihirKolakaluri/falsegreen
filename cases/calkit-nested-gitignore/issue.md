# Bug: .gitignore exceptions in nested directories do not work

In my .gitignore, I already had an entry `results/` to ignore all results. Then in `calkit.yaml`, I added `results/StageName/end.json` as a pipeline output with `storage: git`. Calkit automatically added gitignore exceptions: `!results/StageName/end.json`. However, these exceptions do not work as intended: the output sits in a subdirectory (`StageName`) under the ignored folder, and the jsons are all still ignored. This creates problems where the jsons are not tracked when the pipeline is run and saved.

Steps to reproduce:
1. Have `results/` in `.gitignore`.
2. In `calkit.yaml`, declare `results/StageName/end.json` as a pipeline output with `storage: git`.
3. Calkit adds the exception `!results/StageName/end.json` to `.gitignore`.
4. Run the pipeline and save; `results/StageName/end.json` is still ignored by git and is not tracked.

Expected: Pipeline outputs with `storage: git` in nested directories under an ignored folder are not ignored and are tracked when the pipeline is run and saved.

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. In scope: the declared output becomes visible to Git whatever rule hides it in the repository's root `.gitignore`, `.git/info/exclude` or a global excludes file (folder rules such as `results/`, `/results/`, `results/*` or `results/**`, exceptions earlier or later in the file, an exception line already present), at any depth, and no other file changes whether Git ignores it. Out of scope: rules in `.gitignore` files inside subfolders (for example `results/.gitignore`); the fix only has to handle rules that come from the root `.gitignore`, `.git/info/exclude` and global excludes. Also out of scope: output paths containing a newline or other control character, which a `.gitignore` line cannot express. The declared output is a single regular file: folder outputs and outputs that are symbolic links are out of scope. So is a root `.gitignore` that is itself a symbolic link (Git does not read one). So are repositories where Git's `core.ignorecase` setting does not match the file system (for example `core.ignorecase=true` on a case-sensitive disk).
