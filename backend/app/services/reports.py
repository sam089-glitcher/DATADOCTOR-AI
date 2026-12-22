from datetime import datetime, timezone
from io import BytesIO
import json
from xml.sax.saxutils import escape
from app.services.exports import spreadsheet
from typing import Any
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


REPORT_METHODS_AND_LIMITATIONS = {
    "profiling": (
        ["Schema & type inference", "Missingness & co-missingness pattern scan", "IQR & MAD outlier detection", "Pearson numeric correlation"],
        ["Statistical screening reflects observed rows only; inferred types should be verified against domain schemas."],
    ),
    "quality": (
        ["Completeness, Uniqueness, Consistency, Outlier Stability & Structural Readiness weighted Health Score", "Exact duplicate & key-pair screening", "Case/whitespace categorical collision detection"],
        ["Health Score is a transparent weighted index (0-100), not a domain suitability guarantee."],
    ),
    "imbalance": (
        ["Target class frequency & majority/minority ratio", "Rare class detection (<5% or <10 rows)", "Resampling within stratified training folds"],
        ["Resampling techniques evaluate validation impact inside training folds only and depend on sufficient minority samples."],
    ),
    "fairness": (
        ["Representation, Sampling, Label & Measurement bias screening", "Fairlearn MetricFrame (DPD, DPR, EOD, TPR/FPR diffs)"],
        ["Group metrics cannot prove causality or legal compliance; external population data is required to prove sampling representativeness."],
    ),
    "diagnostics": (
        ["Stratified/K-fold cross-validation", "Held-out train/val/test evaluation", "Learning curves, confusion matrix & feature importance/SHAP", "Multi-signal bias/variance heuristics"],
        ["Cross-validation diagnostics depend on representative sampling and chosen scoring metric."],
    ),
    "optimization": (
        ["Train-split-fitted imputation, outlier capping/scaling, encoding, feature pruning & pipeline imbalance specification"],
        ["Automated cleaning never guarantees simultaneous improvement across all metrics and leaves original files untouched."],
    ),
    "comparison": (
        ["Original vs optimized dataset quality diff", "Baseline vs optimized validation/test metrics & CV stability comparison", "Fairness delta check"],
        ["Trade-offs (e.g. precision vs recall or accuracy vs fairness) are expected and reported explicitly."],
    ),
}


def build_report_payload(
    report_type: str,
    dataset_meta: dict[str, Any],
    version_meta: dict[str, Any],
    content_data: dict[str, Any],
    recommendations: list[str],
    title: str | None = None,
) -> dict[str, Any]:
    methods, limitations = REPORT_METHODS_AND_LIMITATIONS.get(report_type, (["Automated analysis"], ["Interpret results with domain expertise."]))
    return {
        "report_title": title or f"DataDoctor AI — {report_type.title()} Report",
        "report_type": report_type,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "id": dataset_meta.get("id"),
            "name": dataset_meta.get("name"),
            "original_filename": dataset_meta.get("original_filename"),
            "file_format": dataset_meta.get("file_format"),
            "rows": version_meta.get("row_count", dataset_meta.get("row_count")),
            "columns": version_meta.get("column_count", dataset_meta.get("column_count")),
            "version_label": version_meta.get("label", "v0"),
            "target_column": dataset_meta.get("default_target_column"),
            "sensitive_column": dataset_meta.get("default_sensitive_column"),
        },
        "methods_used": methods,
        "configurations": {
            "task_type": dataset_meta.get("default_task_type", "auto"),
            "version_id": version_meta.get("id"),
        },
        "results": content_data,
        "recommendations": recommendations,
        "limitations": limitations,
    }


def _flatten_to_rows(obj: Any, prefix: str = "") -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (dict, list)) and len(json.dumps(v, default=str)) > 180:
                rows.extend(_flatten_to_rows(v, key))
            else:
                rows.append({"section": key, "value": json.dumps(v, default=str) if isinstance(v, (dict, list)) else str(v)})
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            key = f"{prefix}[{i}]"
            if isinstance(item, dict):
                rows.extend(_flatten_to_rows(item, key))
            else:
                rows.append({"section": key, "value": str(item)})
    else:
        rows.append({"section": prefix or "value", "value": str(obj)})
    return rows


def render_report_bytes(payload: dict[str, Any], report_format: str) -> tuple[bytes, str, str]:
    fmt = report_format.lower()
    if fmt == "json":
        return json.dumps(payload, indent=2, default=str).encode("utf-8"), "application/json", "json"

    if fmt == "csv":
        flat = _flatten_to_rows(payload)
        df = pd.DataFrame(flat)
        return spreadsheet(df).to_csv(index=False).encode("utf-8"), "text/csv", "csv"

    if fmt == "xlsx":
        buf = BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            meta_df = pd.DataFrame(_flatten_to_rows({
                "report_title": payload["report_title"],
                "report_type": payload["report_type"],
                "generated_at": payload["generated_at"],
                **payload["dataset"],
            }))
            spreadsheet(meta_df).to_excel(writer, sheet_name="Overview", index=False)

            results_df = pd.DataFrame(_flatten_to_rows(payload["results"]))
            spreadsheet(results_df).to_excel(writer, sheet_name="Results", index=False)

            notes_df = pd.DataFrame(
                [{"kind": "Method", "detail": m} for m in payload["methods_used"]]
                + [{"kind": "Recommendation", "detail": r} for r in payload["recommendations"]]
                + [{"kind": "Limitation", "detail": l} for l in payload["limitations"]]
            )
            spreadsheet(notes_df).to_excel(writer, sheet_name="Guidance", index=False)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"

    if fmt == "pdf":
        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("DDTitle", parent=styles["Heading1"], textColor=colors.HexColor("#1E1B4B"), fontSize=18, spaceAfter=8)
        h2_style = ParagraphStyle("DDH2", parent=styles["Heading2"], textColor=colors.HexColor("#4338CA"), fontSize=12, spaceBefore=12, spaceAfter=6)
        body_style = ParagraphStyle("DDBody", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#1E293B"))

        elements: list[Any] = [
            Paragraph(escape(payload["report_title"]), title_style),
            Paragraph(f"Generated: {payload['generated_at']} | Report Type: {payload['report_type'].upper()}", body_style),
            Spacer(1, 10),
            Paragraph("1. Dataset & Configuration", h2_style),
        ]

        ds = payload["dataset"]
        ds_table = Table(
            [
                ["Dataset Name", str(ds.get("name", ""))],
                ["Original Filename", str(ds.get("original_filename", ""))],
                ["Dimensions", f"{ds.get('rows', 0)} rows x {ds.get('columns', 0)} columns"],
                ["Version", str(ds.get("version_label", "v0"))],
                ["Target / Sensitive", f"{ds.get('target_column') or 'None'} / {ds.get('sensitive_column') or 'None'}"],
                ["Methods", "; ".join(payload.get("methods_used", []))],
            ],
            colWidths=[130, 390],
        )
        ds_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2FF")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(ds_table)
        elements.append(Paragraph("2. Analysis Results Summary", h2_style))

        flat_rows = _flatten_to_rows(payload["results"])[:45]
        if flat_rows:
            res_table_data = [["Metric / Section", "Value"]] + [
                [Paragraph(escape(str(r["section"])[:65]), body_style), Paragraph(escape(str(r["value"])[:180]), body_style)] for r in flat_rows
            ]
            res_table = Table(res_table_data, colWidths=[190, 330])
            res_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312E81")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(res_table)

        elements.append(Paragraph("3. Recommendations", h2_style))
        for rec in payload.get("recommendations", []):
            elements.append(Paragraph(escape(f"• {rec}"), body_style))

        elements.append(Paragraph("4. Methodological Limitations", h2_style))
        for lim in payload.get("limitations", []):
            elements.append(Paragraph(f"• {lim}", body_style))

        doc.build(elements)
        return buf.getvalue(), "application/pdf", "pdf"

    raise ValueError(f"Unsupported report format: {report_format}")
