import json
import os
import anthropic

from backend.models.schemas import AnalysisResponse, ReportParameter, RiskSummary, RangeStatus
from backend.prompts.prompts import (
    PARSE_REPORT_PROMPT,
    CHAT_SYSTEM_PROMPT,
)

MODEL = "claude-opus-4-5"
DISCLAIMER = (
    "This analysis is AI-generated and intended for informational purposes only. "
    "Please consult a qualified medical professional before making any health decisions."
)


def _get_client() -> anthropic.Anthropic:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("Missing ANTHROPIC_API_KEY in environment.")
    return anthropic.Anthropic(api_key=api_key)


def _safe_status(value: str) -> RangeStatus:
    try:
        return RangeStatus(str(value).lower())
    except Exception:
        return RangeStatus.UNKNOWN


def _ui_status(status: RangeStatus) -> str:
    if status == RangeStatus.NORMAL:
        return "NORMAL"
    if status in (RangeStatus.HIGH, RangeStatus.LOW):
        return "ABNORMAL"
    return "BORDERLINE"


def _recommendation_text(recommendations: list[str], fallback: str) -> str:
    if recommendations:
        return recommendations[0]
    return fallback


def parse_report_values(raw_text: str) -> AnalysisResponse:
    """
    Send OCR text to Claude → get structured JSON → return AnalysisResponse.
    """
    prompt = PARSE_REPORT_PROMPT.format(raw_text=raw_text)

    client = _get_client()
    message = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = message.content[0].text

    # Strip markdown fences if present
    clean = response_text.strip()
    if clean.startswith("```"):
        clean = clean.split("```")[1]
        if clean.startswith("json"):
            clean = clean[4:]
    clean = clean.strip().rstrip("```").strip()

    try:
        data = json.loads(clean)
    except json.JSONDecodeError as e:
        print(f"[LLM] JSON parse error: {e}\nRaw: {response_text}")
        # Return a safe fallback
        return AnalysisResponse(
            parameters=[],
            risk_summary=RiskSummary(
                level="Unknown",
                summary="Could not parse the report. Please try again.",
                recommendations=[],
            ),
        )

    parameters = [
        ReportParameter(
            name=p.get("name", ""),
            value=str(p.get("value", "")),
            unit=p.get("unit"),
            reference_range=p.get("reference_range"),
            status=_safe_status(p.get("status", "unknown")),
            explanation=p.get("explanation"),
        )
        for p in data.get("parameters", [])
    ]

    rs = data.get("risk_summary", {})
    risk_summary = RiskSummary(
        level=rs.get("level", "Unknown"),
        summary=rs.get("summary", ""),
        recommendations=rs.get("recommendations", []),
    )

    return AnalysisResponse(parameters=parameters, risk_summary=risk_summary)


def answer_followup_question(question: str, report_context: str = "") -> str:
    """
    Answer a user's follow-up question in plain language.
    """
    messages = []
    if report_context:
        messages.append({"role": "user", "content": f"Report context:\n{report_context}"})
        messages.append({"role": "assistant", "content": "Understood. I have the report context."})
    messages.append({"role": "user", "content": question})

    client = _get_client()
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=CHAT_SYSTEM_PROMPT,
        messages=messages,
    )
    return response.content[0].text


def analyze_report(report_text: str, language: str = "english") -> dict:
    """
    Route-facing wrapper that returns frontend-ready JSON.
    """
    analysis = parse_report_values(report_text)
    recommendations = analysis.risk_summary.recommendations
    results = []

    for parameter in analysis.parameters:
        results.append(
            {
                "test": parameter.name,
                "value": parameter.value,
                "unit": parameter.unit or "",
                "status": _ui_status(parameter.status),
                "explanation": parameter.explanation or "No explanation provided.",
                "advice": _recommendation_text(
                    recommendations,
                    "Please discuss this result with your doctor for personalized guidance.",
                ),
            }
        )

    risk_level = (analysis.risk_summary.level or "").strip().lower()
    urgent = risk_level in {"high", "severe", "critical", "urgent"}

    return {
        "summary": analysis.risk_summary.summary
        or "Report processed successfully. Please review the details below.",
        "see_doctor_urgently": urgent,
        "results": results,
        "disclaimer": analysis.disclaimer or DISCLAIMER,
        "language": language,
    }


def answer_question(question: str, report_context: str = "", language: str = "english") -> dict:
    """
    Route-facing wrapper returning stable chat response shape.
    """
    _ = language
    answer = answer_followup_question(question, report_context)
    return {"answer": answer}