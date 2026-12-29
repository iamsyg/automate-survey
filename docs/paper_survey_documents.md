# Paper survey documents

Open an existing survey and select **Documents**. Upload a PDF, PNG, JPEG or
TIFF up to 10 MB, select the document language and text type, then choose
**Upload and process**. Sarvam Parse reads the layout and Sarvam Extract
generates fields from instructions for the particular document.

The backend checks pending jobs every 15 seconds, including when the tab is
closed. Failed jobs can be retried from the document detail. Sarvam Parse
accepts up to 20 pages per request, so split longer PDFs before uploading.

Review the extracted JSON against the original scan, edit it if needed and
select **Approve and save JSON**. The original file, raw OCR and layout,
extraction details and approved JSON are retained in PostgreSQL. Approved
data remains attached to the survey document. It is not automatically
converted into voice questionnaire questions or structured call responses.

Set `SARVAM_API_KEY` in `backend/.env` and run `docker compose up --build`.
Alembic applies migration `0014_survey_documents` at startup. Processing sends
the uploaded file to Sarvam and may incur provider charges. Review scans for
personal information and ensure your deployment has appropriate access
controls and retention policies.
