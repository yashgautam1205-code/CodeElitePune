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

test('record a clarification and reanalyse', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'New Analysis' }).first().click()
  await page.getByRole('textbox', { name: 'Client project request' }).fill('Create an e-commerce website for a clothing business.')
  await page.getByRole('button', { name: 'Analyse Request' }).click()
  await expect(page.getByText('Project review')).toBeVisible()
  await page.getByRole('button', { name: 'Client Clarification' }).click()
  await expect(page.getByText('Requirement responses')).toBeVisible()
  const response = page.getByPlaceholder('Enter the exact client response…').first()
  await response.fill('UPI, credit cards, and debit cards.')
  await page.getByRole('button', { name: 'Accept response' }).first().click()
  await page.getByRole('button', { name: 'Reanalyse with accepted responses' }).click()
  await expect(page.getByText('Requirement responses')).toBeVisible()
})

test('validate scope and save historical versions', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'New Analysis' }).first().click()
  await page.getByRole('textbox', { name: 'Client project request' }).fill('Build a modern website quickly.')
  await page.getByRole('button', { name: 'Analyse Request' }).click()
  await expect(page.getByText('Project review')).toBeVisible()
  await page.getByRole('button', { name: 'Scope Validation' }).click()
  await page.getByRole('button', { name: 'Validate scope' }).click()
  await expect(page.getByText('Project risk and completeness')).toBeVisible()
  await page.getByRole('button', { name: 'Version History' }).click()
  await page.getByRole('button', { name: 'Save project version' }).click()
  await expect(page.getByText('VERSION 1', {exact:true}).first()).toBeVisible()
})

test('compare two saved scope versions', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'New Analysis' }).first().click()
  await page.getByRole('textbox', { name: 'Client project request' }).fill('Create a five-page portfolio website.')
  await page.getByRole('button', { name: 'Analyse Request' }).click()
  await expect(page.getByText('Project review')).toBeVisible()
  await page.getByRole('button', { name: 'Version History' }).click()
  await page.getByRole('button', { name: 'Save project version' }).click()
  await expect(page.getByText('VERSION 1', {exact:true}).first()).toBeVisible()
  await page.getByRole('button', { name: 'New Analysis' }).first().click()
  await page.getByRole('textbox', { name: 'Client project request' }).fill('Create a seven-page portfolio website.')
  await page.getByRole('button', { name: 'Analyse Request' }).click()
  await expect(page.getByText('Project review')).toBeVisible()
  await page.getByRole('button', { name: 'Version History' }).click()
  await page.getByRole('button', { name: 'Save project version' }).click()
  await expect(page.getByText('VERSION 1', {exact:true}).first()).toBeVisible()
  await expect(page.getByText('VERSION 2', {exact:true}).first()).toBeVisible()
})
