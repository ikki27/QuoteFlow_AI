# Pregled skladnosti: PR #10 US-14 pregled poslovanja

Preizkus skilla `.claude/skills/pregled-skladnosti` na spremembah združenega PR #10 (`git diff 973d42b^1 973d42b`, 24 datotek).

**Zgodbe/funkcionalnosti:** US-14, F14 · **Specifikacija:** `docs/specs/001-pregled-poslovanja/` · **ADR:** 0002, 0004, 0008, 0011
**Ocena:** skladno (brez odstopanj od specifikacije; ena opomba o obsegu PR)

## Odstopanja

| # | Mesto v kodi | Zahteva / ADR | Opis | Predlagani popravek |
|---|---|---|---|---|
| – | – | – | Odstopanj od sprejemnih kriterijev ali ADR-jev ni bilo najdenih. | – |

## Ni mogoče presoditi

- `.claude/settings.json`, `.claude/hooks/lint-changed.mjs`, `.mcp.json`, `AGENTS.md`, `.claude/skills/pisanje-testov/SKILL.md`:
  spremembe konfiguracije agenta niso del specifikacije 001 in jih ne pokriva noben ADR. Skladnosti ni mogoče presoditi.
  Predlog: take spremembe oddajati v ločenem PR (`ci/…` ali `docs/…`) oziroma odločitev o senzorjih in omejitvah agenta zapisati v ADR.
- `backend/tests/test_katalog_v3_migracija_database.py` (branje migracij z `encoding='utf-8'`): popravek izven obsega zgodbe,
  zabeležen v `tasks.md`; vedenje aplikacije se ne spremeni.

## Pokrite zahteve

- Spec 1 / US-14 kriterij 1 (sedem faz, manjkajoča = 0): `backend/app/routers/pregled.py:46` (`FAZE`, `counts.get(f, 0)`) –
  `test_pregled_vrne_vseh_sedem_faz_v_vrstnem_redu_in_manjkajoce_z_nic`.
- Spec 2 in 3 / US-14 kriterij 2 (samo izdani računi; plačani + neplačani = izdani): SQL `r.stanje_dokumenta='izdan'`,
  `neplacani = izdani - placani` – `test_placani_in_neplacani_sta_skupaj_enaka_izdanim`,
  `test_osnutek_racuna_ni_vkljucen_izdan_in_placan_pa_sta_iz_posnetka_ponudbe` (z bazo).
- Spec 4 (znesek iz posnetka `postavka_ponudbe`, ADR-0011): join na `quoteflow.postavka_ponudbe` –
  `test_poizvedba_je_omejena_na_podjetje_in_samo_izdane_racune_iz_posnetka`.
- Spec 5 / US-14 kriterij 3 (samo lastno podjetje, 403 brez vloge mojstra, ADR-0004): `Depends(company_member('mojster'))`,
  `where p.podjetje_id=%s` – `test_delavec_stranka_in_mojster_drugega_podjetja_dobijo_403`,
  `test_drugo_podjetje_ne_vidi_racunov_in_tuj_pregled_je_403` (z bazo).
- Spec 6 (samo branje, ADR-0002): ena poizvedba SELECT, brez `quoteflow_private` – `test_pregled_samo_bere_in_ne_klice_funkcij_za_pisanje`,
  `test_pregled_nima_poti_za_pisanje`.
- Spec 7 (brez podatkov same ničle): `row['izdani'] or Decimal(0)` – `test_podjetje_brez_projektov_in_racunov_ima_same_nicle`.
- ADR-0008 (organizacija frontenda): `frontend/src/features/business/{api.ts,types.ts,components/}`, klic prek `services/api.ts`,
  zneski pridejo z backenda (frontend jih le prikaže) – `frontend/src/tests/business-overview.test.tsx`, `e2e/business-overview.spec.ts`.
- Izven obsega (brez trajanja faz, brez migracije): PR ne dodaja migracije in ne prikazuje trajanja faz.
