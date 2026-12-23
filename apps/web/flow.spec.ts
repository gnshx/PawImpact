import AxeBuilder from "@axe-core/playwright";
import { test, expect, type Page } from "@playwright/test";
async function auditScreen(page: Page) {
  const result = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(
    result.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
  ).toEqual([]);
}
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
    if (width === 360) {
      await page.getByText("Shelter Copilot · draft from facts").click();
      await click("Prepare draft");
      await expect(page.getByText(/for Poppy\. Recovery meals/)).toBeVisible();
    }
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
    if (width === 360) {
      await page.getByText("Translate this campaign").click();
      await page.evaluate(() =>
        Object.defineProperty(window, "Translator", {
          configurable: true,
          value: {
            availability: async () => "available",
            create: async () => ({
              translate: async () => "Comidas de recuperación",
              destroy: () => {},
            }),
          },
        }),
      );
      await click("Translate full campaign");
      await expect(page.getByText("Comidas de recuperación")).toBeVisible();
      await auditScreen(page);
      await page.evaluate(() =>
        Object.defineProperty(window, "Translator", {
          configurable: true,
          value: {
            availability: async () => "available",
            create: async () => ({
              translate: async () => "900 meals",
              destroy: () => {},
            }),
          },
        }),
      );
      await click("Translate full campaign");
      await expect(page.getByText(/changed a number/)).toBeVisible();
      await page.getByText("Translate this campaign").click();
      await page.getByText("Find supporting details").click();
      const search = page.getByLabel("Search approved records");
      await search.fill("meals");
      await expect(page.getByText("Source · Care plan")).toBeVisible();
      await search.fill("diagnosis");
      await expect(
        page.getByText("No matching approved record."),
      ).toBeVisible();
      await page.getByText("Find supporting details").click();
      await click("Follow updates");
      await click("Unfollow");
    }
    await click("Review contribution");
    await expect(page.getByText(/Estimated match RM 10/)).toBeVisible();
    await click("Confirm simulation");
    await expect(page.getByText(/Total RM 30/)).toBeVisible();
    if (width === 360) await auditScreen(page);
    await click("Replay confirmation");
    await click("Sponsor");
    await expect(page.getByText("RM 40.00 available")).toBeVisible();
    await click("Shelter");
    await expect(page.getByText(/RM 30.00 confirmed/)).toBeVisible();
    if (width === 360) {
      await page.getByText("Weekly progress and attention report").click();
      await click("Generate report");
      await expect(page.getByText("RM 30.00 net funding")).toBeVisible();
    }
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
  await page.getByText("Copilot · cite a reviewed record").click();
  await page.getByLabel("Topic keywords").fill("diagnosis");
  await click("Find sources");
  await expect(
    page.getByText("No approved source supports these keywords."),
  ).toBeVisible();
  await page.getByLabel("Topic keywords").fill("supplies");
  await click("Find sources");
  await click("Draft cited update");
  await expect(page.getByLabel("Factual update")).toHaveValue(
    /Reviewed plan.*Care supplies/,
  );
  await auditScreen(page);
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
    await auditScreen(page);
  }
});

test("Shared donor link, photo, itemization and private receipts", async ({
  page,
  browser,
}) => {
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto("/");
  await click("Shelter");
  await page.getByLabel("Animal name").fill("Maple");
  await page.getByLabel("Category").selectOption("Food");
  await page.getByLabel("Care plan").fill("Six weeks of food");
  await page.getByLabel("Private estimate").fill("Synthetic private estimate");
  await click("Add budget item");
  await page.getByLabel("Item 1", { exact: true }).fill("Meals");
  await page.getByLabel("Cost (MYR)").fill("100");
  await click("Save draft");
  await page.getByText("Add or replace photo").click();
  await page.locator("input[name=picture]").setInputFiles({
    name: "demo.png",
    mimeType: "image/png",
    buffer: await page.screenshot({
      clip: { x: 0, y: 0, width: 50, height: 50 },
    }),
  });
  await page.getByLabel("Image description").fill("Synthetic placeholder");
  await page.getByLabel(/permission to share/).check();
  await click("Save photo");
  await expect(page.getByText(/Photo saved[.]/)).toBeVisible();
  await click("Submit for review");
  await click("Review");
  await page.getByLabel("Reason").fill("Verified");
  await click("Record decision");
  await click("Sponsor");
  await page.getByLabel("Match rate").selectOption("2500");
  await page.getByLabel("Optional cap").fill("4");
  await click("Activate simulated fund");
  await click("Shelter");
  const filter = page.getByLabel(/Only open cases with zero net funding/);
  await expect(page.getByText(/zero net funding .1./)).toBeVisible();
  await filter.check();
  await click("Create donor link");
  const url = await page.getByLabel("Donor link", { exact: true }).inputValue();
  await page.getByText("Share community page").click();
  const communityUrl = await page.getByLabel("Community link").inputValue();
  const guest = await browser.newPage({
    viewport: { width: 360, height: 800 },
  });
  await guest.goto(url);
  await expect(guest.getByAltText("Synthetic placeholder")).toBeVisible();
  await expect(guest.getByText(/Synthetic private/)).toHaveCount(0);
  await expect(guest.getByText(/Meals/)).toBeVisible();
  await expect(guest.getByRole("navigation")).toHaveCount(0);
  await guest.getByText("Review contribution").click();
  await expect(guest.getByText(/Estimated match RM 4/)).toBeVisible();
  await guest.getByText("Confirm simulation").click();
  await expect(guest.getByText(/Total RM 24/)).toBeVisible();
  await guest.getByText("Return to case").click();
  await guest.getByText(/Contribution history/).click();
  await guest.getByText("Open receipt").click();
  await expect(guest.getByText("Print receipt")).toBeVisible();
  const other = await browser.newPage();
  await other.goto(url);
  await expect(other.getByText(/RM 24.00 confirmed/)).toBeVisible();
  await expect(other.getByText(/Contribution history/)).toHaveCount(0);
  await click("Shelter");
  await expect(page.getByText(/RM 24.00 confirmed/)).toBeVisible();
  await filter.check();
  await expect(
    page.getByText("No open cases with zero net funding.", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText("Export campaigns CSV")).toHaveCount(0);
  await filter.uncheck();
  await other.goto(communityUrl);
  await expect(other.getByText("1 of 1 cases matched")).toBeVisible();
  await click("Revoke link");
  await expect(page.getByText("Donor link revoked.")).toBeVisible();
  await other.getByText("Refresh challenge").click();
  await expect(other.getByText("No active links.")).toBeVisible();
  await guest.reload();
  await expect(guest.getByText(/link is unavailable/)).toBeVisible();
  await guest.close();
  await other.close();
});

test("Revision, competing receipts, reviewer return and reset", async ({
  page,
  browser,
}) => {
  await page.goto("/");
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Shelter");
  await page.getByLabel("Animal name").fill("Juno");
  await page.getByLabel("Care plan").fill("Meal packs");
  await page.getByLabel("Private estimate").fill("Synthetic meal quote");
  await page.getByLabel("Funding goal").fill("20");
  await click("Save draft");
  await click("Submit for review");
  await click("Review");
  await page
    .getByRole("combobox", { name: "Decision" })
    .selectOption("rejected");
  await page.getByLabel("Reason").fill("Specify quantity");
  await click("Record decision");
  await click("Shelter");
  await click("Create revision");
  await click("Edit draft");
  await page.getByLabel("Care plan").fill("Seven meal packs");
  await click("Save changes");
  await click("Submit for review");
  await click("Review");
  await page.getByLabel("Reason").fill("Verified");
  await click("Record decision");
  await click("Shelter");
  const download = page.waitForEvent("download");
  await click("Export campaigns CSV");
  expect((await download).suggestedFilename()).toEqual("pawimpact-sandbox.csv");
  await click("Create donor link");
  const guest = await browser.newPage();
  await guest.goto(
    await page.getByLabel("Donor link", { exact: true }).inputValue(),
  );
  await guest.getByText("Review contribution").click();
  await expect(guest.getByText("Confirm simulation")).toBeVisible();
  await click("Discover");
  await click("View care plan");
  await click("Review contribution");
  await click("Confirm simulation");
  await expect(page.getByText(/Total RM 20/)).toBeVisible();
  await guest.getByText("Confirm simulation").click();
  await expect(guest.getByText(/Manual review required/)).toBeVisible();
  await click("Review");
  await page.getByText(/Reconciliation · 1 flagged/).click();
  await page.getByLabel("Reason for returning").fill("Already funded");
  await click("Record simulated return");
  await expect(page.getByText(/Reconciliation · 0 flagged/)).toBeVisible();
  await guest.reload();
  await expect(guest.getByText(/Simulation returned/)).toBeVisible();
  await page.getByText("How this sandbox works").click();
  page.once("dialog", (d) => d.accept());
  await click("Reset exercise");
  await expect(page.getByText(/No open campaigns yet/)).toBeVisible();
  await guest.reload();
  await expect(guest.getByText(/link is unavailable/)).toBeVisible();
  await guest.close();
});
test("Sponsor lab compares all five plans without spending", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await page.getByRole("button", { name: "Sponsor", exact: true }).click();
  await page.getByText("Fundraising intelligence lab").click();
  await page.getByLabel("Expected requests").fill("20");
  await page.getByText("Compare five policies").click();
  await expect(page.getByText("A3 · Most completions")).toBeVisible();
  await expect(page.locator(".lab article")).toHaveCount(5);
  await expect(page.locator(".lab article").nth(2)).toContainText(
    "3.00 completed",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByText("Inspect the first simulated day").click();
  await expect(page.locator(".allocations tbody tr")).toHaveCount(5);
  await auditScreen(page);
  await page.getByLabel("Scenario budget").fill("5");
  await page.getByText("Compare five policies").click();
  await expect(page.locator(".lab article").nth(2)).toContainText(
    "0.00 completed",
  );
  await expect(page.getByText("Activate simulated fund")).toBeEnabled();
});

test("Monthly sponsor brief and editable sample", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await page.getByText("Explore sponsor impact").click();
  const result = page.locator(".projection");
  await expect(result).toContainText("RM 1,170.00");
  await expect(result).toContainText("RM 920.00 net");
  await expect(page.getByText(/38 donors would leave RM 937.20/)).toContainText(
    "RM 917.80",
  );
  await page.getByLabel("Donors per 1,000 visitors").fill("0");
  await expect(result).toContainText("Uncovered costs");
  await expect(result).toContainText("RM 50.00");
  await page.getByLabel("Donors per 1,000 visitors").fill("0.5");
  await expect(page.locator(".impact").getByRole("alert")).toBeVisible();
  await page.getByText("Reset assumptions").click();
  await page.getByLabel("Sponsor budget (RM)").fill("0");
  await expect(result.locator("h2")).toHaveText("RM 920.00");
  const download = page.waitForEvent("download");
  await page.getByText("Save sponsor brief").click();
  expect((await download).suggestedFilename()).toBe("pawimpact-scenario.txt");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await auditScreen(page);
  await page.getByRole("button", { name: "Shelter", exact: true }).click();
  await page.getByText("Try a fictional case").click();
  await page.getByText("Load Clover’s meal plan").click();
  await expect(page.getByLabel("Animal name")).toHaveValue("Clover");
  await page.getByLabel("Animal name").fill("Nori");
  await page.getByText("Load Clover’s meal plan").click();
  await expect(page.getByLabel("Animal name")).toHaveValue("Nori");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Submit for review")).toBeVisible();
});
