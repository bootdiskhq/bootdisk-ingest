# HjemmePC 1999–2008

Fra roten av bootdisk-ingest med Python 3.10+ og bsdtar på macOS.

    PYTHONPATH=. python3 tools/homepc_batch.py /sti/til/samling ny-resultatmappe
    PYTHONPATH=. python3 tools/test_hpc_batch.py

Verktøyet behandler ISO og de to kjente MDX-bildene sekvensielt. Kjør én prosess per resultatmappe. Innleseren velger en av 19 profiler med SHA-256. Filnavn og sorteringsrekkefølge avgjør aldri hvilken profil som brukes. Dubletter hoppes over. Ukjente plater rapporteres med kontrollsum og gir feilstatus. Legg til nye profiler først etter kontroll av originalmeny, omtaler, bilder og antall poster. Ingen programmer fra platene startes.

Februar og august 1999 bruker pilotens format og bildereferanser. De andre profilene gir en JSON-fil per medium med stabil entry, title, src, desc, eventuell description_path, evidence, refs og pictures. Bilder lagres i images med SHA-256 som filnavn. Dette er lokale kildeobservasjoner. Resultatene skal gjennom katalog og publiseringskontroll før offentlig bruk. Ikke legg rådata eller mediefiler i Git.

## Kontrollpunkter

- Forvent 1 009 poster, derav 61 i de to pilotutgavene. Behold lik tittel fra forskjellige menydeler og unngå å telle alternative sorteringssider.
- Februar 2008 har 122 Freeware-poster, 47 Vista-poster og 20 øvrige. 184 har omtale etter supplering. Mappen for Backup4all sier 3.2 og omtalen sier 3.8.
- Suppleringen bruker avgrensede utdrag fra menyen og Word-HTML. Ingen komplette registreringsavsnitt skal publiseres. Ved profilendring må tekst og bildetilknytning kontrolleres på nytt.
- Director- og Windows-menyer kan inneholde dekor, reklame eller innebygde bilder uten dokumentert kobling. Uavklarte bilder utelates. Filnavn og mappenavn alene verifiserer ikke programversjon.
