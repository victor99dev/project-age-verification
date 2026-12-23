import { expect, test } from "@playwright/test";

test("painel consulta o banco e oferece o SDK instalável", async ({ page }) => {
  await page.goto("http://localhost:3000");
  await page.getByLabel("Chave administrativa").fill(process.env.DASHBOARD_ADMIN_KEY ?? "local-dashboard-key");
  await page.getByRole("button", {name: "Acessar painel"}).click();
  await expect(page.getByRole("heading", {name: "Processamento médio"})).toBeVisible();
  await page.getByRole("link", {name: "Verificações"}).filter({visible: true}).click();
  await expect(page.getByRole("table")).toBeVisible();
  await page.getByRole("link", {name: "Configurações"}).filter({visible: true}).click();
  await expect(page.getByText("RapidOCR · Presente")).toBeVisible();
  await page.addScriptTag({url: "/sdk/age-verification.js"});
  expect(await page.evaluate(() =>
    typeof (globalThis as unknown as {AgeVerification?: {start?: unknown}}).AgeVerification?.start
  )).toBe("function");
});

