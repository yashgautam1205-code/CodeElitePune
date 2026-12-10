import { test, expect } from '@playwright/test'

test('complete dashboard to brief review workflow', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Turn vague requests into clear briefs.' })).toBeVisible()

  await page.getByRole('button', { name: 'New Analysis' }).first().click()
  await page.getByRole('textbox', { name: 'Client project request' }).fill(
    'Create a five-page portfolio website for a photographer. Include a gallery and contact form. Deliver it by 30 January 2027.',
  )
  await page.getByRole('button', { name: 'Analyse Request' }).click()

  await expect(page.getByText('Project review')).toBeVisible()
  await expect(page.getByText('Source text')).toBeVisible()
  await expect(page.getByText('CONFIRMED REQUIREMENTS')).toBeVisible()

  await page.getByRole('tab', { name: 'Draft Brief' }).click()
  const overview = page.locator('.briefSections textarea').first()
  await overview.fill('Edited portfolio overview')
  await expect(page.locator('.briefSections textarea').first()).toHaveValue('Edited portfolio overview')

  await page.getByRole('tab', { name: 'Checklist' }).click()
  await page.getByRole('button', { name: 'Add item' }).click()
  await expect(page.locator('input[value="Custom deliverable"]').first()).toBeVisible()

  await page.getByRole('tab', { name: 'Client Questions' }).click()
  await expect(page.getByText('Blocking')).toBeVisible()
})
