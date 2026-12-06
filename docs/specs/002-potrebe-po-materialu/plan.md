# 002 — Načrt

## Spremembe

| Del | Datoteka | Sprememba |
|---|---|---|
| Baza | — | Brez sprememb. Uporabljajo se `material_ponudbe`, `postavka_ponudbe`, `material`, `vrsta_materiala` in `zaloga` (branje mojstra prek RLS že obstaja). |
| Backend | `backend/app/routers/potrebe.py` (nov) | `GET /api/podjetja/{company_id}/projekti/{projekt_id}/ponudbe/{ponudba_id}/potrebe-materiala`, dostop `company_member('mojster')`. |
| Backend | `backend/app/main.py` | Registracija routerja `potrebe`. |
| Frontend | `frontend/src/features/quotes/` | `types.ts` (`MaterialNeeds`), `api.ts` (`getMaterialNeeds`), `components/MaterialNeeds.tsx`. |
| Frontend | `frontend/src/features/quotes/components/QuoteEditor.tsx` | Pri poslani, sprejeti ali zavrnjeni ponudbi prikaže `MaterialNeeds`. |
| Frontend | `frontend/e2e/fixtures.ts`, `frontend/e2e/material-needs.spec.ts` | Lažna pot in preverjanje videza (namizno, mobilno). |
| Dokumentacija | `README.md`, `docs/specs/002-…/` | Opis funkcionalnosti, stanje specifikacije. |

### Odgovor API

```json
{
  "ponudba_id": "…", "stevilka": "P-2026-0001", "razlicica": 1,
  "materiali": [
    {"material_id": "…", "sifra": "LEP-01", "naziv": "Lepilo", "enota": "kg",
     "potrebno": "60.0000", "na_zalogi": "45.0000", "primanjkljaj": "15.0000", "primerljivo": true,
     "lokacije": [{"lokacija": "Skladišče", "kolicina": "30.0000"}, {"lokacija": "Kombi", "kolicina": "15.0000"}]}
  ]
}
```

### Poizvedbi

1. Glava: `ponudba` ⋈ `projekt` z `podjetje_id = company_id`, `projekt_id`, `ponudba_id` → `id, stevilka, razlicica, stanje`.
   Brez vrstice 404; `stanje = 'osnutek'` → 409.
2. Potrebe: `material_ponudbe` ⋈ `postavka_ponudbe` (samo izbrana ponudba), `group by material_id, enota`,
   `potrebno = sum(round(kolicina_na_enoto × izmera_skupaj × kolicina, 4))` (enako kot `kolicina_skupaj` v `ponudbe.py`).
   Levo pridružen `material` (trenutna enota, šifra) in zaloga `zaloga ⋈ material ⋈ vrsta_materiala` z `podjetje_id = company_id`:
   `na_zalogi = sum(kolicina)` in `lokacije` (`jsonb_agg`). Če se enota posnetka in trenutna enota razlikujeta, je `primerljivo = false`.

Python izračuna `primanjkljaj = max(potrebno − na_zalogi, 0)` za primerljive vrstice; pri neprimerljivih sta `na_zalogi` in `primanjkljaj` `null`.
Vrstni red: najprej vrstice s primanjkljajem, nato po nazivu.

## Varnost in pravila

- Dostop preveri `company_member('mojster')`, sicer 403. Ponudba drugega podjetja ali projekta vrne 404 (enako sporočilo kot ostale poti ponudb).
- Obe poizvedbi filtrirata po `projekt.podjetje_id` oziroma `vrsta_materiala.podjetje_id`; dodatno velja RLS.
- Brez pisanja: samo `select`, brez klicev `quoteflow_private`, brez rezervacije zaloge.
- Frontend samo prikaže vrednosti; ne računa potreb ali primanjkljaja.

## Testi

| Kriterij | Test |
|---|---|
| 1, 2, 3 | `test_potrebe.py`: primanjkljaj 15 pri 60/45, 0 pri zadostni zalogi, vrstni red; `test_potrebe_database.py`: 20 m² × 3 kg = 60 kg, dve postavki se seštejeta, zaloga na dveh lokacijah 45 kg. |
| 4 | `test_potrebe.py`: neprimerljiva vrstica ima `null` zalogo in primanjkljaj. |
| 5 | `test_potrebe_database.py`: sprememba sestave vrste dela po pošiljanju ne spremeni potreb. |
| 6 | `test_potrebe.py`: 404 brez ponudbe, parametri vsebujejo podjetje; brez vloge 403. `test_potrebe_database.py`: zaloga drugega podjetja ni vključena, tuj mojster 403. |
| 7 | `test_potrebe.py`: osnutek 409. |
| 8 | `test_potrebe.py`: brez klicev `quoteflow_private`, poti za pisanje 405. |
| 9, UI | `material-needs.test.tsx`: tabela s primanjkljajem, prazen seznam, napaka; QuoteEditor pri osnutku potreb ne kliče. |
