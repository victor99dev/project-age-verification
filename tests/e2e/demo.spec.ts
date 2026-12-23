import { expect, test } from "@playwright/test";

for (const [label, state] of [
  ["Aprovação", "approved_experimental"],
  ["Reprovação", "rejected"],
  ["Inconclusivo", "inconclusive"],
  ["Sessão expirada", "expired"],
]) {
  test("Demonstração: " + label, async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: label, exact: true }).click();
    await expect(page.locator("main").getByRole("status")).toHaveText(state);
    const protectedContent = page.getByRole("article");
    if (state === "approved_experimental") await expect(protectedContent).toContainText("liberado pelo servidor");
    else await expect(protectedContent).toHaveCount(0);
  });
}

test("documento sintético é processado pelo OCR real e libera a área", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Usar câmera ou documento" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("combobox", {name: "Método"}).selectOption("documento");
  await dialog.getByLabel("Imagem de RG, CIN ou CNH").setInputFiles(
    "apps/api/tests/fixtures/documento_cin_sintetico.jpg");
  await dialog.getByRole("button", {name: "Processar e concluir"}).click();
  await expect(page.getByRole("article")).toContainText("liberado pelo servidor", {timeout: 20000});
});

test("widget abre com aviso e cancela a sessão real", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Usar câmera ou documento" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("Use documentos sintéticos.");
  await expect(dialog.getByRole("combobox", {name: "Método"})).toBeVisible();
  await dialog.getByRole("button", { name: "Cancelar" }).click();
  await expect(page.locator("main").getByRole("status")).toHaveText("cancelled");
});

