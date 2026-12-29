import { Fragment, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { respondentService } from "../../services/respondentService";
import { callService } from "../../services/callService";
import type { Respondent, RespondentGroup, RespondentCreate } from "../../types/respondent";
import RespondentForm from "../../components/RespondentForm";
import CallHistory from "../../components/CallHistory";

type Modal =
  | { type: "add_respondent" }
  | { type: "edit_respondent"; respondent: Respondent }
  | { type: "add_group" }
  | { type: "assign_member"; groupId: number }
  | { type: "browser_session"; respondent: Respondent }
  | null;

export default function SurveyRespondents() {
  const { id: surveyIdStr } = useParams<{ id: string }>();
  const surveyId = Number(surveyIdStr);

  const [respondents, setRespondents] = useState<Respondent[]>([]);
  const [groups, setGroups] = useState<RespondentGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [modal, setModal] = useState<Modal>(null);
  const [historyRespondentId, setHistoryRespondentId] = useState<number | null>(null);

  // Browser-session scheduling state
  const [testCallScheduledAt, setTestCallScheduledAt] = useState("");
  const [testCallSubmitting, setTestCallSubmitting] = useState(false);
  const [testCallError, setTestCallError] = useState<string | null>(null);
  const [testCallSuccess, setTestCallSuccess] = useState<string | null>(null);
  const [sessionInviteLink, setSessionInviteLink] = useState<string | null>(null);

  // Group form state
  const [groupName, setGroupName] = useState("");
  const [groupDesc, setGroupDesc] = useState("");
  const [groupError, setGroupError] = useState<string | null>(null);
  const [groupSubmitting, setGroupSubmitting] = useState(false);

  // Assign member state
  const [assignRespondentId, setAssignRespondentId] = useState<number | "">("");
  const [assignPrimary, setAssignPrimary] = useState(false);
  const [assignError, setAssignError] = useState<string | null>(null);
  const [assignSubmitting, setAssignSubmitting] = useState(false);

  function load() {
    setLoading(true);
    Promise.all([
      respondentService.list(surveyId),
      respondentService.listGroups(surveyId),
    ])
      .then(([r, g]) => { setRespondents(r); setGroups(g); })
      .catch(() => setError("Failed to load respondents."))
      .finally(() => setLoading(false));
  }

  useEffect(() => { load(); }, [surveyId]);

  async function handleAddRespondent(data: RespondentCreate) {
    await respondentService.create(surveyId, data);
    setModal(null);
    load();
  }

  async function handleEditRespondent(data: RespondentCreate) {
    if (modal?.type !== "edit_respondent") return;
    await respondentService.update(modal.respondent.id, data);
    setModal(null);
    load();
  }

  async function handleDeleteRespondent(id: number) {
    if (!confirm("Delete this respondent?")) return;
    setActionError(null);
    try {
      await respondentService.delete(id);
      load();
    } catch {
      setActionError("Failed to delete respondent. Please try again.");
    }
  }

  async function handleAddGroup(e: React.FormEvent) {
    e.preventDefault();
    setGroupError(null);
    if (!groupName.trim()) { setGroupError("Group name is required."); return; }
    setGroupSubmitting(true);
    try {
      await respondentService.createGroup(surveyId, {
        group_name: groupName.trim(),
        description: groupDesc.trim() || undefined,
      });
      setGroupName(""); setGroupDesc("");
      setModal(null);
      load();
    } catch {
      setGroupError("Failed to create group.");
    } finally {
      setGroupSubmitting(false);
    }
  }

  async function handleAssignMember(e: React.FormEvent) {
    e.preventDefault();
    setAssignError(null);
    if (!assignRespondentId) { setAssignError("Select a respondent."); return; }
    if (modal?.type !== "assign_member") return;
    setAssignSubmitting(true);
    try {
      await respondentService.addMember(modal.groupId, {
        respondent_id: Number(assignRespondentId),
        is_primary: assignPrimary,
      });
      setAssignRespondentId(""); setAssignPrimary(false);
      setModal(null);
      load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      setAssignError(msg ?? "Failed to assign respondent.");
    } finally {
      setAssignSubmitting(false);
    }
  }

  async function handleBrowserSession(e: React.FormEvent) {
    e.preventDefault();
    if (modal?.type !== "browser_session") return;
    setTestCallError(null);
    setTestCallSuccess(null);
    if (!testCallScheduledAt) { setTestCallError("Choose a date and time for the browser session."); return; }
    setTestCallSubmitting(true);
    try {
      const call = await callService.create({
        survey_id: surveyId,
        respondent_id: modal.respondent.id,
        call_type: "survey",
        scheduled_at: new Date(testCallScheduledAt).toISOString(),
      });
      const link = `${window.location.origin}/respond/${call.invite_token}`;
      setSessionInviteLink(link);
      setTestCallSuccess(`Browser session scheduled (ID: ${call.id}). Share the invitation link with the respondent.`);
      setTestCallScheduledAt("");
      load();
    } catch (err: unknown) {
      const data = (err as { response?: { data?: { error?: string; detail?: string } } })?.response?.data;
      setTestCallError(data?.error ?? (typeof data?.detail === "string" ? data.detail : "Failed to schedule the browser session."));
    } finally {
      setTestCallSubmitting(false);
    }
  }

  if (loading) return <p className="text-sm text-gray-400 mt-6">Loading respondents…</p>;
  if (error) return <p className="text-sm text-red-500 mt-6">{error}</p>;

  return (
    <div className="mt-8 space-y-8">
      {actionError && (
        <p role="alert" className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
          {actionError}
        </p>
      )}
      {/* ── Respondents ── */}
      <section>
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold text-gray-800">Respondents</h3>
          <button
            onClick={() => setModal({ type: "add_respondent" })}
            className="px-3 py-1.5 bg-blue-600 text-white text-xs font-medium rounded hover:bg-blue-700"
          >
            + Add Respondent
          </button>
        </div>

        {respondents.length === 0 ? (
          <p className="text-sm text-gray-400">No respondents yet.</p>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Name</th>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Phone</th>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Language</th>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Status</th>
                  <th className="px-4 py-2" />
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {respondents.map((r) => (
                  <Fragment key={r.id}>
                  <tr className="hover:bg-gray-50">
                    <td className="px-4 py-2 font-medium">{r.full_name}</td>
                      <td className="px-4 py-2 text-gray-600">{r.phone_number || "—"}</td>
                    <td className="px-4 py-2 text-gray-600 uppercase text-xs">{r.preferred_language}</td>
                    <td className="px-4 py-2 capitalize text-gray-600 text-xs">{r.status.replace("_", " ")}</td>
                    <td className="px-4 py-2 text-right space-x-3">
                      <button onClick={() => setHistoryRespondentId(historyRespondentId === r.id ? null : r.id)} className="text-xs text-blue-600 hover:text-blue-800">Call history</button>
                      <button
                        onClick={() => { setTestCallError(null); setTestCallSuccess(null); setSessionInviteLink(null); setTestCallScheduledAt(""); setModal({ type: "browser_session", respondent: r }); }}
                        className="text-xs text-green-600 hover:text-green-800"
                      >Schedule session</button>
                      <button
                        onClick={() => setModal({ type: "edit_respondent", respondent: r })}
                        className="text-xs text-gray-500 hover:text-blue-600"
                      >Edit</button>
                      <button
                        onClick={() => handleDeleteRespondent(r.id)}
                        className="text-xs text-gray-400 hover:text-red-500"
                      >Delete</button>
                    </td>
                  </tr>
                  {historyRespondentId === r.id && <tr><td colSpan={5} className="bg-gray-50 px-4 py-3"><CallHistory filters={{ respondent_id: r.id }} compact /></td></tr>}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* ── Groups ── */}
      <section>
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold text-gray-800">Respondent Groups</h3>
          <button
            onClick={() => setModal({ type: "add_group" })}
            className="px-3 py-1.5 bg-gray-700 text-white text-xs font-medium rounded hover:bg-gray-800"
          >
            + New Group
          </button>
        </div>

        {groups.length === 0 ? (
          <p className="text-sm text-gray-400">No groups yet. Groups are optional.</p>
        ) : (
          <div className="space-y-3">
            {groups.map((g) => (
              <div key={g.id} className="bg-white border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <div>
                    <span className="font-medium text-sm">{g.group_name}</span>
                    {g.description && (
                      <span className="ml-2 text-xs text-gray-400">{g.description}</span>
                    )}
                  </div>
                  <button
                    onClick={() => { setAssignRespondentId(""); setAssignPrimary(false); setAssignError(null); setModal({ type: "assign_member", groupId: g.id }); }}
                    className="px-2 py-1 text-xs border border-gray-300 rounded hover:bg-gray-50"
                  >
                    + Assign Respondent
                  </button>
                </div>

                {g.members.length === 0 ? (
                  <p className="text-xs text-gray-400">No members yet.</p>
                ) : (
                  <ul className="divide-y divide-gray-100">
                    {g.members.map((m) => (
                      <li key={m.respondent_id} className="flex items-center justify-between py-1.5 text-sm">
                        <span>{m.respondent.full_name}</span>
                        <div className="flex items-center gap-2">
                          {m.is_primary && (
                            <span className="text-xs bg-blue-50 text-blue-600 px-2 py-0.5 rounded">Primary</span>
                          )}
                          <span className="text-xs text-gray-400">{m.respondent.phone_number || "—"}</span>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* ── Modals ── */}
      {modal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl p-6 w-full max-w-lg mx-4">

            {/* Add Respondent */}
            {modal.type === "add_respondent" && (
              <>
                <h3 className="font-semibold mb-4">Add Respondent</h3>
                <RespondentForm
                  onSubmit={handleAddRespondent}
                  onCancel={() => setModal(null)}
                  submitLabel="Add Respondent"
                />
              </>
            )}

            {/* Edit Respondent */}
            {modal.type === "edit_respondent" && (
              <>
                <h3 className="font-semibold mb-4">Edit Respondent</h3>
                <RespondentForm
                  initial={{
                    full_name: modal.respondent.full_name,
                      phone_number: modal.respondent.phone_number,
                    email: modal.respondent.email ?? undefined,
                    preferred_language: modal.respondent.preferred_language,
                    status: modal.respondent.status,
                  }}
                  onSubmit={handleEditRespondent}
                  onCancel={() => setModal(null)}
                  submitLabel="Save Changes"
                />
              </>
            )}

            {/* Add Group */}
            {modal.type === "add_group" && (
              <>
                <h3 className="font-semibold mb-4">New Respondent Group</h3>
                <form onSubmit={handleAddGroup} className="space-y-4">
                  {groupError && (
                    <p className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">{groupError}</p>
                  )}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Group Name <span className="text-red-500">*</span></label>
                    <input type="text" value={groupName} onChange={(e) => setGroupName(e.target.value)}
                      className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      placeholder="e.g. Household A" />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Description (optional)</label>
                    <textarea value={groupDesc} onChange={(e) => setGroupDesc(e.target.value)} rows={2}
                      className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
                  </div>
                  <div className="flex gap-3 pt-1">
                    <button type="submit" disabled={groupSubmitting}
                      className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 disabled:opacity-50">
                      {groupSubmitting ? "Creating…" : "Create Group"}
                    </button>
                    <button type="button" onClick={() => setModal(null)}
                      className="px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50">
                      Cancel
                    </button>
                  </div>
                </form>
              </>
            )}

            {/* Assign Member */}
            {modal.type === "assign_member" && (
              <>
                <h3 className="font-semibold mb-4">Assign Respondent to Group</h3>
                <form onSubmit={handleAssignMember} className="space-y-4">
                  {assignError && (
                    <p className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">{assignError}</p>
                  )}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Respondent <span className="text-red-500">*</span></label>
                    <select value={assignRespondentId} onChange={(e) => setAssignRespondentId(Number(e.target.value))}
                      className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                      <option value="">Select a respondent…</option>
                      {respondents.map((r) => (
                        <option key={r.id} value={r.id}>{r.full_name} — {r.phone_number}</option>
                      ))}
                    </select>
                  </div>
                  <div className="flex items-center gap-2">
                    <input type="checkbox" id="is_primary" checked={assignPrimary} onChange={(e) => setAssignPrimary(e.target.checked)}
                      className="h-4 w-4 rounded border-gray-300 text-blue-600" />
                    <label htmlFor="is_primary" className="text-sm text-gray-700">Set as primary contact</label>
                  </div>
                  <div className="flex gap-3 pt-1">
                    <button type="submit" disabled={assignSubmitting}
                      className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 disabled:opacity-50">
                      {assignSubmitting ? "Assigning…" : "Assign"}
                    </button>
                    <button type="button" onClick={() => setModal(null)}
                      className="px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50">
                      Cancel
                    </button>
                  </div>
                </form>
              </>
            )}

            {/* Browser Session */}
            {modal.type === "browser_session" && (
              <>
                <h3 className="font-semibold mb-1">Schedule Browser Session</h3>
                <p className="text-sm text-gray-500 mb-4">
                  Respondent: <strong>{modal.respondent.full_name}</strong> — {modal.respondent.phone_number}
                </p>
                <p className="text-xs text-yellow-700 bg-yellow-50 border border-yellow-200 rounded px-3 py-2 mb-4">
                  This session happens in the respondent's browser. Share the private invitation link below so they can open it before the scheduled time.
                </p>
                {testCallError && (
                  <p className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2 mb-3">{testCallError}</p>
                )}
                {testCallSuccess && (
                  <p className="text-sm text-green-700 bg-green-50 border border-green-200 rounded px-3 py-2 mb-3">{testCallSuccess}</p>
                )}
                {sessionInviteLink && <p className="break-all rounded border border-gray-200 bg-gray-50 p-2 text-xs text-blue-700">{sessionInviteLink}</p>}
                <form onSubmit={handleBrowserSession} className="space-y-4">
                  <label className="block text-sm font-medium text-gray-700">Scheduled date and time
                    <input type="datetime-local" value={testCallScheduledAt} onChange={(e) => setTestCallScheduledAt(e.target.value)} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm" />
                  </label>
                  <div className="flex gap-3 pt-1">
                    <button type="submit" disabled={testCallSubmitting || !testCallScheduledAt}
                      className="px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-md hover:bg-green-700 disabled:opacity-50">
                      {testCallSubmitting ? "Scheduling…" : "Schedule browser session"}
                    </button>
                    <button type="button" onClick={() => setModal(null)}
                      className="px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium rounded-md hover:bg-gray-50">
                      Close
                    </button>
                  </div>
                </form>
              </>
            )}

          </div>
        </div>
      )}
    </div>
  );
}
