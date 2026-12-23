// Run from apps/web against the hosted sandbox with synthetic inputs only.
import { chromium } from "playwright";
import { execFileSync } from "node:child_process";
const browser = await chromium.launch({ executablePath: process.env.CHROME });
const size = { width: 1440, height: 900 };
const context = await browser.newContext({
  viewport: size,
  recordVideo: {
    dir: process.env.PAW_VIDEO_TMP || "../../artifacts/media",
    size,
  },
});
const page = await context.newPage();
const video = page.video();
const button = (name) => page.getByRole("button", { name, exact: true });
const wait = (ms) => page.waitForTimeout(ms);
async function click(name) {
  await button(name).click();
  await page.getByRole("button", { name: "Discover", exact: true }).waitFor();
  await page.waitForFunction(
    () => !document.querySelector("fieldset").disabled,
  );
  await wait(250);
}
async function shot(name, fullPage = false) {
  await page.screenshot({
    path: "../../docs/gallery/" + name + ".png",
    fullPage,
  });
}
async function say(text, ms = 4300) {
  await page.evaluate((message) => {
    const caption = document.createElement("div");
    caption.id = "subtitle";
    caption.textContent = message;
    caption.style.cssText =
      "position:fixed;bottom:14px;left:50%;transform:translateX(-50%);max-width:90%;width:max-content;background:#132e25;color:white;font:500 23px/1.45 system-ui;padding:13px 25px;border-radius:10px;text-align:center;z-index:10000;pointer-events:none";
    document.body.appendChild(caption);
  }, text);
  await wait(ms * 0.72);
  await page.locator("#subtitle").evaluate((el) => el.remove());
}
async function type(label, value) {
  await page.getByLabel(label).pressSequentially(value, { delay: 43 });
}
try {
  await page.goto("https://pawimpact-brown.vercel.app/");
  await button("Start a fundraiser").waitFor();
  await page.waitForFunction(
    () => !document.querySelector("fieldset").disabled,
  );
  await shot("cover");
  await say("PawImpact  ·  Follow one fictional rescue case. No money moves.");
  const access = page.getByText("Private pilot access");
  await access.click();
  await say(
    "The public demo switches roles. In private pilots, each passkey grants one assigned role.",
    5900,
  );
  await access.click();
  await click("Start a fundraiser");
  await page.getByText("Try a fictional case").click();
  await click("Load Clover’s meal plan");
  await page.getByLabel("Care plan").scrollIntoViewIfNeeded();
  await say("The shelter sets a MYR goal and provides a private estimate.");
  await page.getByText("Shelter Copilot · draft from facts").click();
  await click("Prepare draft");
  await page.getByText(/for Clover\. Two weeks/).scrollIntoViewIfNeeded();
  await say(
    "The draft uses the care plan and funding goal. Private evidence stays outside the story.",
    6000,
  );
  await click("Use as editable story");
  await click("Save draft");
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await say(
    "The draft stays private. Submitting it locks the care plan for review.",
  );
  await click("Submit for review");
  await page.evaluate(() => window.scrollTo(0, 0));
  await click("Review");
  await type("Reason", "The sample estimate matches the goal.");
  await shot("review", true);
  await say(
    "A separate reviewer role checks the estimate and records a reason.",
  );
  await click("Record decision");
  await click("Sponsor");
  await click("Plan a month of matching");
  await page
    .locator(".impact")
    .evaluate((el) => el.scrollIntoView({ block: "start" }));
  await shot("planner");
  await say(
    "With 50 hypothetical donors, a capped RM250 match raises the monthly net from RM920 to RM1,170.",
    7200,
  );
  await page
    .getByText("What if fewer people give?")
    .evaluate((el) => el.scrollIntoView({ block: "center" }));
  await say(
    "At 38 donors the match still beats the original net. At 37 it falls short. No donor growth is assumed.",
    7200,
  );
  await click("Hide monthly planner");
  const lab = page.getByText("Fundraising intelligence lab");
  await lab.click();
  await button("Compare five policies").click();
  const result = page.getByText("A3 · Most completions");
  await result.waitFor();
  await result.evaluate((el) => el.scrollIntoView({ block: "center" }));
  await say(
    "Compare five policies on the same synthetic arrivals. Checkout stays in arrival order.",
    6500,
  );
  await page.getByText("Inspect the first simulated day").click();
  await page
    .locator(".allocations")
    .evaluate((el) => el.scrollIntoView({ block: "center" }));
  await shot("awards");
  await say(
    "Each column uses the same budget. Checkmarks show fully funded items. Partial awards can still help.",
    6500,
  );
  await lab.click();
  await click("Preview match");
  await shot("matching", true);
  await say("A simulated RM 50 fund matches each gift up to RM 10.");
  await say(
    "Arrival order serves early gifts first. Max-min previews a more even split across ten requests.",
    6200,
  );
  await click("Activate simulated fund");
  await say(
    "Only arrival order settles in real time. The preview never reserves money.",
  );
  await click("Discover");
  await page.getByLabel("Prefer").selectOption("Cat");
  await page.getByText(/Species preference/).waitFor();
  await shot("discovery", true);
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await say(
    "Discovery weighs species preference, remaining need and recency. Private evidence stays hidden.",
    5700,
  );
  await click("View care plan");
  const translate = page.getByText("Translate this campaign");
  await translate.click();
  await button("Translate full campaign").scrollIntoViewIfNeeded();
  await say(
    "Supported browsers translate on device. The original plan and amounts remain visible.",
    5200,
  );
  await translate.click();
  await click("Follow updates");
  await button("Unfollow").waitFor();
  await say(
    "Following adds approved updates to the donor inbox for this workspace.",
    5000,
  );
  await click("Review contribution");
  await say(
    "The RM 10 estimate is checked again when the simulated RM 20 gift is confirmed.",
  );
  await click("Confirm simulation");
  await page.getByText(/Total RM 30/).waitFor();
  await shot("receipt", true);
  await say("RM 20 plus RM 10 gives Clover RM 30 in simulated funding.");
  await click("Replay confirmation");
  await say("Replay the same event. The receipt and ledger stay unchanged.");
  await click("Sponsor");
  await page.getByText("RM 40.00 available").waitFor();
  await say("The fund has RM 40 left. The match was applied once.");
  await click("Shelter");
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.getByText(/RM 30.00 confirmed/).waitFor();
  await say("The shelter sees the same RM 30 and a remaining gap of RM 70.");
  await page.getByText("Share an update").click();
  await page.getByText("Copilot · cite a reviewed record").click();
  await type("Topic keywords", "food");
  await click("Find sources");
  await page
    .getByText(/Related words/)
    .first()
    .scrollIntoViewIfNeeded();
  await say(
    "Searching for food also finds meals. The Copilot labels the match and quotes the reviewed source.",
    6300,
  );
  await page.reload();
  await click("Simulate full refund");
  await page.getByText(/Simulation refunded/).waitFor();
  await say(
    "A full refund reverses the match as well. The original posting remains in the journal.",
  );
  await click("Sponsor");
  await page.getByText("RM 50.00 available").waitFor();
  await say("The simulated sponsor balance returns to RM 50.");
  await click("Discover");
  await page.evaluate(() => window.scrollTo(0, 0));
  await say("100 synthetic RM 50 batches · Mean completed milestones", 5300);
  await say(
    "Arrival order 6.65 · Completion optimizer 24.20 with full batch knowledge.",
    5700,
  );
  await say(
    "Across 14 days the result reversed. Daily caps stalled the optimizer at 3.67 vs 7.79.",
    6000,
  );
  await say(
    "Independent sandbox  ·  No actual donations, partner integration or measured fundraising lift.",
    5200,
  );
} finally {
  await context.close();
  await browser.close();
}
const file = await video.path();
execFileSync("ffmpeg", [
  "-loglevel",
  "error",
  "-y",
  "-i",
  file,
  "-c:v",
  "libx264",
  "-pix_fmt",
  "yuv420p",
  "-crf",
  "20",
  "-movflags",
  "+faststart",
  "../../artifacts/media/PawImpact.mp4",
]);
