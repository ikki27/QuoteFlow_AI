# 002 — Potrebe po materialu

- **Zgodba / funkcionalnost:** US-15, F15 ([docs/05](../../05-uporabniske-zgodbe.md#us-15--potrebe-po-materialu))
- **Stanje:** izvedeno (spec in načrt potrdil uporabnik 2026-12-06)

## Problem

Mojster po poslani oziroma sprejeti ponudbi ne ve, ali ima dovolj materiala za izvedbo. Materiali so zapisani v
posnetku ponudbe po postavkah (`material_ponudbe`), zaloga pa po lokacijah (`zaloga`). Mojster mora danes ročno
množiti količine na enoto z izmerami, seštevati isti material iz več postavk in primerjati z zalogo na vseh lokacijah.
Pregled potreb mu to izračuna in pokaže primanjkljaje, preden začne z delom.

## Obseg

- V obsegu:
  - potrebna količina vsakega materiala poslane, sprejete ali zavrnjene ponudbe:
    `kolicina_na_enoto × izmera_skupaj × kolicina` po postavki, seštevek istega materiala čez vse postavke,
  - zaloga istega materiala na vseh lokacijah lastnega podjetja (skupaj in po lokacijah),
  - primanjkljaj `max(potrebno − na zalogi, 0)`,
  - prikaz pod ponudbo v delovnem prostoru mojstra (ne pri osnutku).
- Izven obsega:
  - rezervacija, premiki ali poraba zaloge (F24),
  - pretvorba enot (kg ↔ vreča …),
  - potrebe za osnutek ponudbe (osnutek nima materialnega posnetka),
  - pregled za stranko ali delavca,
  - sprememba podatkovnega modela ali nova migracija.

## Sprejemni kriteriji

1. Ko mojster odpre potrebe poslane ponudbe s postavko 20 m² in materialom 3 kg/m², vidi 60 kg potrebnega materiala.
2. Isti material iz več postavk ponudbe se sešteje v eno vrstico.
3. Če je na lokacijah skupaj 45 kg tega materiala, vidi 45 kg na zalogi in 15 kg primanjkljaja; pri zadostni zalogi je primanjkljaj 0.
4. Če se enota materiala v posnetku razlikuje od trenutne enote materiala, sistem količin ne primerja:
   zaloga in primanjkljaj sta prazna, vrstica je označena kot neprimerljiva. Različnih materialov ne sešteva.
5. Potrebe uporabljajo materialni posnetek ponudbe; poznejša sprememba sestave vrste dela ali cene materiala ne spremeni potreb.
6. Šteje samo zaloga materialov podjetja ponudbe; ponudba drugega podjetja ali neobstoječa ponudba vrne 404,
   uporabnik brez aktivne vloge mojstra pri podjetju dobi 403.
7. Za osnutek ponudbe sistem vrne 409 s sporočilom, da so potrebe na voljo po pošiljanju.
8. Pregled samo bere: ne kliče funkcij `quoteflow_private`, ki pišejo, in ne spremeni zaloge.
9. Ponudba brez materialov vrne prazen seznam, vmesnik pa sporočilo »Ponudba nima materialov.«

## Odprta vprašanja

- ~~Ali naj bodo potrebe vidne tudi pri zavrnjeni ponudbi?~~ Odločeno: da (samo branje, mojster lahko primerja različice).
