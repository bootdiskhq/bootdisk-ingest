# Bounded late-DTX recovery

Maintenance snapshot, 6 December 2026. This branch preserves local code used for
K-CD 13/2001 (71 entries), 14/2001 (71) and 4/2002 (63). It is deliberately a
bounded recovery, not qualification of arbitrary Knuser or repeated INI files.

Knuser sources are accepted only for the two recorded content hashes and root
folder semantics. Repeated K.DTX sections on the qualified 4/2002 source are read
as separate physical occurrences; Pixia/Flytter and the repeated language rows
retain explicit occurrence selectors. The 13/2001 quiz title/description comes
from the primary menu; question/answer bytes are preserved, not published as
another sixty programs.

Catalog must replay these selectors against preserved bytes; see the matching
Catalog maintenance branch. Project intake must recognize Knuser metadata before
allowing the separate workshop profile, to avoid duplicate source rows.

Local validation: full unit discovery ran 235 tests, 175 passed and 60 optional
media tests skipped. Separate replay against all three original source trees
compares source IDs, raw fields and normalized fields to the published manifest
observations. This does not certify runtime behavior or complete media coverage.

Review limits: qualified hashes/selectors need review against their source records;
unknown layouts remain rejected. The separate Director introduction recovery is
not included in this branch. Keep both changes separate until combined acceptance.

Enable the original-media test with `BOOTDISK_LATE_DTX_SOURCES` pointing to a
source workspace containing the three CD directories and `final/*-observe/manifest.json`.
