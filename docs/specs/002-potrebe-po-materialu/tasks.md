# 002 — Naloge

- [x] 1. Test backend: `backend/tests/test_potrebe.py` (pade, ker poti ni: 13 od 14 testov z 404)
- [x] 2. Implementacija backend: `routers/potrebe.py` in registracija v `main.py` (14/14)
- [x] 3. Test frontend: `frontend/src/tests/material-needs.test.tsx` (pade, ker komponente ni)
- [x] 4. Implementacija frontend: `MaterialNeeds.tsx`, `api.ts`, `types.ts`, prikaz v `QuoteEditor.tsx` (9/9)
- [x] 5. Lint in vsi testi uspejo (backend 2058 z lokalno bazo, 4 preskočeni živi testi oddaljene baze; frontend 256; gradnja)
- [x] 6. Preverjanje v brskalniku (namizno in mobilno): `e2e/material-needs.spec.ts`, posnetka v `test-results/screens/us-15-potrebe-*.png`;
  `acceptance.spec.ts` in `business-overview.spec.ts` ob tem uspeta (106/106)
- [x] 7. Test na lokalnem Supabase: `backend/tests/test_potrebe_database.py` (20 m² × 3 kg = 60 kg, 45 kg na dveh lokacijah → 15 kg
  primanjkljaja; dve postavki se seštejeta; sprememba sestave po pošiljanju ne spremeni potreb; zaloga ostane enaka;
  osnutek 409, tuja ponudba 404, drug mojster, delavec, stranka in zunanji uporabnik 403)
- [x] 8. Posodobljena dokumentacija (README, stanje specifikacije)

Opomba: kriterij 4 (različna enota) je pokrit samo s testom brez baze, ker baza spremembe enote uporabljenega materiala ne dovoli;
obravnava ostaja kot varovalka.
