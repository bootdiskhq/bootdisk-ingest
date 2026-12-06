# Experimental workshop introduction recovery

Maintenance snapshot of the reader used for the December 2026 recovery. It is
an explicit module (`python -m bootdisk_ingest.workshop_introductions`), not a
new default intake mode and not automatic publication approval.

The reader verifies original Director container bytes against the source inventory,
then inspects DTX labels, headings and text resources. Unique title-marker fallback
was needed for NVMax. Body/channel selection and other-title detection are
heuristics. `publication_eligible` means no detected title conflict, not validated
semantic identity. The source report retains the selected text resources and raw
bytes. The publishing recovery independently withheld PropertiesPlus images/text
where the associated description actually names Diskspace.

A shortened external cast is allowed only in the explicit introduction context
with the same first member. Strict behavior remains the default. IDs are not
renumbered and absent members remain unresolved. This does not make the full
14/2001 workshop executable or complete.

Local tests: 241 discovered, 181 passed, 60 optional unrelated media tests skipped.
The enabled original-media acceptance runs all three source trees and checks
AdAware/NVMax recovery and the PropertiesPlus conflict. All three extraction reports
were also reproduced before publication. Runtime execution is not tested.

Known follow-up before general integration: qualify selection rules beyond these
media, enforce a wholly atomic output and source/output isolation at this module's
entry point, formalize supplemental Catalog validation and release baseline handling,
and distinguish candidate artwork from publication-approved associations. The
historic module alone must not become an unattended deployment gate.
