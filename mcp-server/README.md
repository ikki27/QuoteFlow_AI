# QuoteFlow MCP strežnik

MCP strežnik, prek katerega kodirni agent (npr. Claude Code) **uporablja** aplikacijo QuoteFlow AI: najde projekte in
ponudbe, preveri potrebe po materialu (US-15) in evidentira zalogo. Zgrajen je z uradnim Python SDK
[`mcp`](https://github.com/modelcontextprotocol/python-sdk) in kliče **obstoječi backend API** (`/api/...`); pravice,
izolacija podjetij in izračuni ostanejo na backendu.

```
quoteflow_mcp/server.py                 orodja in vir
quoteflow_mcp/client.py                 prijava agentnega računa in klici API
quoteflow_mcp/resources/podatkovni-model.md
tests/test_server.py                    testi (lažni backend, uradni mcp.Client)
```

## Poverilnice: ločen račun za agenta

Strežnik se prijavi kot **ločen uporabnik** prek obstoječe prijave (Supabase Auth, e-pošta in geslo), tako kot spletna
aplikacija. Naslov Supabase in javni ključ prebere z obstoječe točke `GET /api/config`.

| Spremenljivka | Pomen |
|---|---|
| `QUOTEFLOW_API_URL` | Backend API, npr. `http://localhost:8000/api` (zunaj localhost samo https). |
| `QUOTEFLOW_AGENT_EMAIL` | E-pošta agentnega računa. |
| `QUOTEFLOW_AGENT_PASSWORD` | Geslo agentnega računa. |

Vrednosti nastavite v okolju ali v `mcp-server/.env` (kopija `.env.example`; datoteka je v `.gitignore` in ne sme v
repozitorij). Račun za agenta: registracija v aplikaciji, nato mu skrbnik v **Podjetja in pravice** dodeli vlogo
`mojster` pri podjetju.

## Zagon

Iz `mcp-server/` (Python 3.11+):

```sh
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt        # Windows: .venv\Scripts\pip
cp .env.example .env                                  # vpišite poverilnice
.venv/bin/python -m pytest -q                         # testi
.venv/bin/python -m quoteflow_mcp                     # strežnik na stdio (običajno ga zažene agent)
```

Strežnik je v [`.mcp.json`](../.mcp.json) v korenu repozitorija kot `quoteflow`. Privzeta pot do Pythona velja za Windows;
na macOS/Linux nastavite `QUOTEFLOW_MCP_PYTHON=mcp-server/.venv/bin/python`. Claude Code zaženite v korenu repozitorija
in strežnik odobrite (ob prvem zagonu ali z `/mcp`).

## Orodja

| Orodje | Vrsta | Klic API | Opis |
|---|---|---|---|
| `moja_podjetja` | branje | `GET /me` | Podjetja, kjer ima agent vlogo (prvi korak: `podjetje_id`). |
| `seznam_projektov` | branje | `GET /podjetja/{id}/projekti` | Projekti podjetja, neobvezen filter `faza`. |
| `ponudbe_projekta` | branje | `GET …/projekti/{id}/ponudbe` | Različice ponudbe s stanjem in vsotami. |
| `potrebe_po_materialu` | branje | `GET …/ponudbe/{id}/potrebe-materiala` | Potrebe, zaloga in primanjkljaj poslane ponudbe. |
| `nastavi_zalogo` | **pisanje** | `PUT …/materiali/{id}/zaloga` | Nastavi skupno količino materiala na lokaciji. |

Vsako orodje ima opis in shemo argumentov. **Validacija** se izvede pred klicem API: ID so UUID, `faza` je ena od
sedmih faz, `lokacija` ima 1–200 znakov in ni prazna, `kolicina` je ≥ 0 z največ 4 decimalkami. Neveljaven klic vrne
napako brez zahtevka na backend. Napake backenda pridejo do agenta s statusom in sporočilom (npr. `403: …`, `409: …`);
ob poteku seje (401) se strežnik enkrat ponovno prijavi.

## Vir

`quoteflow://podatkovni-model` (Markdown): entitete, faze projekta, izračuni (formula A, potrebe po materialu) in meje
agenta (česa ne sme, npr. pošiljati ponudb ali izdajati računov).

## Primer uporabe z agentom

Poziv v Claude Code (backend teče, poverilnice v `mcp-server/.env`):

> Za podjetje, kjer si mojster: ali imamo dovolj materiala za poslano ponudbo projekta 'Obnova kopalnice'? Če kakšnega
> materiala manjka, evidentiraj dobavo manjkajoče količine na lokacijo 'Kombi' in nato preveri, da primanjkljaja ni več.

Dejanska seja (2026-12-06, lokalni backend in lokalni Supabase, agentni račun z vlogo mojster), 6 klicev orodij:

| # | Klic | Rezultat |
|---|---|---|
| 1 | `moja_podjetja()` | Mojster Novak d.o.o., vloga `mojster` |
| 2 | `seznam_projektov(podjetje_id)` | Obnova kopalnice (`ponudba`), Nov estrih (`pregled`) |
| 3 | `ponudbe_projekta(podjetje_id, projekt_id)` | P-2026-001, poslana, 658,80 € |
| 4 | `potrebe_po_materialu(…)` | Lepilo: potrebno 60 kg, na zalogi 45 kg, **primanjkljaj 15 kg**; fugirna masa: dovolj |
| 5 | `nastavi_zalogo(…, lokacija="Kombi", kolicina=30)` | Kombi 30 kg, Skladišče Maribor 30 kg |
| 6 | `potrebe_po_materialu(…)` | Primanjkljaj `0.0000` |

Agent je pred pisanjem napovedal spremembo (»na lokaciji Kombi bom zalogo lepila nastavila s 15 kg na 30 kg«) in na
koncu povzel stanje pred in po dobavi.

Opomba za lokalni preizkus: backend zahteva TLS do baze, ki ga lokalni Supabase privzeto nima. Po preizkusu poženite
`npx supabase@latest db reset`, ker testi `backend/tests/*_database.py` pričakujejo prazno bazo.
