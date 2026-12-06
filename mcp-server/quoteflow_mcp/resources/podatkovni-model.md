# QuoteFlow — podatkovni model (povzetek za agenta)

Vir resnice je `docs/03-podatkovni-model.md` in migracije v `supabase/migrations/`. Ta povzetek opisuje samo tisto,
kar agent potrebuje za uporabo orodij MCP. Vsi ID so UUID, denar in količine so decimalni nizi (npr. `"45.0000"`), valuta EUR.

## Glavne entitete

| Entiteta | Pomen | Ključna polja |
|---|---|---|
| `podjetje` | Izvajalec (obrtnik). Vse poslovne poti so pod `/podjetja/{podjetje_id}/…`. | `id`, `naziv`, `lastnik_id` |
| `vloga_uporabnika` | Vloga uporabnika: `admin`, `stranka` (globalni), `mojster`, `delavec` (pri podjetju). | `podjetje_id`, `vloga`, `aktivna` |
| `projekt` | Delo za eno stranko pri enem podjetju. | `naziv`, `opis`, `lokacija_izvedbe`, `faza`, `termin_od/do` |
| `vrsta_dela` | Vrsta dela s ceno dela (urna postavka × ure × delavci) in materiali na enoto dela. | `naziv`, `cena_dela` |
| `material_vrste_dela` | Koliko materiala porabi ena enota dela (npr. 3 kg lepila na m²). | `material_id`, `kolicina_na_enoto` |
| `postavka_cenika` | Ponovno uporabna storitev z enoto (`m`, `m2`, `m3`, `kos`), ceno in DDV. | `vrsta_dela_id`, `cena_na_enoto`, `stopnja_ddv` |
| `material` / `vrsta_materiala` | Material podjetja (šifra, naziv, enota, cena). | `sifra`, `enota`, `aktiven` |
| `zaloga` | Količina materiala na lokaciji; isti material je lahko na več lokacijah. | `(material_id, lokacija)`, `kolicina` |
| `postavka_projekta` + `izmera` | Žive postavke projekta z izmerami; urejajo se do pošiljanja ponudbe. | `izmera_skupaj`, `kolicina`, `neto`, `koncna_cena` |
| `ponudba` | Različica ponudbe projekta: `osnutek → poslana → sprejeta / zavrnjena`. | `stevilka`, `razlicica`, `stanje`, `velja_do` |
| `postavka_ponudbe`, `izmera_ponudbe`, `material_ponudbe`, `delo_ponudbe` | Nespremenljiv posnetek ob pošiljanju ponudbe. | kopije cen, izmer in materialov |
| `racun` | Račun sprejete ponudbe: `osnutek → izdan`; plačan, ko ima `placano_ob`. | `stevilka`, `stanje_dokumenta`, `placano_ob` |

## Izračuni (deterministični, v bazi)

- Postavka (formula A): `neto = round((izmera_skupaj × kolicina × cena_na_enoto + urna_postavka × stevilo_ur × stevilo_delavcev) × (1 − popust), 2)`,
  `ddv = round(neto × stopnja_ddv, 2)`, `koncna_cena = neto + ddv`. Vsote dokumenta so vsote zaokroženih vrstic.
- Potreba po materialu (US-15): `kolicina_na_enoto × izmera_skupaj × kolicina` po postavki posnetka, seštevek istega materiala;
  `primanjkljaj = max(potrebno − zaloga na vseh lokacijah, 0)`. Različnih enot sistem ne primerja (`primerljivo = false`).

Agent teh vrednosti ne računa sam: vedno jih prebere z orodjem in jih navede, kot jih vrne strežnik.

## Faze projekta

`pregled → [ogled] → ponudba → termin → izvedba → obracun → zakljucen`. Prva poslana ponudba uvede `ponudba`, sprejem
`termin`, vnos termina `izvedba`, izdan račun `obracun`, celotno plačilo `zakljucen`. Ročnega preskoka faz ni.

## Meje agenta

- Agent je ločen uporabniški račun z vlogo `mojster` pri podjetju; tuj ID vrne 403 ali 404, nikoli podatkov.
- Agent sme brati projekte, ponudbe in potrebe po materialu ter nastaviti zalogo. Ne pošilja ponudb, ne izdaja računov
  in ne spreminja faz (za to ni orodij).
- `nastavi_zalogo` zapiše **skupno** količino na lokaciji (ne prišteje); za dobavo najprej preberi trenutno količino.
- Napake vrnejo status in sporočilo strežnika, npr. `409: Potrebe po materialu so na voljo po pošiljanju ponudbe.`
