import { expect, test } from '@playwright/test';
import { mockApi, signIn } from './fixtures';

// US-14: mojster na začetni strani vidi projekte po fazah in vsote računov (namizno in mobilno).
test('pregled poslovanja na začetni strani mojstra', async ({ page }, info) => {
 await mockApi(page); await signIn(page); await page.goto('/');
 const panel = page.locator('section.business-overview');
 await expect(panel.getByRole('heading', { name: 'Pregled poslovanja' })).toBeVisible();
 await expect(panel.getByRole('list', { name: 'Projekti po fazah' }).getByRole('listitem')).toHaveCount(7);
 await expect(panel).toContainText('Neplačani');
 await expect(panel).toContainText(/1\.220,00\s?€/);
 const box = await panel.boundingBox(), width = page.viewportSize()!.width;
 expect(box!.x + box!.width).toBeLessThanOrEqual(width);
 await page.screenshot({ path: `test-results/screens/us-14-pregled-${info.project.name}.png`, fullPage: true });
});
