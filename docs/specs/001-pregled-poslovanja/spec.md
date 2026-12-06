# 001 — Pregled poslovanja

- **Zgodba / funkcionalnost:** US-14, F14 ([docs/05](../../05-uporabniske-zgodbe.md#us-14--pregled-poslovanja))
- **Stanje:** izvedeno (spec in načrt potrdil uporabnik 2026-12-06)

## Problem

Mojster mora za stanje svojega podjetja odpreti vsak projekt posebej. Ne vidi, koliko projektov je v kateri fazi in
koliko denarja iz izdanih računov je že plačanega oziroma še odprtega. Pregled na enem mestu mu to pokaže takoj po izbiri podjetja.

## Obseg

- V obsegu:
  - število projektov izbranega podjetja za vsako od sedmih faz (`pregled`, `ogled`, `ponudba`, `termin`, `izvedba`, `obracun`, `zakljucen`),
  - vsota izdanih, plačanih in neplačanih računov podjetja (z DDV),
  - prikaz pregleda na začetni strani delovnega prostora mojstra.
- Izven obsega:
  - trajanje faz in zgodovina prehodov (podatkov o prehodih ni),
  - filtri po obdobju, grafi, izvoz,
  - pregled za delavca, stranko ali administratorja,
  - sprememba podatkovnega modela ali nova migracija.

## Sprejemni kriteriji

1. Ko mojster odpre pregled podjetja, vidi število projektov za vsako od sedmih faz; faza brez projektov ima vrednost 0.
2. Vsote računov upoštevajo samo račune s stanjem `izdan`; osnutki niso vključeni.
3. Račun je plačan, če ima `placano_ob`; vsota plačanih in neplačanih je vedno enaka vsoti izdanih.
4. Znesek računa je vsota `koncna_cena` posnetka sprejete ponudbe (`postavka_ponudbe`), ne trenutnega cenika ali postavk projekta.
5. Pregled vsebuje samo projekte in račune izbranega podjetja; uporabnik brez aktivne vloge mojstra pri tem podjetju dobi 403.
6. Pregled samo bere podatke; ne kliče nobene funkcije `quoteflow_private`, ki piše.
7. Brez projektov in računov pregled prikaže same ničle, ne napake.

## Odprta vprašanja

- ~~Ali naj pregled vidi tudi delavec podjetja?~~ Odločeno: samo mojster; delavec dobi 403.
