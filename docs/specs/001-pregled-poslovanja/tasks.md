# 001 — Naloge

- [x] 1. Test backend: `backend/tests/test_pregled.py` (pade, ker poti ni: 6 od 7 testov z 404)
- [x] 2. Implementacija backend: `routers/pregled.py` in registracija v `main.py` (7/7; SQL preverjen tudi na začasni bazi PostgreSQL)
- [x] 3. Test frontend: `frontend/src/tests/business-overview.test.tsx` (pade, ker komponente ni)
- [x] 4. Implementacija frontend: `features/business/` in prikaz v `WorkspacePage.tsx`
- [x] 4a. Popravek: nepričakovan odgovor API je podrl začetno stran (11 obstoječih testov); nov test in obravnava kot napaka pregleda
- [x] 5. Lint in vsi testi uspejo (backend 1439, frontend 247)
- [x] 6. Preverjanje v brskalniku (namizno in mobilno): `e2e/business-overview.spec.ts`, posnetka v `test-results/screens/us-14-pregled-*.png`
- [x] 7. Posodobljena dokumentacija (README, stanje specifikacije)
- [x] 8. Test na lokalnem Supabase: `backend/tests/test_pregled_database.py` (faze, osnutek ni vključen, izdan in plačan
  račun iz posnetka ponudbe, izolacija podjetij, 403 za drugega mojstra, delavca, stranko in zunanjega uporabnika)

Ob tem popravljeno: `test_katalog_v3_migracija_database.py` je na Windows bral migracije v napačnem kodiranju (`m²`),
e2e `kontrolni test` je na telefonu pričakoval napačno animacijo (`drawer-in` namesto `sheet-in`).
