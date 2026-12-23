import { readFileSync } from "node:fs";
import { test, expect } from "@playwright/test";
test("Assigned passkey cannot enter another role", async ({
  page,
  context,
}) => {
  test.skip(!process.env.PAW_INVITES);
  const { codes } = JSON.parse(readFileSync(process.env.PAW_INVITES!, "utf8"));
  const dev = await context.newCDPSession(page);
  await dev.send("WebAuthn.enable");
  await dev.send("WebAuthn.addVirtualAuthenticator", {
    options: {
      protocol: "ctap2",
      transport: "internal",
      hasResidentKey: true,
      hasUserVerification: true,
      isUserVerified: true,
      automaticPresenceSimulation: true,
    },
  });
  await page.goto(process.env.PAW_PASSKEY_ORIGIN!);
  await page.getByText("Private pilot access").click();
  await page.getByLabel("One-time invitation code").fill(codes.shelter);
  await page.getByText("Register passkey").click();
  await expect(page.getByText("Private pilot · shelter")).toBeVisible();
  await expect(page.getByText("Save draft")).toBeEnabled();
  await expect(page.getByRole("navigation")).toHaveCount(0);
  const token = await page.evaluate(
    () => JSON.parse(sessionStorage.getItem("pilot")!).token,
  );
  const headers = { Authorization: "Bearer " + token };
  const base = process.env.PAW_PASSKEY_ORIGIN + "/v1/";
  expect(
    (await page.request.get(base + "sponsor/funds", { headers })).status(),
  ).toBe(403);
  expect(
    (
      await page.request.post(base + "accounts/begin", {
        data: { invite: codes.shelter },
      })
    ).status(),
  ).toBe(403);
  await page.getByText("Sign out").click();
  await page.getByText("Private pilot access").click();
  expect((await page.request.get(base + "work", { headers })).status()).toBe(
    401,
  );
  await page.getByText("Sign in with a passkey").click();
  await expect(page.getByText("Private pilot · shelter")).toBeVisible();
});
