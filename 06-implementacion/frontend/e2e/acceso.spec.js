import { test, expect } from '@playwright/test';

test('administrador inicia sesión, consulta y exporta, y cierra sesión', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Ingresa al panel' })).toBeVisible();

  await page.getByLabel('Usuario').fill(process.env.TEST_ADMIN_USER || 'admin');
  await page.getByLabel('Contraseña').fill(process.env.TEST_ADMIN_PASSWORD || '');
  await page.getByRole('button', { name: 'Iniciar sesión' }).click();

  await expect(page.getByRole('heading', { name: 'Vigilancia geoespacial' })).toBeVisible();
  await expect(page.getByRole('group', { name: 'Estado de fuentes externas' })).toBeVisible();

  await page.getByRole('link', { name: 'Observaciones' }).click();
  await expect(page.getByRole('heading', { name: 'Observaciones' })).toBeVisible();
  const descarga = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Exportar CSV para Excel' }).click();
  expect((await descarga).suggestedFilename()).toMatch(/\.csv$/i);

  await page.getByRole('button', { name: 'Cerrar sesión' }).click();
  await expect(page.getByRole('heading', { name: 'Ingresa al panel' })).toBeVisible();
});
