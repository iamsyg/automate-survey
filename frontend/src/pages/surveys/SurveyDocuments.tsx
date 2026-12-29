import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { documentService } from "../../services/documentService";
import type { ContentType, DocumentDetail, DocumentLanguage, SurveyDocument } from "../../types/document";

const active = (document: SurveyDocument) => ["queued", "parsing", "extracting"].includes(document.status);
const label: Record<SurveyDocument["status"], string> = {
  queued: "Queued", parsing: "Reading scan", extracting: "Extracting survey data",
  review: "Ready for review", approved: "Approved", failed: "Failed",
};

function errorMessage(error: unknown) {
  if (axios.isAxiosError(error) && typeof error.response?.data?.error === "string") return error.response.data.error;
  return "The document request failed. Please try again.";
}

export default function SurveyDocuments({ surveyId }: { surveyId: number }) {
  const [documents, setDocuments] = useState<SurveyDocument[]>([]);
  const [languages, setLanguages] = useState<DocumentLanguage[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [detail, setDetail] = useState<DocumentDetail | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [language, setLanguage] = useState("en-IN");
  const [contentType, setContentType] = useState<ContentType>("mixed");
  const [editor, setEditor] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const polling = useRef(false);
  const fileInput = useRef<HTMLInputElement>(null);

  function updateDocument(document: DocumentDetail) {
    setDocuments((previous) => [document, ...previous.filter((item) => item.id !== document.id)]
      .sort((a, b) => b.id - a.id));
    setDetail((previous) => previous?.id === document.id ? document : previous);
  }

  useEffect(() => {
    let current = true;
    Promise.all([documentService.list(surveyId), documentService.languages(surveyId)])
      .then(([items, options]) => {
        if (!current) return;
        setDocuments(items);
        setLanguages(options);
      })
      .catch((err: unknown) => { if (current) setError(errorMessage(err)); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [surveyId]);

  useEffect(() => {
    let current = true;
    setDetail(null);
    if (selected !== null) {
      documentService.get(surveyId, selected).then((result) => {
        if (current) setDetail(result);
      }).catch((err: unknown) => { if (current) setError(errorMessage(err)); });
    }
    return () => { current = false; };
  }, [surveyId, selected]);

  useEffect(() => {
    const data = detail?.reviewed_data ?? detail?.extraction?.result;
    setEditor(data && typeof data === "object" ? JSON.stringify(data, null, 2) : "{}");
    // Keep edits intact while a review is open.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [detail?.id, detail?.status]);

  useEffect(() => {
    if (!documents.some(active)) return;
    let current = true;
    async function refresh() {
      if (polling.current) return;
      polling.current = true;
      try {
        const items = await documentService.list(surveyId);
        const before = documents.find((document) => document.id === selected);
        const after = items.find((document) => document.id === selected);
        const changed = before && after && before.status !== after.status
          ? await documentService.get(surveyId, after.id) : null;
        if (!current) return;
        setDocuments(items);
        if (changed) setDetail(changed);
      } catch (err) {
        if (current) setError(errorMessage(err));
      } finally {
        polling.current = false;
      }
    }
    const timer = window.setInterval(() => void refresh(), 4000);
    return () => { current = false; window.clearInterval(timer); };
  }, [documents, selected, surveyId]);

  async function upload() {
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) { setError("Choose a file of at most 10 MB."); return; }
    setBusy(true);
    setError(null);
    try {
      const document = await documentService.upload(surveyId, file, language, contentType);
      updateDocument(document);
      setSelected(document.id);
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function retry() {
    if (!detail) return;
    setBusy(true);
    setError(null);
    try {
      const document = await documentService.retry(surveyId, detail.id);
      updateDocument(document);
      setDetail(document);
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function approve() {
    if (!detail) return;
    let data: unknown;
    try {
      data = JSON.parse(editor);
      if (!data || typeof data !== "object" || Array.isArray(data)) throw new Error();
    } catch { setError("Enter a valid JSON object before approving."); return; }
    setBusy(true);
    setError(null);
    try {
      const document = await documentService.approve(surveyId, detail.id, data as Record<string, unknown>);
      updateDocument(document);
      setDetail(document);
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function download() {
    if (!detail) return;
    try {
      const blob = await documentService.download(surveyId, detail.id);
      const url = URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = url;
      link.download = detail.filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) { setError(errorMessage(err)); }
  }

  return <div className="space-y-5 text-sm">
    <section className="space-y-3 rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="font-semibold">Upload a paper survey</h3>
      <p className="text-gray-600">Upload a PDF, PNG, JPEG or TIFF scan up to 10 MB. The file is sent to Sarvam for processing.</p>
      <label className="block">Document
        <input ref={fileInput} type="file" accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff" onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          className="mt-1 block w-full rounded border border-gray-300 p-2" />
      </label>
      <label className="block">Document language
        <select value={language} onChange={(event) => setLanguage(event.target.value)} className="mt-1 block w-full rounded border border-gray-300 p-2">
          {languages.map((item) => <option key={item.code} value={item.code}>{item.name}</option>)}
        </select>
      </label>
      <label className="block">Text type
        <select value={contentType} onChange={(event) => setContentType(event.target.value as ContentType)}
          className="mt-1 block w-full rounded border border-gray-300 p-2">
          <option value="mixed">Printed and handwritten</option>
          <option value="printed">Printed</option>
          <option value="handwritten">Handwritten</option>
        </select>
      </label>
      <button type="button" disabled={!file || busy || loading} onClick={() => void upload()}
        className="rounded bg-blue-600 px-4 py-2 font-medium text-white disabled:opacity-50">Upload and process</button>
    </section>
    {error && <p role="alert" className="rounded bg-red-50 p-3 text-red-700">{error}</p>}
    <section className="space-y-2">
      <h3 className="font-semibold">Documents</h3>
      {loading && <p>Loading documents…</p>}
      {!loading && !documents.length && <p className="text-gray-500">No documents uploaded yet.</p>}
      {documents.map((document) => <button type="button" key={document.id} onClick={() => { setError(null); setSelected(document.id); }}
        className={`block w-full rounded border p-3 text-left ${selected === document.id ? "border-blue-500 bg-blue-50" : "border-gray-200 bg-white"}`}>
        <span className="font-medium">{document.filename}</span> <span className="text-gray-500">· {label[document.status]}</span>
      </button>)}
    </section>
    {detail && <section className="space-y-3 rounded-lg border border-gray-200 bg-white p-4">
      <h3 className="font-semibold">{detail.filename}</h3>
      <p>{label[detail.status]}</p>
      <button type="button" onClick={() => void download()} className="text-blue-700 underline">Download original scan</button>
      {detail.error && <p role="alert" className="text-red-700">{detail.error}</p>}
      {(detail.parse_result?.status === "partially_completed" || detail.extraction?.status === "partially_completed") &&
        <p role="alert" className="text-amber-700">Sarvam reported partial processing. Check the scan and extraction details carefully.</p>}
      {detail.status === "failed" && <button type="button" disabled={busy} onClick={() => void retry()}
        className="rounded border border-gray-300 px-3 py-2">Retry processing</button>}
      {(detail.status === "review" || detail.status === "approved") && <>
        <label className="block font-medium" htmlFor="document-json">Survey data (JSON)</label>
        <p className="text-gray-600">Check questions, marked answers and other fields against the original scan before approving.</p>
        <textarea id="document-json" value={editor} onChange={(event) => setEditor(event.target.value)}
          readOnly={detail.status === "approved"} rows={14}
          className="w-full rounded border border-gray-300 p-3 font-mono text-xs" />
        {detail.status === "review" && <button type="button" disabled={busy} onClick={() => void approve()}
          className="rounded bg-blue-600 px-4 py-2 font-medium text-white disabled:opacity-50">Approve and save JSON</button>}
      </>}
      {detail.parse_result && <details>
        <summary className="cursor-pointer font-medium">Raw OCR and layout</summary>
        <pre className="mt-2 max-h-96 overflow-auto whitespace-pre-wrap break-words rounded bg-gray-50 p-3 text-xs">{JSON.stringify(detail.parse_result, null, 2)}</pre>
      </details>}
      {detail.extraction && <details>
        <summary className="cursor-pointer font-medium">Extraction details and sources</summary>
        <pre className="mt-2 max-h-96 overflow-auto whitespace-pre-wrap break-words rounded bg-gray-50 p-3 text-xs">{JSON.stringify(detail.extraction, null, 2)}</pre>
      </details>}
    </section>}
  </div>;
}
