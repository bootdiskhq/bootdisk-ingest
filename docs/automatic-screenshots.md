# Automatic lesson screenshots

The normal project intake now invokes `python -m bootdisk_ingest.workshop_screenshots SOURCE MANIFEST OUTPUT` for every primary source and supplemental workshop source. The output is atomic, new and outside source media. Original programs are never executed.

An existing icon does not stop screenshot discovery. Existing explicit screenshot files are retained. The supported Director workshop profile binds an introduction to its exact title and source pointer, searches a bounded section (next qualified introduction or 32 frames), requires a matching lesson title, rejects shared desktop/navigation bitmaps and reports ambiguity. Version conflicts visible in lesson text are withheld. This is static source evidence, not runtime execution, OCR or verification of the executable's version.

Already reviewed selections are bundled as package data. They replay only if **all recorded menu/cast source hashes**, entry name/pointer, bitmap metadata, heading and pixel hash agree. A regenerated manifest timestamp does not invalidate unchanged original bytes. New sources cannot inherit these reviews through a shared title. The existing 31 visual reviews therefore need not be repeated on the same discs.

Outputs:

- `coverage.json`: one `existing`, `selected` or `unresolved` result for every source entry, with reasons.
- `images/images.json`: preserved BITD/CASt/CLUT resources and exact containers, using the existing embedded-image contract. Catalog verifies their original-byte associations; Publish decodes them.
- No supported lesson container: explicit coverage report, with normal file-based screenshots unchanged.
- Unsupported/corrupt declared container: intake stops; it does not silently pretend coverage is complete.

Dependencies include the bounded late-DTX reader for the three acceptance sources, and Catalog's corresponding original-byte replay (PR60). The historical experimental introduction-text recovery and reviewed-only CLI are not required or introduced as default modes.

## Acceptance

The complete project intake was run on K-CD 13/2001, 14/2001 and 4/2002: 205 posts, 166 original file screenshots, 31 lesson screenshots, eight explicit unresolved source exceptions. Both generic discovery and pinned visual-review replay are exercised. No hand edits of generated entry data are needed.

The unresolved posts are 13/2001 K7, I15, I24, I27, I29, I30, I37 and 14/2001 I15. Reasons include shared composited desktop artwork, wrong/missing pointers and older versions in lesson material. Missing screenshots do not invent an identification task or an image. New unknown layouts may still need parser qualification.

Tests cover icon-versus-screenshot regression, existing-image preservation, wrong headings, neighboring sections, shared backgrounds, ambiguous bitmaps, repeated internal markers, version conflicts, output isolation, absent containers and real media. Run with `BOOTDISK_INTRODUCTION_SOURCES` and `BOOTDISK_LATE_DTX_SOURCES` pointing at the original three-disc workspace. Other optional media tests remain explicitly skipped when their sources are absent.
