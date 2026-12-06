import { expect, test, type Page } from '@playwright/test';
import { mockApi, signIn } from './fixtures';
import { rowAction } from './layout';

const phone = (page: Page) => page.viewportSize()!.width < 800;

// US-15: mojster pod poslano ponudbo vidi potrebe po materialu in primanjkljaj (namizno in mobilno).
test('potrebe po materialu pod poslano ponudbo', async ({ page }, info) => {
 await mockApi(page, { quote: 'poslana' }); await signIn(page); await page.goto('/');
 await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
 if (phone(page)) await page.getByRole('button', { name: 'Meni' }).click();
 await page.getByRole('navigation', { name: 'Glavna navigacija' }).getByRole('button', { name: 'Projekti', exact: true }).click();
 await rowAction(page, 'Obnova kopalnice', 'Ponudba');
 const panel = page.locator('section.material-needs');
 await expect(panel.getByRole('heading', { name: 'Potrebe po materialu' })).toBeVisible();
 await expect(panel.getByRole('row', { name: /Lepilo za ploščice/ })).toContainText(/Manjka 4\s?kg/);
 await expect(panel.getByRole('row', { name: /Fugirna masa/ })).toContainText('Dovolj');
 await expect(panel).toContainText('Primanjkljaj pri 1 od 2 materialov.');
 await panel.scrollIntoViewIfNeeded();
 const box = await panel.boundingBox(), width = page.viewportSize()!.width;
 expect(box!.x + box!.width).toBeLessThanOrEqual(width);
 await page.screenshot({ path: `test-results/screens/us-15-potrebe-${info.project.name}.png`, fullPage: true });
});
