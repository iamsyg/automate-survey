import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import ReviewDecisionForm from "./ReviewDecisionForm";
import { reviewService } from "../services/reviewService";

vi.mock("../services/reviewService", () => ({ reviewService: { update: vi.fn() } }));
afterEach(() => { cleanup(); vi.clearAllMocks(); });

const decision = { status: "pending" as const, note: null, reviewer: null, decided_at: null, reviewed_at: null };

test("saves a record decision with a trimmed note", async () => {
  vi.mocked(reviewService.update).mockResolvedValue({
    id: 1, survey_id: 2, call_session_id: 3, previous_status: "pending", status: "needs_verification",
    note: "Check answer", reviewer: null, created_at: "2026-12-28T10:00:00Z",
  });
  const saved = vi.fn();
  render(<ReviewDecisionForm surveyId={2} callId={3} decision={decision} onSaved={saved} />);
  fireEvent.change(screen.getByLabelText("Decision"), { target: { value: "needs_verification" } });
  fireEvent.change(screen.getByLabelText("Reviewer note (optional)"), { target: { value: " Check answer " } });
  fireEvent.click(screen.getByRole("button", { name: "Save decision" }));
  await waitFor(() => expect(saved).toHaveBeenCalledOnce());
  expect(reviewService.update).toHaveBeenCalledWith(2, {
    status: "needs_verification", note: "Check answer", reviewer: undefined, call_session_id: 3,
  });
});

test("shows a failure without reporting a saved decision", async () => {
  vi.mocked(reviewService.update).mockRejectedValue(new Error("offline"));
  const saved = vi.fn();
  render(<ReviewDecisionForm surveyId={2} decision={decision} onSaved={saved} />);
  fireEvent.click(screen.getByRole("button", { name: "Save decision" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(saved).not.toHaveBeenCalled();
});
