import { expect, test } from '@playwright/test';
import path from 'path';

const SAMPLE_CSV = path.resolve(__dirname, '../../sample_churn_dataset.csv');

test('complete DataDoctor AI end-to-end user workflow', async ({ page }) => {
  const uniqueEmail = `e2e_${Date.now()}@example.com`;

  // 1. Landing page
  await page.goto('/');
  await expect(page.getByText(/DataDoctor/i).first()).toBeVisible();
  await page.getByRole('button', { name: /Create Free Workspace|Get Started/i }).first().click();

  // 2. Register user
  await expect(page).toHaveURL(/\/auth/);
  await page.getByLabel('Full Name').fill('E2E Scientist');
  await page.getByLabel('Email Address').fill(uniqueEmail);
  await page.getByLabel(/Password/i).fill('StrongPass123!');
  await page.getByRole('button', { name: /Create Workspace Account/i }).click();

  // 3. Dashboard loads
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByText('Data Science Overview')).toBeVisible();

  // 4. Upload sample_churn_dataset.csv
  await page.goto('/upload');
  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles(SAMPLE_CSV);
  await page.locator('#ds-target').fill('churn');
  await page.locator('#ds-sensitive').fill('gender_group');
  await page.getByRole('button', { name: /Ingest & Profile Dataset/i }).click();
  await expect(page.getByText(/Dataset ingested cleanly/i)).toBeVisible();

  // 5. Explorer
  await page.getByRole('button', { name: /Open Dataset Explorer/i }).click();
  await expect(page).toHaveURL(/\/explorer/);
  await expect(page.getByText('customer_age').first()).toBeVisible();

  // 6. Health Report
  await page.goto('/health-report');
  await expect(page.getByText('Transparent Health Score Formula')).toBeVisible();

  // 7. Class Imbalance
  await page.goto('/imbalance');
  await page.getByRole('button', { name: /Run Imbalance Analysis/i }).click();
  await expect(page.getByText('Imbalance Ratio')).toBeVisible();

  // 8. Fairness & Statistical Bias
  await page.goto('/fairness');
  await page.getByRole('button', { name: /Run Fairness Audit/i }).click();
  await expect(page.getByText(/Fairlearn Model-Level Fairness Diagnostics/i)).toBeVisible();

  // 9. ML Diagnostics
  await page.goto('/diagnostics');
  await page.getByRole('button', { name: 'Logistic Regression' }).click();
  await page.getByRole('button', { name: 'Random Forest' }).click();
  await page.getByRole('button', { name: /Train & Diagnose Models/i }).click();
  await expect(page.getByText(/Trained Models Leaderboard/i)).toBeVisible({ timeout: 60_000 });

  // 10. Optimization Studio
  await page.goto('/optimization');
  await page.getByRole('button', { name: /Load Recommended/i }).click();
  await page.getByRole('button', { name: /Preview Impact/i }).click();
  await expect(page.getByText(/Dry-Run Optimization Preview/i)).toBeVisible();
  await page.getByRole('button', { name: /Apply Optimization & Save Version/i }).click();
  await expect(page.getByText(/Original dataset remains preserved/i)).toBeVisible();

  // 11. Reports & AI Assistant & Comparison
  await page.goto('/comparison');
  await expect(page.getByText(/Dataset Quality Comparison/i)).toBeVisible();

  await page.goto('/assistant');
  await expect(page.getByText(/Verified Diagnostic Summary/i)).toBeVisible();

  await page.goto('/reports');
  await page.getByRole('button', { name: /Generate Report/i }).click();
  await expect(page.getByText(/Generated "DataDoctor AI/i)).toBeVisible();
});
