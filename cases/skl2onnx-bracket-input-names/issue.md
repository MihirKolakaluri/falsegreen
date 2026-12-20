# Input names are silently modified, leading to inputs mismatch during inference

When converting models using `convert_sklearn`, the input names given in `initial_types` are silently modified to comply with the ONNX specification, which asks for identifiers to follow the C90 identifier rules. As a result, the input names no longer match when you try to run inference, even when using exactly the same input data.

This behaviour is quite hidden. For example, a dataframe column named `home.dest` is renamed to `home_dest`, which makes the ONNX model fail at inference because the input data doesn't match anymore. ONNX runtimes don't actually enforce that naming rule, so the renaming is probably not even necessary.

It is also the kind of behaviour users might be tempted to work around by being "smart", but most smart solutions are wrong, especially when a renamed identifier might collide with an existing one.

Also, the line that turns input names into C-style identifiers is not correct: `re.sub("[^\\w+]", "_", seed)` leaves some special characters such as `+` unchanged.

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. A complete fix keeps every input name given in `initial_types` exactly as written, whatever characters it contains (spaces, dots, plus signs, brackets, slashes and other punctuation found in dataframe column names, or non-ASCII letters). The converted model must run in onnxruntime when fed data under those names and give the same results as the scikit-learn model. Out of scope: the empty name; names of the form `u(...)`, which skl2onnx reserves as a request for a generated name; and a name that is already taken by another variable in the same graph, which may still get a numeric suffix to stay unique.
