import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

const api = process.env.E2E_API_URL || "http://localhost:18000";

async function post(request: APIRequestContext, path: string, data: unknown) {
  const response = await request.post(`${api}${path}`, { data });
  expect(response.ok(), await response.text()).toBeTruthy();
  return response.json();
}

async function schedule(request: APIRequestContext, surveyId: number, respondentId: number) {
  return post(request, "/api/calls", {
    survey_id: surveyId, respondent_id: respondentId, call_type: "survey",
    scheduled_at: new Date(Date.now() + 1500).toISOString(),
  });
}

async function respond(page: Page, token: string, answers: string[]) {
  await page.goto(`/respond/${token}`);
  await expect(page.getByRole("heading", { name: "Your survey session is ready" })).toBeVisible();
  await page.getByRole("button", { name: "Accept session" }).click();
  await expect(page.getByText("Language selection", { exact: true })).toBeVisible();
  for (const answer of answers) {
    const input = page.getByPlaceholder("Type a response (text fallback)…");
    await input.fill(answer);
    const [response] = await Promise.all([
      page.waitForResponse((r) => r.url().includes("/text") && r.request().method() === "POST"),
      page.getByRole("button", { name: "Send", exact: true }).click(),
    ]);
    const result = await response.json();
    expect(result.error).toBeFalsy();
  }
  await expect(page.getByText("Session ended. Thank you for your time.")).toBeVisible();
}

test("operator and respondents complete a browser-only review workflow", async ({ page, request }) => {
  const name = `Synthetic housing ${Date.now()}`;
  await page.goto("/surveys/new");
  await page.getByPlaceholder("Survey name").fill(name);
  await page.getByRole("button", { name: "Create Survey" }).click();
  await expect(page.getByRole("heading", { name })).toBeVisible();
  const surveyId = Number(new URL(page.url()).pathname.split("/")[2]);
  await page.getByRole("button", { name: "respondents", exact: true }).click();
  await page.getByRole("button", { name: "+ Add Respondent" }).click();
  await page.getByPlaceholder("Full name").fill("Synthetic Alice");
  await page.getByRole("button", { name: "Add Respondent", exact: true }).click();
  await expect(page.getByText("Synthetic Alice", { exact: true })).toBeVisible();
  const peopleResponse = await request.get(`${api}/api/surveys/${surveyId}/respondents`);
  const [alice] = await peopleResponse.json();
  const bob = await post(request, `/api/surveys/${surveyId}/respondents`, { full_name: "Synthetic Bob" });
  const group = await post(request, `/api/surveys/${surveyId}/groups`, { group_name: "Synthetic household" });
  for (const person of [alice, bob]) {
    await post(request, `/api/groups/${group.id}/respondents`, { respondent_id: person.id });
  }
  const questionnaire = await (await request.get(`${api}/api/surveys/${surveyId}/questionnaire`)).json();
  const age = questionnaire.questions.find((q: { question_key: string }) => q.question_key === "respondent_age");
  await post(request, `/api/surveys/${surveyId}/reconciliation/rules`, {
    question_id: age.id, respondent_ids: [alice.id, bob.id],
  });
  const first = await schedule(request, surveyId, alice.id);
  const second = await schedule(request, surveyId, bob.id);
  const declined = await schedule(request, surveyId, alice.id);
  const stopped = await schedule(request, surveyId, alice.id);
  await page.goto(`/respond/${declined.invite_token}`);
  await expect(page.getByRole("heading", { name: "Your survey session is ready" })).toBeVisible();
  await page.getByRole("button", { name: "Decline" }).click();
  await expect(page.getByText("You declined this session.")).toBeVisible();
  await page.goto(`/respond/${stopped.invite_token}`);
  await expect(page.getByRole("heading", { name: "Your survey session is ready" })).toBeVisible();
  await page.getByRole("button", { name: "Accept session" }).click();
  await expect(page.getByText("Language selection", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "End session" }).click();
  await expect(page.getByText("Session ended. Thank you for your time.")).toBeVisible();
  const stoppedCall = await (await request.get(`${api}/api/calls/${stopped.id}`)).json();
  expect(stoppedCall.status).toBe("stopped");
  const answers = (ageValue: string) => ["English", "yes", "Housing", "yes", ageValue, "yes", "yes", "yes", "Email", "yes"];
  await respond(page, first.invite_token, answers("32"));
  await respond(page, second.invite_token, answers("35"));
  const results = await (await request.get(`${api}/api/surveys/${surveyId}/reconciliation`)).json();
  const discrepancy = results.items.find((r: { question_id: number }) => r.question_id === age.id);
  expect(discrepancy.status).toBe("needs_clarification");
  const clarification = await post(request, `/api/reconciliation/${discrepancy.id}/clarifications`, { respondent_id: bob.id });
  const followup = await post(request, `/api/clarifications/${clarification.id}/schedule`, {
    scheduled_at: new Date(Date.now() + 1500).toISOString(),
  });
  await respond(page, followup.invite_token, ["English", "yes", "32", "yes"]);
  await page.goto(`/review/${surveyId}`);
  await expect(page.getByRole("heading", { name })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Clarification history" })).toBeVisible();
  await page.getByRole("button", { name: "Save decision" }).click();
  await expect(page.getByText("Review decision saved.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Review audit history" })).toBeVisible();
  const surveyDecision = page.locator("section").filter({ has: page.getByRole("heading", { name: "Survey decision" }) });
  await surveyDecision.getByRole("combobox").selectOption("reviewed");
  await surveyDecision.getByLabel("Reviewer note (optional)").fill("Synthetic review complete");
  await surveyDecision.getByRole("button", { name: "Save decision" }).click();
  await expect(page.getByText("Synthetic review complete").first()).toBeVisible();
});

test("review and navigation fit a mobile viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/review");
  await expect(page.getByRole("heading", { name: "Survey review dashboard" })).toBeVisible();
  await page.getByRole("link", { name: "Respondents", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Respondents" })).toBeVisible();
});
