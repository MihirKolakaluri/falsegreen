# Layout creation can write and delete temporary files outside its work folder

When layouts are computed for a `.pxl` input file, one temporary layout file is written per component into a temporary work folder, named `{component_id}_layout.parquet`. The component id comes from the input `.pxl` file.

An absolute component id, or one containing `..` segments, can cause the temporary layout file to be written outside the work folder. Later, when the layouts are added to the pixel file, that file is deleted from the outside location. A crafted input can therefore overwrite and remove files the process can write.

Normal component ids are hashes and should continue to work.

Expected: Each component id must be a single plain filename segment on the operating system running Pixelator. Reject empty ids, `.`, `..`, absolute paths, and ids containing a path separator or a NUL character. Reject these ids even when resolving the resulting path would keep the file inside the work folder.

For each invalid component, raise an error before computing its layout coordinates or writing its temporary layout file. No component-derived temporary layout file may be created, overwritten or removed outside the work folder.
