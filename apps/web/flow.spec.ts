import { test, expect } from "@playwright/test";
for (const width of [360, 768, 1440]) {
  test("Synthetic rescue at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    async function click(name: string) {
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      await page.getByRole("button", { name, exact: true }).click();
    }
    await click("Start a fundraiser");
    await page.getByLabel("Animal name").fill("Poppy");
    await page.getByLabel("Care plan").fill("Recovery meals");
    await page.getByLabel("Private estimate").fill("Fictional meal estimate");
    await click("Save draft");
    await click("Submit for review");
    await click("Review");
    await page.getByLabel("Reason").fill("Estimate checked");
    await click("Record decision");
    await click("Sponsor");
    await click("Activate simulated fund");
    await expect(page.getByText("RM 50.00 available")).toBeVisible();
    await click("Discover");
    await click("View care plan");
    await click("Review contribution");
    await expect(page.getByText(/Estimated match RM 10/)).toBeVisible();
    await click("Confirm simulation");
    await expect(page.getByText(/Total RM 30/)).toBeVisible();
    await click("Replay confirmation");
    await click("Sponsor");
    await expect(page.getByText("RM 40.00 available")).toBeVisible();
    await click("Shelter");
    await expect(page.getByText(/RM 30.00 confirmed/)).toBeVisible();
  });
}
