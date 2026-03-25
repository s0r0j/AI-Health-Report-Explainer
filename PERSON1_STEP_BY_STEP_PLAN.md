# Person 1 Step-by-Step Plan (Executed + Remaining)

This file tracks the exact Person 1 backend scope for AI Health Report Explainer.

## 1) Freeze API contract (DONE)
- Upload endpoint: POST /api/upload
- Chat endpoint: POST /api/chat
- Health endpoint: GET /api/health

### Upload request
- Content-Type: multipart/form-data
- Fields:
  - file: PDF/JPG/JPEG/PNG/TIFF/BMP
  - language: optional string (default english)

### Upload success response
{
  "summary": "string",
  "see_doctor_urgently": false,
  "results": [
    {
      "test": "Hemoglobin",
      "value": "9.8",
      "unit": "g/dL",
      "status": "ABNORMAL",
      "explanation": "Below normal range",
      "advice": "Consult a doctor"
    }
  ],
  "disclaimer": "string",
  "language": "english"
}

### Chat request
{
  "question": "Is this serious?",
  "report_context": "optional context",
  "language": "english"
}

### Chat success response
{
  "answer": "string"
}

## 2) Resolve backend integration mismatches (DONE)
- Added missing ReportResponse and ResultItem schema
- Added language field to ChatRequest
- Added extract_text helper expected by API route
- Added analyze_report and answer_question wrappers expected by API route
- Fixed service imports to use backend package path

## 3) Normalize AI output to frontend shape (DONE)
- Map parameter status to UI status:
  - normal -> NORMAL
  - high/low -> ABNORMAL
  - unknown/other -> BORDERLINE
- Map risk level to urgent flag:
  - high/severe/critical/urgent -> true
  - others -> false

## 4) Add resilience and fallback handling (DONE)
- Safe status parsing if model returns unexpected values
- Stable chat response shape
- Missing API key check with clear error message

## 5) Environment compatibility fixes (DONE)
- Updated requirements for current machine compatibility:
  - Pillow==11.2.1
  - pydantic==2.11.3
- Created Python 3.13 virtual environment for backend execution

## 6) Endpoint smoke tests (DONE)
- /api/health returns 200 and {"status":"ok"}
- /api/upload success contract validated with mocked OCR + AI service
- /api/chat success contract validated with mocked AI response

## 7) Team handoff payloads (TODO: SHARE IN TEAM CHAT)
Share this exact message:

"Person 1 backend contract is now frozen.
1) POST /api/upload accepts multipart file + optional language.
2) Upload returns: summary, see_doctor_urgently, results[], disclaimer, language.
3) results[] item fields: test, value, unit, status (NORMAL/BORDERLINE/ABNORMAL), explanation, advice.
4) POST /api/chat accepts question, report_context, language and returns { answer }.
If anyone needs field changes, please request before merge."

## 8) Run commands for local verification
From repo root:
1. py -3.13 -m venv .venv313
2. .\.venv313\Scripts\python.exe -m pip install -r backend/requirements.txt
3. .\.venv313\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
4. Open http://127.0.0.1:8000/docs

## 9) Files changed in this Person 1 implementation
- backend/models/schemas.py
- backend/services/ocr_engine.py
- backend/services/llm_parser.py
- backend/requirements.txt
