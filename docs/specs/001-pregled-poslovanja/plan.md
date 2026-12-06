# 001 — Načrt

## Spremembe

| Del | Datoteka | Sprememba |
|---|---|---|
| Baza | — | Brez sprememb. Uporabljata se obstoječi tabeli `projekt` (`faza`) in `racun` s posnetkom `postavka_ponudbe`. |
| Backend | `backend/app/routers/pregled.py` (nov) | `GET /api/podjetja/{company_id}/pregled`, dostop `company_member('mojster')`. |
| Backend | `backend/app/main.py` | Registracija routerja `pregled`. |
| Frontend | `frontend/src/features/business/` (nova mapa) | `types.ts`, `api.ts` (`getOverview`), `components/BusinessOverview.tsx`. |
| Frontend | `frontend/src/pages/WorkspacePage.tsx` | Na začetni strani mojstra pri izbranem podjetju prikaže `BusinessOverview`. |
| Dokumentacija | `README.md`, `docs/specs/001-…/` | Opis nove funkcionalnosti, stanje specifikacije. |

### Odgovor API

```json
{
  "faze": [{"faza": "pregled", "stevilo": 2}, {"faza": "ogled", "stevilo": 0}, "… vseh 7 faz v vrstnem redu poteka"],
  "racuni": {"izdani": "658.80", "placani": "500.00", "neplacani": "158.80"}
}
```

### Poizvedba

Ena bralna poizvedba, ki vrne eno vrstico:

- `faze`: `jsonb_object_agg(faza, stevilo)` iz `quoteflow.projekt` z `podjetje_id = company_id`,
- `izdani`, `placani`: `sum(postavka_ponudbe.koncna_cena)` čez `racun → ponudba → projekt`, samo `stanje_dokumenta = 'izdan'`;
  `placani` s `filter (where placano_ob is not null)`.

Python dopolni manjkajoče faze z 0 in izračuna `neplacani = izdani − placani`, zato je vsota vedno usklajena (kriterij 3).

## Varnost in pravila

- Dostop preveri `company_member('mojster')` (aktivna vloga mojstra pri tem podjetju in aktivna seja), sicer 403.
- Poizvedba vedno filtrira po `projekt.podjetje_id`; dodatno velja RLS za bralni dostop.
- Brez pisanja: samo `select`, brez klicev `quoteflow_private`.
- Frontend samo prikaže vrednosti; ne računa vsot.

## Testi

| Kriterij | Test |
|---|---|
| 1, 7 | `test_pregled.py`: vseh 7 faz v vrstnem redu, manjkajoče faze 0, prazno podjetje same ničle. |
| 2, 3, 4 | `test_pregled.py`: poizvedba omeji na `izdan` in sešteje `koncna_cena`; `placani + neplacani == izdani`. |
| 5 | `test_pregled.py`: poizvedba prejme `company_id`; brez vloge mojstra 403. |
| 6 | `test_pregled.py`: brez klicev `quoteflow_private` za pisanje. |
| UI | `business-overview.test.tsx`: prikaz faz in zneskov v evrih, klic prave poti, prikaz napake. |
