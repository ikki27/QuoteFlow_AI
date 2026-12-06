---
name: pisanje-adr
description: Uporabi, ko je treba zapisati arhitekturno odločitev (izbira tehnologije, sprememba podatkovnega modela, varnostnega pravila ali poteka) ali nadomestiti obstoječi ADR v docs/adr.
---

# Pisanje ADR

ADR-ji so v `docs/adr/`, predloga je `docs/adr/adr-template.md`.

## Koraki

1. Preberi obstoječe ADR-je, povezane s temo (`ls docs/adr`), da odločitev ni podvojena ali v nasprotju z veljavno.
2. Določi naslednjo številko: največja obstoječa + 1, štirimestno (`0014`).
3. Ime datoteke: `docs/adr/NNNN-kratek-opis-z-vezaji.md` (male črke, brez šumnikov).
4. Kopiraj predlogo in izpolni vse razdelke v slovenščini:
   - **Status:** praviloma `predlagano`; `sprejeto` samo, če je uporabnik odločitev potrdil.
   - **Datum:** današnji datum `LLLL-MM-DD`.
   - **Izvedba:** `načrtovana`, `delna` ali `izvedena`.
   - **Kontekst in problem:** zakaj je odločitev potrebna; navedi zgodbo (US-xx), funkcionalnost (Fxx) in povezane ADR-je.
   - **Obravnavane možnosti:** vsaj dve realni možnosti.
   - **Izid odločitve:** izbrana možnost in konkreten razlog za ta projekt.
   - **Posledice:** pozitivne in negativne.
   - **Preverjanje:** kako bodo testi ali pregled potrdili skladnost.
5. Če novi ADR nadomesti starega, staremu spremeni samo vrstico statusa v `nadomeščeno z ADR-NNNN`; vsebine ne prepisuj.
6. Dodaj povezavo na ADR v ustrezen dokument (`docs/04`, `docs/razvoj/…` ali spec funkcionalnosti).

## Pravila

- En ADR = ena odločitev. Kratko in konkretno, brez splošnih opisov tehnologij.
- Odločitve, ki spreminjajo varnost, vloge ali podatkovni model, vedno zahtevajo potrditev uporabnika pred statusom `sprejeto`.
