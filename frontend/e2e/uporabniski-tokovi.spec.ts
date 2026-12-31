import { expect, test, type Page } from '@playwright/test';
import { mockFlow, signIn } from './fixtures';
import { rowAction } from './layout';

// Pet glavnih uporabniških tokov (naloga CI/CD: E2E). Vsak tok izvede več povezanih korakov, nato stran osveži
// in preveri, da je rezultat še vedno viden. API in Supabase Auth sta nadomeščena s stanjem v mockFlow (fixtures.ts).
const PROJEKT = 'Prenova kuhinje';
const phone = (page: Page) => page.viewportSize()!.width < 800;

async function odpri(page: Page, zaslon: 'Projekti' | 'Moji projekti') {
 await page.goto('/');
 await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
 if (phone(page)) await page.getByRole('button', { name: 'Meni' }).click();
 await page.getByRole('navigation', { name: 'Glavna navigacija' }).getByRole('button', { name: zaslon, exact: true }).click();
 await expect(page.getByRole('heading', { level: 1, name: zaslon })).toBeVisible();
 await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
}
const projektObstaja = { created: true, faza: 'pregled' };
// Testni podatki imajo ponudbo z veljavnostjo do 6. 12. 2026; ura brskalnika je zato fiksna, da ponudba ne poteče.
test.beforeEach(async ({ page }) => { await page.clock.setFixedTime(new Date('2026-11-05T09:00:00+01:00')); });

test('mojster ustvari projekt in ga po osvežitvi najde med projekti', async ({ page }) => {
 await mockFlow(page); await signIn(page);
 await odpri(page, 'Projekti');
 await page.getByLabel('E-pošta stranke').fill('janez@example.test'); await page.getByLabel('Naziv').fill(PROJEKT);
 await page.getByLabel('Lokacija izvedbe').fill('Maribor, Glavni trg 1'); await page.getByLabel('Opis').fill('Beljenje po prenovi');
 await page.getByRole('button', { name: 'Ustvari projekt' }).click();
 await expect(page.getByRole('status').filter({ hasText: 'Projekt je ustvarjen.' })).toBeVisible();

 await page.reload(); await odpri(page, 'Projekti');
 await expect(page.getByRole('button', { name: `Več dejanj ${PROJEKT}` })).toBeVisible();
});

test('mojster doda postavko z izmero in po osvežitvi vidi izračunano vsoto', async ({ page }) => {
 await mockFlow(page, projektObstaja); await signIn(page);
 await odpri(page, 'Projekti');
 await rowAction(page, PROJEKT, 'Postavke');
 await page.getByRole('button', { name: 'Nova postavka' }).click();
 const dialog = page.getByRole('dialog');
 for (const [label, value] of [['Naziv', 'Beljenje sten'], ['Opis', 'Dve plasti'], ['Cena na enoto', '125'], ['Popust (%)', '0'], ['Stopnja DDV (%)', '22']]) await dialog.getByLabel(label).fill(value);
 await dialog.getByLabel('Vrsta dela').selectOption({ label: 'Beljenje' }); await dialog.getByLabel('Enota').selectOption({ label: 'm²' });
 await dialog.getByRole('button', { name: 'Shrani postavko' }).click();
 await expect(page.getByRole('dialog')).toHaveCount(0);
 await page.getByRole('button', { name: 'Izmere Beljenje sten' }).click();
 await page.getByRole('dialog').getByLabel('Dolžina').fill('4'); await page.getByRole('dialog').getByLabel('Višina').fill('2');
 await page.getByRole('dialog').getByRole('button', { name: 'Dodaj izmero' }).click();
 await page.keyboard.press('Escape');

 await page.reload(); await odpri(page, 'Projekti');
 await rowAction(page, PROJEKT, 'Postavke');
 await expect(page.getByRole('group', { name: 'Vsote postavk' })).toContainText(/1\.?220,00\s?€/);
});

test('mojster pošlje ponudbo stranki in je po osvežitvi ne more več urejati', async ({ page }) => {
 await mockFlow(page, { ...projektObstaja, item: true, lines: true, quote: 'osnutek' }); await signIn(page);
 await odpri(page, 'Projekti');
 await rowAction(page, PROJEKT, 'Ponudba');
 await expect(page.getByRole('group', { name: 'Vsote ponudbe' })).toContainText(/1\.?220,00\s?€/);
 await page.getByRole('button', { name: 'Pošlji stranki' }).click();
 await page.getByRole('button', { name: 'Potrdi pošiljanje' }).click();
 await expect(page.getByRole('button', { name: 'Pripravi novo različico' })).toBeVisible();

 await page.reload(); await odpri(page, 'Projekti');
 await rowAction(page, PROJEKT, 'Ponudba');
 await expect(page.getByRole('heading', { name: /P-2026-002/ })).toBeVisible();
 await expect(page.getByRole('button', { name: 'Pošlji stranki' })).toHaveCount(0);
 await expect(page.getByRole('button', { name: 'Pripravi novo različico' })).toBeVisible();
});

test('stranka sprejme poslano ponudbo in jo po osvežitvi vidi kot sprejeto', async ({ page }) => {
 await mockFlow(page, { created: true, faza: 'ponudba', item: true, lines: true, quote: 'poslana' }); await signIn(page);
 await odpri(page, 'Moji projekti');
 await page.getByRole('button', { name: `Ponudba ${PROJEKT}` }).click();
 await expect(page.getByRole('group', { name: 'Vsote ponudbe' })).toContainText(/1\.?220,00\s?€/);
 await page.getByRole('button', { name: 'Sprejmi ponudbo' }).click();
 await page.getByRole('button', { name: 'Potrdi sprejem' }).click();
 await expect(page.getByText('Sprejeta').first()).toBeVisible();

 await page.reload(); await odpri(page, 'Moji projekti');
 await page.getByRole('button', { name: `Ponudba ${PROJEKT}` }).click();
 await expect(page.getByText('Sprejeta').first()).toBeVisible();
 await expect(page.getByRole('button', { name: 'Sprejmi ponudbo' })).toHaveCount(0);
});

test('mojster izvede delo, izda račun in evidentira plačilo; stranka po osvežitvi vidi plačan račun', async ({ page }) => {
 await mockFlow(page, { created: true, faza: 'termin', item: true, lines: true, quote: 'sprejeta' }); await signIn(page);
 await odpri(page, 'Projekti');
 await rowAction(page, PROJEKT, 'Izvedba');
 await page.getByLabel('Začetek termina').fill('2026-11-10T08:00'); await page.getByLabel('Konec termina').fill('2026-11-11T16:00');
 await page.getByRole('button', { name: 'Potrdi termin' }).click();
 await page.getByRole('button', { name: 'Zaključi izvedbo' }).click();
 await expect(page.getByText(/Izvedba je zaključena/).first()).toBeVisible();
 await page.getByRole('button', { name: 'Nazaj na projekte' }).click();
 await rowAction(page, PROJEKT, 'Račun');
 await page.getByRole('button', { name: 'Izdaj račun' }).click();
 await page.getByRole('button', { name: 'Potrdi izdajo' }).click();
 await expect(page.getByRole('heading', { name: /R-2026-001/ })).toBeVisible();
 await page.getByRole('button', { name: 'Evidentiraj plačilo' }).click();
 await expect(page.getByText('Plačan').first()).toBeVisible();

 await page.reload(); await odpri(page, 'Moji projekti');
 await page.getByRole('button', { name: `Račun ${PROJEKT}` }).click();
 await expect(page.getByRole('heading', { name: /R-2026-001/ })).toBeVisible();
 await expect(page.getByText('Plačan').first()).toBeVisible();
 await expect(page.getByRole('group', { name: 'Vsote računa' })).toContainText(/1\.?220,00\s?€/);
});

test('ZAČASNO: namerno neuspešen test za preizkus videa in komentarja', async ({ page }) => {
 await mockFlow(page, projektObstaja); await signIn(page);
 await odpri(page, 'Projekti');
 await expect(page.getByText('Tega besedila ni na strani')).toBeVisible();
});
