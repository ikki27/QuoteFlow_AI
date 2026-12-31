# QuoteFlow AI — navodila za agente

Večpodjetniška spletna aplikacija za projekte, cenik, materiale, ponudbe in račune.
Sklad: React + TypeScript + Vite (frontend), Python 3.13 + FastAPI (backend), Supabase PostgreSQL in Supabase Auth.
Jezik dokumentacije, commitov, PR-jev in testnih imen je slovenščina.

## Ukazi

Vsi ukazi se izvajajo iz korena repozitorija, razen kjer je navedeno drugače.

| Namen | Backend (`backend/`) | Frontend (`frontend/`) |
|---|---|---|
| Namestitev | `python -m venv .venv` in `.venv/bin/pip install -r requirements.txt` (Windows: `.venv\Scripts\pip`) | `npm ci` |
| Zagon | `.venv/bin/python -m uvicorn app.main:app --port 8000` | `npm run dev` (http://localhost:5173, `/api` gre na :8000) |
| Lint | `ruff check .` | `npm run lint` |
| Testi | `PYTHONPATH=. python -m pytest -q` | `npm test` |
| Pokritost | `PYTHONPATH=. python -m pytest -q --cov=app` | `npm run test:coverage` |
| Gradnja | `python -m compileall -q app` | `npm run build` |
| E2E | — | `npm run test:e2e` (Playwright) |

- Windows (PowerShell): `$env:PYTHONPATH='.'; .venv\Scripts\python -m pytest -q`; spremenljivke nastavljaš z `$env:IME='…'`.
  Datotek z UTF-8 ne prepisuj z `Get-Content`/`Set-Content` (pokvari šumnike, doda BOM); uporabi orodja za urejanje.
- MCP strežnik (`mcp-server/`): `python -m venv .venv`, `.venv/bin/pip install -r requirements-dev.txt`, testi
  `.venv/bin/python -m pytest -q`, lint `.venv/bin/ruff check .`; podrobnosti v `mcp-server/README.md`.
- Celotna aplikacija z Dockerjem: `cp .env.example .env` (če `.env` ne obstaja), nato `docker compose up --build -d`.
- Lokalna baza: `npx supabase@latest start` in `npx supabase@latest db reset` (uporabi vse migracije; potreben Docker).
  Testi `*_database.py` se zaženejo samo z
  `TEST_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres`; sicer so preskočeni.
- CI (`.github/workflows/ci-cd.yml`) poganja iste ukaze: `lint`, `test`, `build`, ob pushu na `main` še `deploy`.
  Ob PR v `main` še `e2e` (`e2e/uporabniski-tokovi.spec.ts`, video neuspelega testa kot artefakt in komentar) in `megalinter`
  (`.mega-linter.yml`: Ruff, ESLint, jscpd, Semgrep z `.semgrep/agent-bliznjice.yml`, Trivy; samo spremenjene datoteke).
  `.github/workflows/agent-scan.yml` (Snyk Agent Scan, secret `SNYK_TOKEN`) teče samo ob spremembi skillov ali `.mcp.json`.

## Struktura projekta

```
backend/app/            FastAPI: main.py (aplikacija), routers/ (končne točke po domenah),
                        access.py (preverjanje vloge v podjetju), auth.py, database.py, errors.py, pricing.py
backend/app/models/     skupni Pydantic tipi (common.py: Input, Plain)
backend/tests/          pytest; v3_support.py ima Fake bazo in pomočnike (api, call, reached, untouched)
frontend/src/app/       sestava aplikacije, Router, globalni slogi
frontend/src/pages/     strani, ki sestavljajo funkcionalnosti
frontend/src/features/  ena mapa na domeno: api.ts, types.ts, components/, hooks/
frontend/src/components/, utils/, lib/, services/   skupni gradniki, pomožne funkcije, Supabase, HTTP-odjemalec
frontend/src/tests/     Vitest + Testing Library;  frontend/e2e/  Playwright
supabase/migrations/    edini vir sheme baze (SQL migracije)
mcp-server/             MCP strežnik (Python, uradni SDK mcp): agent prek njega uporablja aplikacijo (kliče backend API)
scripts/                priprava baze (configure_database.py) in prvi administrator (bootstrap_admin.py)
docs/                   zasnova, obseg, podatkovni model, arhitektura, zgodbe, wireframi, ADR, specifikacije
.claude/skills/         ponovljivi postopki za agente (glej spodaj)
```

## Dokumentacija: kje je in kdaj jo prebrati

| Dokument | Preberi, ko … |
|---|---|
| `docs/01`–`04` (zasnova, obseg, podatkovni model, arhitektura) | … pred vsako implementacijo. |
| `docs/02-funkcionalnosti-in-obseg.md` | … presojaš, ali je funkcionalnost v obsegu (F1–F7 MVP, F8–F22 pozneje, F23–F27 nadgradnje). |
| `docs/05-uporabniske-zgodbe.md` | … začneš delo na zgodbi (US-xx) in potrebuješ sprejemne kriterije. |
| `docs/06-wireframes.md`, `docs/wireframes/` | … spreminjaš uporabniški vmesnik. |
| `docs/adr/` | … sprejemaš ali spreminjaš arhitekturno odločitev; nove pišeš po `adr-template.md`. |
| `docs/specs/NNN-<ime>/` | … razvijaš novo funkcionalnost: `spec.md`, `plan.md`, `tasks.md`. |
| `docs/razvoj/` | … nadaljuješ delo na že izvedeni zgodbi (zgodovina in podrobnosti). |
| `docs/razvoj/frontend-arhitektura.md` | … dodajaš stran ali komponento. |

## Skills (`.claude/skills/`)

- `nova-api-tocka` — nova ali spremenjena končna točka FastAPI (s testi in po potrebi migracijo).
- `pisanje-testov` — testi po konvencijah projekta (pytest, Vitest), najprej test.
- `pisanje-adr` — nov zapis arhitekturne odločitve.
- `nova-specifikacija` — `spec.md`, `plan.md` in `tasks.md` za novo funkcionalnost.
- `pregled-skladnosti` — po združitvi PR primerja spremembe s specifikacijami in ADR-ji ter pripravi povzetek odstopanj
  (primer: `docs/razvoj/pregledi/pr-10-skladnost.md`).

## Konvencije kodiranja in poimenovanja

- Domenski pojmi so slovenski in se ujemajo z bazo: `projekt`, `ponudba`, `racun`, `postavka`, `vrsta_dela`, `velja_do`.
  Poti API so slovenske, v kebab-case in vezane na podjetje: `/api/podjetja/{company_id}/vrste-dela`.
- Backend: en router na domeno v `backend/app/routers/<domena>.py`, registriran v `app/main.py`. Vhodni modeli dedujejo `Input`
  (prepoveduje dodatna polja), zneski so `Decimal` z omejitvami `Field`. Dostop z `Depends(company_member('mojster'))`.
- Pisanje v bazo samo prek funkcij `quoteflow_private.*`; `authenticated` ima le branje z RLS. Brez ORM, SQL s parametri `%s`.
- Ruff: `line-length = 120`; kompakten zapis je dovoljen (glej `backend/pyproject.toml`).
- Frontend: komponente v PascalCase (`ItemForm.tsx`), ostale datoteke v camelCase; API-klici gredo prek `services/api.ts`.
  Poslovna pravila (cene, DDV, stanja) ostanejo na backendu; frontend le prikazuje in pošilja.
- Testi: backend `tests/test_<domena>.py`, z bazo `tests/test_<domena>_database.py`; frontend `src/tests/<domena>.test.tsx`.
  Imena testov so slovenski stavki, ki opišejo vedenje (`test_neveljavna_vrsta_dela_je_422_brez_klica_baze`).
- Migracije: `supabase/migrations/<YYYYMMDDHHMMSS>_<opis>.sql`, vsaka sprememba sheme v novi datoteki.
- Veje: `feat/…`, `fix/…`, `docs/…`, `ci/…`; v `main` samo prek pull requesta z zelenim CI.

## Poslovna pravila, ki jih ne smeš kršiti

- Primarni model je opisan v `docs/03` (22 tabel). Starega RFQ-modela ne vračaj.
- Cene, količine, popuste, DDV, stanja projektov in izolacijo podjetij preverjata backend in omejitve baze.
- Poslane ponudbe in izdani računi so nespremenljivi.
- Supabase Auth je vir identitete; vloge določajo poslovna članstva v bazi, ne `user_metadata`. Globalni vlogi sta
  admin in stranka; mojster in delavec veljata pri določenem podjetju. Stranka ne vidi osnutkov ali internih materialnih sestav.
- Vsak poslovni zahtevek preveri žeton, aktivno sejo v `auth.sessions` in trenutne vloge v bazi.
- Cenik opisuje storitve; material in zaloga po lokaciji sta ločena.
- AI pomoč (F16–F20) je načrtovana po MVP; README mora ločevati izvedene in načrtovane funkcije.

## Delovni postopek

1. Preberi ustrezno dokumentacijo (tabela zgoraj) in, če obstaja, specifikacijo v `docs/specs/`.
2. Najprej test: napiši test za želeno vedenje in preveri, da pred implementacijo pade.
3. Implementiraj najmanjšo spremembo, da test uspe.
4. **Pred oddajo spremembe obvezno poženi lint in teste** za backend in frontend (ukazi zgoraj). Če kateri pade,
   sprememba ni končana. Pri spremembah vmesnika aplikacijo zaženi in preveri videz na namizni in mobilni širini
   (`npx playwright test e2e/<ime>.spec.ts`, posnetki v `frontend/test-results/screens/`).
   Testov, ki niso tekli (npr. `*_database.py` brez lokalnega Supabase), ne prikazuj kot uspešnih.
5. Posodobi dokumentacijo (README, `docs/razvoj/` ali spec), če se je vedenje spremenilo.

## Brez izrecne potrditve uporabnika ne spreminjaj

- `supabase/migrations/` — obstoječih migracij nikoli ne urejaj; nova migracija samo po potrditvi.
- `.github/workflows/` — cevovod CI/CD in namestitev.
- `.env`, `.env.*`, `compose.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `supabase/config.toml`.
- `backend/pyproject.toml`, `frontend/eslint.config.js`, `frontend/package.json` (odvisnosti in pravila linta).
- `docs/adr/` — sprejetih ADR ne prepisuj; spremembo zapiši kot nov ADR, ki starega nadomesti.
- `scripts/` (skrbniški postopki nad produkcijsko bazo).

Prav tako brez novega izrecnega navodila ne izvajaj `git commit`, `git push`, združevanja PR-jev in ukazov, ki pišejo v
oddaljeno bazo Supabase (`vskltrufyfiysbntqgwi`, `pexllfgutqiormnabzxp`). Skrivnosti (`.env`, ključi) nikoli ne dodajaj v Git.

## Senzorji in varnostne omejitve (`.claude/settings.json`)

- **Hook po urejanju:** `.claude/hooks/lint-changed.mjs` se zažene po vsakem `Edit`/`Write`. Za `backend/**/*.py` požene
  `ruff check`, za `frontend/**/*.ts(x)` `eslint`. Ob napaki agent dobi izpis in mora napako popraviti. Hook ne nadomesti
  celotnega lint in testov pred oddajo. Uvoz in njegovo uporabo dodaj v istem urejanju, sicer hook javi neuporabljen uvoz.
- **Prepovedano (deny):** branje in urejanje `.env`, `.env.deploy`, `.env.local`, `*.pem`, `*.key`; ukazi `rm -rf`,
  `git push --force`/`-f`, `git reset --hard`, `git clean -fd`, `supabase db push`.
- **Vedno vpraša (ask):** `git commit`, `git push`, `gh pr merge` ter urejanje `supabase/migrations/` in `.github/workflows/`.
- Za vrednosti okolja uporabi `.env.example`. Osebne nastavitve (npr. odobritev MCP) sodijo v `.claude/settings.local.json`.

## Zunanji sistemi (MCP)

`.mcp.json` v korenu nastavi strežnike MCP:

- `supabase` — oddaljeni projekt »CI/CD project« (ref `vskltrufyfiysbntqgwi`), **samo branje** (`read_only=true`);
  za pregled sheme, podatkov in dnevnikov.
- `playwright` — brskalnik za preverjanje vmesnika in posnetke zaslona na lokalno zagnani aplikaciji.
- `quoteflow` — lasten strežnik iz `mcp-server/`: agent z ločenim računom (vloga mojster) bere podjetja, projekte, ponudbe
  in potrebe po materialu ter nastavi zalogo. Poverilnice so v okolju ali v
  `mcp-server/.env` (ni v Gitu). Uporabi ga za vprašanja o **podatkih** aplikacije; za spremembe **kode** ga ne potrebuješ.
  Pred pisalnim orodjem uporabniku povej, kaj boš spremenil. Novo orodje vedno kliče obstoječo pot API (nikoli baze
  neposredno) in dobi test v `mcp-server/tests/`.

Prijava v Supabase poteka ob prvi uporabi (OAuth prek `/mcp`); žetonov in gesel ne zapisuj v `.mcp.json`.
Ob prvem zagonu `claude` v projektu strežnika odobri (ali `/mcp`).
