---
name: nova-api-tocka
description: Uporabi, ko dodajaš ali spreminjaš končno točko FastAPI v backend/app/routers (npr. nov GET/POST/PUT/DELETE pod /api/podjetja/{company_id}/...). Vodi skozi test, model, router, registracijo in klic funkcije quoteflow_private.
---

# Nova končna točka API

Velja za poslovne končne točke QuoteFlow. Najprej preberi ustrezno zgodbo v `docs/05`, podatkovni model v `docs/03`
in specifikacijo v `docs/specs/`, če obstaja.

## Koraki

1. **Ugotovi domeno in pot.** Pot je slovenska, v kebab-case in vezana na podjetje:
   `/api/podjetja/{company_id}/<domena>[/{id}]`. Če domena že ima router v `backend/app/routers/`, ga razširi.
2. **Najprej test** (skill `pisanje-testov`). V `backend/tests/test_<domena>.py` dodaj teste za:
   - uspešen odgovor in natančen nabor ključev v odgovoru,
   - 422 brez klica baze za neveljaven vhod in dodatna polja (`untouched`),
   - da se kliče prava funkcija `quoteflow_private.*` s pravim podjetjem (`reached`, `fake.called`).
   Poženi `PYTHONPATH=. python -m pytest -q tests/test_<domena>.py` in preveri, da test **pade**.
3. **Vhodni model** deduje `app.models.common.Input` (prepoveduje dodatna polja, obreže nize).
   Za zneske uporabi `Decimal` s `Plain` in omejitvami `Field` (glej `Amount`, `Money`, `TaxRate` v `common.py`).
   Polja, ki smejo biti prazna, naštej v `blank_ok`.
4. **Izhodni model** je `pydantic.BaseModel` z enakimi imeni stolpcev kot v bazi; nastavi `response_model`.
5. **Dostop:** `db=Depends(company_member('mojster'))` ali `'delavec'` iz `app.access`. Nikoli ne beri vloge iz zahtevka.
6. **Branje** je navaden `select` nad shemo `quoteflow` s parametri `%s` in obveznim filtrom po `podjetje_id`.
   **Pisanje** je samo klic funkcije: `select * from quoteflow_private.<funkcija>(arg=>%s, ...)`.
   Če funkcija še ne obstaja, se ustavi in vprašaj uporabnika — potrebna je nova migracija v `supabase/migrations/`.
7. **Status:** ustvarjanje vrne `201`, brisanje `204` (`Response(status_code=204)`).
8. **Registracija:** nov modul dodaj v uvoz in zanko `for module in (...)` v `backend/app/main.py` — **v istem urejanju**
   (uredi blok od uvoza do zanke ali zapiši datoteko naenkrat), sicer hook za lint vmes javi neuporabljen uvoz (F401).
   Bralna točka z več poizvedbami: 404, ko glava ni najdena (tuje podjetje), 409, ko stanje dokumenta izračuna ne dovoli.
9. **Frontend** (če je potreben): klic v `frontend/src/features/<domena>/api.ts` prek `services/api.ts`, tipi v `types.ts`.
10. **Preverjanje:** `ruff check .` in `PYTHONPATH=. python -m pytest -q` v `backend/` morata uspeti.

## Vzorec

```python
router = APIRouter(prefix='/podjetja/{company_id}')
master = company_member('mojster')

class PrimerInput(Input):
    naziv: str = Field(min_length=1, max_length=200)
    cena: Money

@router.post('/primeri', status_code=201, response_model=PrimerSaved)
def create(company_id: UUID, data: PrimerInput, db=Depends(master)):
    return db.execute('select * from quoteflow_private.shrani_primer(podjetje=>%s,naziv=>%s,cena=>%s)',
                      (company_id, data.naziv, data.cena)).fetchone()
```

Primer v celoti: `backend/app/routers/vrste_dela.py` in `backend/tests/test_vrste_dela.py`.

## Ne počni

- Ne računaj cen, DDV ali stanj v Pythonu, če to že dela funkcija v bazi.
- Ne piši neposredno v tabele (`insert`/`update`) iz routerja.
- Ne spreminjaj obstoječih migracij.
