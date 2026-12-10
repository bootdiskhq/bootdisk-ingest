# Originale skjermbilder fra leksjonssidene

## Kontrollert gjenfinning 10. desember 2026

Introduksjonsuttrekket sluttet å lete når et ikon var funnet. Separate skjermbilder ligger på senere leksjonssider. Ikon og skjermbilde må behandles uavhengig.

Denne leveransen gjenfinner 30 skjermbilder fra K-CD 13/2001 og ett fra K-CD 4/2002. Bildene er visuelt kontrollert mot leksjonen og bevart med BITD-, CASt-, palett- og containerbelegg. Ingen programmer kjøres, bilder tegnes om eller programversjoner utledes.

`workshop_lesson_images` gjentar et eksplisitt kontrollert utvalg. Profilene i `lesson-image-profiles/` binder hvert bilde til eksakt ingestmanifest, menypost, menypeker, introduksjon, leksjonsoverskrift, frame/channel, bitmapmedlem og kildehash. Ukjente kilder og endret belegg avvises. Eksisterende ikon blokkerer ikke skjermbildet.

```sh
python -m bootdisk_ingest.workshop_lesson_images \
  --source /path/to/kcd-13-2001 \
  --manifest /path/to/manifest.json \
  --profile docs/lesson-image-profiles/kcd-13-2001.json \
  --output /path/to/new-output
```

Resultatet følger `bootdisk-embedded-images-1`: kontroller med Catalogs `embedded_images.import_images`, konverter deretter med Publishs `embedded.publish`.

Dette er etterprøvbart gjenbruk av gjennomgåtte originalkilder, **ikke generell automatisk bildeidentifisering på nye CD-er**. Nye kildehashverdier krever ny vurdering. En generell oppdager må holde seg innen riktig leksjon, avvise felles bakgrunner og skille navn/versjonskonflikter.

## Åtte gjenværende av de opprinnelige 39 postene

| CD | Post | Uavklart kildeproblem |
|---|---|---|
| 13/2001 | K7 Tiny Personal Firewall | Ingen entydig leksjonspeker; I25s bilde kopieres ikke på grunnlag av samme navn. |
| 13/2001 | I15 FreshIcons | Felles skrivebordsbitmap; leksjonen bygger motivet med flere lag. Ingen separat bekreftet programskjerm. |
| 14/2001 | I15 FreshIcons | Samme begrensning som 13/2001. |
| 13/2001 | I24 Properties Plus | Menypeker/omtale peker til Diskspace. |
| 13/2001 | I27 Sandra 2001se | Leksjonen sier Sandra 2000. Versjonsavvik må vises eksplisitt før bildet brukes. |
| 13/2001 | I29 Stats 2000 | Bitmapens tittellinje sier Stats '98. Versjonsavvik. |
| 13/2001 | I30 SuperCat 4.2 | Leksjonen sier SuperCat 3.1. Versjonsavvik. |
| 13/2001 | I37 NVMax | Foreldet menypeker; tekst funnet, men ingen sikker bitmap i undersøkt leksjonsområde. |

## Kontroll

- 31 bilder visuelt kontrollert og reprosessert fra originalressursene.
- Catalog verifiserer bilder og containere mot ingestinventaret.
- Tester avviser endret manifest, nabooverskrift, feil menypeker, endret bitmap, duplikat og manglende vurdering.
- Originalmedietest: `BOOTDISK_INTRODUCTION_SOURCES=/path/to/dtx-last-three python -m unittest discover -s tests -p 'test_workshop*.py'`.
- Full lokal pakke: 250 tester, 190 bestått, 60 hoppet over (andre originalmedier ikke konfigurert). Nye originalmedietester er kjørt og består.
- Publiseringsprojeksjon: 4645 poster validert, 17076 filreferanser løst; 31 `screenshot_added`, 4614 uendrede poster. Identitet, omtale, status, ikoner og dokumenter beholdt.

Bygger på bevaringsgrenen fra PR33. Underliggende eksperimentell kode skal vurderes separat før merge. Datapublisering bruker den kontrollerte kjøringen og beholder eksisterende Web-kode.
