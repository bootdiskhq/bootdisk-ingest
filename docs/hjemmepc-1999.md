# HjemmePC 1999 – lokal pilot

Kjør fra roten med Python og bsdtar på macOS. Bruk en privat resultatmappe.
JSON inneholder den lokale ISO-stien. Ingen kjørbare filer skal publiseres.

    PYTHONPATH=. python3 tools/homepc_pilot_ingest.py --february F.iso --august A.iso --output-dir /tmp/hpc-review
    python3 -m unittest discover -s tests -p test_hjemmepc.py

| Medium | Poster | Filhenvisninger | Uten treff | Bilder |
|---|---:|---:|---:|---:|
| HPC 02/99 | 26 | 34 | 2 | 25 |
| HPC 08/99 | 35 | 46 | 3 | 12 |

Februar er foreløpig basert på medienavnet. HTML-tittelen sier januar.
Fire februarposter har avvik mellom løpende tekst og lenkemål.
Begge platene mangler eksakt treff på cb32e45.exe og ar32c301.exe.
August mangler også o350no32.exe. Nesten like navn gir ingen automatisk kobling.

Filarkivet grupperes etter menyoverskrift med én referanse per filvalg.
Innlesingen skiller MiTheme-veiledningen fra programomtalen MiThemes.
Tidligere postrekkefølge er beholdt i dette datasettet. Løpenummer er ikke
varige identifikatorer for senere endringer i uttrekket.

Grafiske overskrifter, omtaler og knapper har kontrollert avskrift knyttet
til SHA-256. Nye grafiske omtaler krever ny avskrift. Filnavn alene er ikke
belegg. Syv bilder på Nytteprogrammer i februar er koblet etter menyrekkefølge.
Andre bilder er hentet fra detaljsiden eller samme menyblokk. Illustrasjoner
og logoer må ikke omtales generelt som skjermbilder.

Dette er en pilot for to profiler. Før ordinær publisering må stabile nøkler,
katalogimport, bildetyper og publiseringskontroll på plass. Nettvisningen er
en separat lokal prøve. Ikke legg ISO-er eller genererte mediedata i Git.
