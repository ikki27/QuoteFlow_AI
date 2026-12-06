---
name: pisanje-testov
description: Uporabi, preden spremeniš kodo backenda ali frontenda, in ko pišeš ali popravljaš teste (pytest v backend/tests, Vitest v frontend/src/tests). Opisuje pravilo »najprej test«, poimenovanje, pripomočke in ukaze.
---

# Pisanje testov po konvencijah QuoteFlow

Pravilo projekta: **najprej test, nato koda.** Test opiše želeno vedenje in mora pred implementacijo pasti.

## Postopek

1. Iz zgodbe (`docs/05`) ali `docs/specs/<NNN>/spec.md` izpiši sprejemne kriterije.
2. Za vsak kriterij napiši vsaj en test. Ime testa je slovenski stavek o vedenju.
3. Poženi test in preveri, da pade iz pravega razloga (ne zaradi napake v uvozu ali sintaksi).
4. Implementiraj, ponovno poženi, nato poženi še celoten nabor in lint.

## Backend (pytest)

| Vrsta | Datoteka | Kdaj |
|---|---|---|
| API brez baze | `tests/test_<domena>.py` | validacija, statusne kode, ključi odgovora, klic prave funkcije |
| Z bazo | `tests/test_<domena>_database.py` | RLS, izolacija podjetij, funkcije `quoteflow_private` |

- API testi uporabljajo pripomočke iz `tests/v3_support.py`:
  `api` (fixture odjemalca), `Fake([vrstice])` (lažna baza), `call(client, method, path, body)`,
  `untouched(r, fake)` (422 brez pisanja), `reached(r, fake, 'funkcija')`, `fake.called('funkcija')`.
- `Fake` vrne **iste vrstice za vsako poizvedbo**. Če točka izvede več poizvedb (npr. glava ponudbe, nato podrobnosti),
  uporabi `Seq([glava], [vrstice…])` iz `v3_support.py`: vsak `execute()` dobi naslednji seznam (primer `test_potrebe.py`).
- Neveljavne vhode zberi v seznam in uporabi `@pytest.mark.parametrize` (glej `BAD` v `test_vrste_dela.py`).
- Testi z bazo imajo na vrhu
  `pytestmark = pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='Requires disposable local Supabase')`
  in tečejo le na lokalnem Supabase (`supabase start`, `supabase db reset`). Nikoli na oddaljeni bazi.
- Vsaka nova poslovna operacija potrebuje test izolacije: uporabnik drugega podjetja dobi 404/403.

Ukazi (v `backend/`):

```sh
PYTHONPATH=. python -m pytest -q tests/test_<domena>.py   # en modul
PYTHONPATH=. python -m pytest -q                         # vse
ruff check .
```

## Frontend (Vitest + Testing Library)

- Datoteka: `frontend/src/tests/<domena>.test.tsx`; ime v `describe`/`it` je slovensko.
- API je vedno lažen: `vi.mock('../services/api', () => ({ api: vi.fn() }))`, nato `vi.mocked(api).mockImplementation(...)`.
- Elemente iščeš po vlogi in oznaki (`findByRole('button', {name: '…'})`, `getByLabelText('…')`), ne po razredih CSS.
- Uporabnikova dejanja izvajaš z `userEvent`; preveri, s katero potjo, metodo in telesom je bil poklican `api`.
- Pomožni `render` je v `src/tests/render.tsx`, nastavitev v `src/tests/setup.ts`.

Ukazi (v `frontend/`):

```sh
npx vitest run src/tests/<domena>.test.tsx   # en modul
npm test                                     # vse
npm run lint
```

E2E (`npm run test:e2e`) poganjaj pri spremembah celotnega poteka; API je tam nadomeščen v `e2e/fixtures.ts`.
Navigacija v e2e (ne ugibaj povezav): pod 800 px najprej `getByRole('button', {name: 'Meni'})`, nato
`getByRole('navigation', {name: 'Glavna navigacija'}).getByRole('button', {name: 'Projekti', exact: true})`; dejanje na
projektu odpre `rowAction(page, 'Obnova kopalnice', 'Ponudba')` iz `e2e/layout.ts`. Poslano ponudbo da `mockApi(page, {quote: 'poslana'})`
(vzorec: `e2e/material-needs.spec.ts`).

Windows (PowerShell): okoljske spremenljivke nastaviš z `$env:PYTHONPATH='.'` in
`$env:TEST_DATABASE_URL='postgresql://postgres:postgres@127.0.0.1:54322/postgres'`, Python je `.venv\Scripts\python`.

## Pasti, ki so se že zgodile

- **Datumi v testih potečejo.** Ne piši fiksnih datumov za »prihodnost« (npr. `velja_do`); izračunaj jih relativno
  (`defaultValidity()` iz `features/quotes/validity.ts`).
- **`jest-dom` ni nameščen.** Namesto `toHaveTextContent` uporabi `expect(el.textContent).toContain(...)`.
- **Nova komponenta na skupni strani** (npr. `WorkspacePage`) prejme od obstoječih testov lažni API, ki za neznane poti
  vrne `[]`. Komponenta mora nepričakovan odgovor prikazati kot napako, ne pa podreti strani. Po spremembi skupne strani
  vedno poženi **celoten** nabor in dodaj novo pot še v `e2e/fixtures.ts`.
- Testi `*_database.py` tečejo samo z lokalnim Supabase. Brez globalne namestitve: `npx supabase@latest start`,
  `npx supabase@latest db reset`, nato `TEST_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres`.
  Če to ni mogoče, jasno povej, da niso tekli.
- **Testi z bazo pričakujejo prazno lokalno bazo** (npr. »ni drugih ponudb«). Če si v lokalni Supabase ročno zapisal
  podatke (demo, preizkus MCP), pred `*_database.py` poženi `npx supabase@latest db reset`, sicer pade ~40 testov.
- **Kodiranje na Windows:** datoteke (npr. migracije) beri z `read_text(encoding='utf-8')`, sicer se `m²` pokvari.
- **E2E na dveh širinah:** isti element ima lahko na telefonu drugačen videz (npr. panel `sheet-in` namesto `drawer-in`);
  pričakovanje veži na `info.project.name`.

## Ne počni

- Ne briši ali oslabi obstoječih testov, da bi nov test uspel. Če je obstoječi test napačen, vprašaj uporabnika.
- Ne uporabljaj `skip`/`only` v oddani kodi.
