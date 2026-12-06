---
name: nova-specifikacija
description: Uporabi na začetku razvoja nove funkcionalnosti ali uporabniške zgodbe, preden pišeš kodo. Ustvari docs/specs/NNN-<ime>/ s spec.md (kaj in zakaj), plan.md (kako) in tasks.md (koraki s testi).
---

# Nova specifikacija funkcionalnosti

Specifikacije so v `docs/specs/NNN-<ime>/`, številčene zaporedno od `001`. Ime je kratko, v kebab-case, brez šumnikov.

## Koraki

1. Preberi `docs/02` (ali je funkcionalnost v obsegu), ustrezno zgodbo v `docs/05`, `docs/03` in povezane ADR-je.
2. Ustvari mapo in tri datoteke po spodnjih predlogah.
3. `spec.md` pokaži uporabniku in počakaj na potrditev, preden začneš s `plan.md` in kodo.
4. Med delom odkljukaj naloge v `tasks.md`; ko je vse končano, v `spec.md` nastavi stanje na `izvedeno`.

## `spec.md` — kaj in zakaj

```markdown
# NNN — <Ime funkcionalnosti>

- **Zgodba / funkcionalnost:** US-xx, Fxx
- **Stanje:** osnutek | potrjeno | izvedeno

## Problem
Kdo ima kakšen problem in zakaj ga rešujemo.

## Obseg
- V obsegu: …
- Izven obsega: …

## Sprejemni kriteriji
1. Ko <vloga> <dejanje>, <pričakovan izid>.
2. …

## Odprta vprašanja
```

## `plan.md` — kako

```markdown
# NNN — Načrt

## Spremembe
| Del | Datoteka | Sprememba |
|---|---|---|
| Baza | supabase/migrations/… | (samo če je potrebno, s potrditvijo) |
| Backend | backend/app/routers/… | … |
| Frontend | frontend/src/features/… | … |

## Varnost in pravila
Kdo sme kaj; izolacija podjetij; kaj preverja backend.

## Testi
Kateri testi pokrijejo katere sprejemne kriterije.
```

## `tasks.md` — koraki

```markdown
# NNN — Naloge

- [ ] 1. Test: … (pade)
- [ ] 2. Implementacija: …
- [ ] 3. Lint in vsi testi uspejo
- [ ] 4. Preverjanje v brskalniku (namizno in mobilno), če gre za vmesnik
- [ ] 5. Posodobljena dokumentacija
```

Vsaka naloga je majhna (do ~1 ure) in se začne s testom (skill `pisanje-testov`). Za končne točke uporabi `nova-api-tocka`.
