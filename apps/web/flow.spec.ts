import AxeBuilder from "@axe-core/playwright";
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
    await click("Preview match");
    await expect(page.getByText(/Max-min preview only/)).toBeVisible();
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
    await page.reload();
    await click("Simulate full refund");
    await expect(page.getByText(/Simulation refunded/)).toBeVisible();
    await click("Sponsor");
    await expect(page.getByText("RM 50.00 available")).toBeVisible();
  });
}
test("Evidence and draft revisions", async ({ page }) => {
  await page.goto("/");
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Shelter");
  await page.getByLabel("Animal name").fill("Nori");
  await page.getByLabel("Care plan").fill("Care supplies");
  await page.locator("input[type=file]").setInputFiles({
    name: "estimate.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("Private synthetic quote"),
  });
  await click("Save draft");
  await click("Edit draft");
  await page.getByLabel("Animal name").fill("Nori Two");
  await click("Save changes");
  await expect(page.getByText("Nori Two")).toBeVisible();
  await click("Submit for review");
  await click("Review");
  await expect(page.getByText(/Private synthetic quote/)).toBeVisible();
  await page.getByLabel("Reason").fill("Checked quote");
  await click("Record decision");
  await click("Discover");
  await expect(page.getByText("Nori Two")).toBeVisible();
  await expect(page.getByText(/Private synthetic quote/)).toHaveCount(0);
  await page.getByLabel("Search").fill("unmatched");
  await expect(page.getByText(/No matching cases/)).toBeVisible();
  await click("Shelter");
  await page.getByText("Share an update").click();
  await page.getByLabel("Factual update").fill("Synthetic supplies delivered");
  await click("Send to reviewer");
  await click("Review");
  await page.getByRole("combobox", { name: "Action" }).selectOption("publish");
  await page.getByLabel("Moderation reason").fill("Checked");
  await click("Resolve");
  await click("Discover");
  await expect(page.getByText(/Synthetic supplies delivered/)).toBeVisible();
  await page.getByText("Report concern").click();
  await page.getByLabel("Private report").fill("Check this case");
  await click("Send to reviewer");
  await click("Review");
  await page.getByRole("combobox", { name: "Action" }).selectOption("pause");
  await page.getByLabel("Moderation reason").fill("Checking");
  await click("Resolve");
  await page.getByLabel("Reason to resume").fill("Checked");
  await click("Resume campaign");
  await click("Discover");
  await expect(page.getByText("Nori Two")).toBeVisible();
});
test("Mobile keyboard and accessible role entry screens", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Shelter" })).toBeEnabled();
  for (const name of ["Discover", "Shelter", "Review", "Sponsor"]) {
    const button = page.getByRole("button", { name, exact: true });
    await button.focus();
    await page.keyboard.press("Enter");
    await expect(button).toHaveAttribute("aria-pressed", "true");
    await expect(button).toBeEnabled();
    const result = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    expect(
      result.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
    ).toEqual([]);
  }
});
