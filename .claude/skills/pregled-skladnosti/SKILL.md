---
name: pregled-skladnosti
description: Uporabi po združitvi pull requesta v main (ali na zahtevo za izbran PR), ko je treba spremembe primerjati s specifikacijami (docs/specs, uporabniške zgodbe) in zapisi arhitekturnih odločitev (docs/adr) ter pripraviti kratek povzetek odstopanj.
---

# Pregled skladnosti PR s specifikacijami in ADR-ji

Pregled je samo bralni: kode ne spreminjaj, ničesar ne commitaj. Rezultat je kratko poročilo.

## 1. Zberi spremembe

- PR podan s številko: `gh pr view <št> --json title,body,mergeCommit,files` in `gh pr diff <št>`.
- Brez `gh` ali za zadnji združeni PR: `git log --merges -1 main`, nato `git diff <merge>^1 <merge> --stat` in `git diff <merge>^1 <merge>`.
- Zapiši seznam spremenjenih datotek po področjih: backend (`backend/app`), frontend (`frontend/src`), baza (`supabase/migrations`),
  MCP (`mcp-server`), CI (`.github`), dokumentacija (`docs`).

## 2. Poišči ustrezno dokumentacijo

- Iz naslova, opisa PR, imena veje in commitov poberi oznake zgodb (`US-xx`) in funkcionalnosti (`Fxx`).
- Specifikacija: `docs/specs/NNN-<ime>/spec.md`, `plan.md`, `tasks.md` (če obstaja).
- Sprejemni kriteriji: `docs/05-uporabniske-zgodbe.md` (razdelek zgodbe). Obseg: `docs/02-funkcionalnosti-in-obseg.md`.
- ADR-ji: preberi naslove v `docs/adr/` in izberi tiste, ki pokrivajo spremenjena področja (npr. 0002 FastAPI, 0003 migracije,
  0004 vloge, 0008 organizacija frontenda, 0011 življenjski cikel ponudbe in računa). Upoštevaj samo ADR-je s statusom `sprejeto`.
- Poslovna pravila iz `AGENTS.md` (razdelek »Poslovna pravila«) veljajo vedno.

## 3. Primerjaj

Za vsako zahtevo (sprejemni kriterij, korak iz `tasks.md`, odločitev ADR) preveri v diffu in kodi:

- **Izvedeno:** zahteva je pokrita s kodo in testom.
- **Odstopanje:** koda nasprotuje zahtevi ali ADR-ju (npr. pisanje v bazo mimo `quoteflow_private.*`, poslovno pravilo na frontendu,
  urejanje obstoječe migracije, manjkajoče preverjanje vloge `company_member(...)`, spremenjena poslana ponudba).
- **Manjka:** zahteva iz specifikacije nima kode ali testa.
- **Ni mogoče presoditi:** dokumentacija je nejasna, manjka ali si nasprotuje. Navedi, kaj manjka.

Ne ugibaj: vsako trditev podpri z mestom v kodi (`pot:vrstica`) in z zahtevo (dokument + razdelek ali ID).

## 4. Poročilo

Kratek povzetek v slovenščini (do ene strani), v tej obliki:

```markdown
# Pregled skladnosti: PR #<št> <naslov>

**Zgodbe/funkcionalnosti:** US-xx, Fxx · **Specifikacija:** docs/specs/... · **ADR:** 00xx, 00yy
**Ocena:** skladno | manjša odstopanja | večja odstopanja

## Odstopanja
| # | Mesto v kodi | Zahteva / ADR | Opis | Predlagani popravek |
|---|---|---|---|---|

## Ni mogoče presoditi
- <zahteva> – <kaj v dokumentaciji manjka ali je nejasno>

## Pokrite zahteve
- <kriterij> – <datoteka testa>
```

Poročilo izpiši uporabniku. Če uporabnik to zahteva, ga shrani v `docs/razvoj/pregledi/pr-<št>-skladnost.md` ali za vsako
odstopanje predlagaj issue (`gh issue create` samo po potrditvi uporabnika).
