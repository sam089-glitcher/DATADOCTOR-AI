import json
from typing import Any
import httpx
from app.core.config import settings


def _deterministic_explain(context: dict[str, Any], focus_area: str, question: str | None) -> dict[str, Any]:
    dataset = context.get("dataset", {})
    profile = context.get("profile") or {}
    imbalance = context.get("imbalance") or {}
    fairness = context.get("fairness") or {}
    diagnostics = context.get("diagnostics") or {}
    comparison = context.get("comparison") or {}

    findings: list[dict[str, str]] = []
    # 1. Data quality findings
    if profile:
        miss_pct = profile.get("missing_pct", 0)
        dup_rows = profile.get("duplicate_rows", 0)
        outliers = profile.get("outliers", [])
        consistency = profile.get("consistency", {})
        health = profile.get("quality_score", "N/A")

        if miss_pct > 0:
            top_missing = sorted([c for c in profile.get("columns", []) if c.get("missing", 0) > 0], key=lambda c: c["missing_pct"], reverse=True)[:3]
            col_list = ", ".join(f"{c['name']} ({c['missing_pct']}%)" for c in top_missing)
            findings.append(
                {
                    "area": "Missing Values",
                    "severity": "high" if miss_pct >= 5 else "medium",
                    "what_is_wrong": f"{profile.get('missing_cells', 0)} missing cells ({miss_pct}%) across {profile.get('missing_rows', 0)} rows. Highest in: {col_list}.",
                    "why_it_matters": "Many estimators fail on NaNs or silently drop incomplete rows, reducing statistical power and introducing bias if missingness is non-random.",
                    "recommended_technique": "Median/mode imputation paired with missingness indicator columns fitted strictly on training folds.",
                    "why_recommended": "Median resists outlier skew while missingness indicators preserve signal when missingness itself correlates with the target.",
                    "risks": "Mean/median imputation reduces feature variance and can weaken correlations if missingness exceeds ~30%.",
                    "how_to_verify": "Re-run Profiling after Optimization and check that validation metrics improve or remain stable without leakage.",
                }
            )
        if dup_rows > 0:
            findings.append(
                {
                    "area": "Duplicate Records",
                    "severity": "medium",
                    "what_is_wrong": f"{dup_rows} exact duplicate rows ({profile.get('duplicate_pct', 0)}%).",
                    "why_it_matters": "Exact duplicates can leak identical examples across train and validation/test splits, inflating CV scores artificially.",
                    "recommended_technique": "Exact deduplication (`remove_exact_duplicates`) prior to splitting.",
                    "why_recommended": "Removes redundant rows without altering feature distributions when duplicates are unintentional copies.",
                    "risks": "If repeated rows represent genuine high-frequency events (e.g., transactional counts), deduplication changes empirical class priors.",
                    "how_to_verify": "Confirm domain origin of duplicates; compare CV scores before and after deduplication.",
                }
            )
        if outliers:
            top_out = sorted(outliers, key=lambda o: o.get("robust_outlier_pct", 0), reverse=True)[:3]
            out_desc = ", ".join(f"{o['column']} ({o['mad_outliers']} MAD / {o['iqr_outliers']} IQR)" for o in top_out)
            findings.append(
                {
                    "area": "Outliers & Extreme Skew",
                    "severity": "medium",
                    "what_is_wrong": f"Extreme numeric observations detected via IQR & MAD robust screening in: {out_desc}.",
                    "why_it_matters": "Outliers distort linear models, distance-based algorithms, and standard scalers.",
                    "recommended_technique": "Winsorization (1st–99th percentile capping) or RobustScaler fitted on training split.",
                    "why_recommended": "Limits extreme leverage while retaining rows rather than deleting valid tail observations.",
                    "risks": "Capping rare valid extremes (e.g., fraud amounts or high-value purchases) can blunt critical signal.",
                    "how_to_verify": "Inspect domain validity of extreme values and compare validation RMSE / Macro-F1 with and without Winsorization.",
                }
            )
        if consistency.get("constant_columns") or consistency.get("mixed_type_columns") or consistency.get("inconsistent_categorical_columns"):
            findings.append(
                {
                    "area": "Schema & Label Consistency",
                    "severity": "medium",
                    "what_is_wrong": (
                        f"{len(consistency.get('constant_columns', []))} constant, "
                        f"{len(consistency.get('mixed_type_columns', []))} mixed-type, and "
                        f"{len(consistency.get('inconsistent_categorical_columns', []))} inconsistent categorical columns."
                    ),
                    "why_it_matters": "Constant features waste model capacity; inconsistent capitalization creates fragmented categories.",
                    "recommended_technique": "VarianceThreshold for zero-variance features and label normalization before OneHot/Ordinal encoding.",
                    "why_recommended": "Consolidates noisy dimensions cleanly inside reproducible pipelines.",
                    "risks": "Aggressive threshold pruning can discard rare binary flags.",
                    "how_to_verify": "Review dropped column lists in Optimization History.",
                }
            )
        if not findings:
            findings.append(
                {
                    "area": "Dataset Quality",
                    "severity": "info",
                    "what_is_wrong": f"Dataset health score is {health}/100 with low missingness and no major structural anomalies.",
                    "why_it_matters": "Clean tabular structure establishes a trustworthy baseline.",
                    "recommended_technique": "Proceed to target-aware diagnostics (if supervised) or scaling/encoding checks.",
                    "why_recommended": "Avoid unnecessary transformations that add pipeline complexity without empirical gain.",
                    "risks": "Structural cleanliness does not guarantee predictive signal or absence of sampling bias.",
                    "how_to_verify": "Check baseline cross-validation performance and subgroup representation.",
                }
            )

    # 2. Imbalance
    if imbalance and imbalance.get("status") == "completed" and imbalance.get("is_imbalanced"):
        ratio = imbalance.get("ratio")
        severity = imbalance.get("severity")
        minority = imbalance.get("minority_class", {})
        rec_methods = ", ".join(imbalance.get("recommended_methods", [])[:3])
        findings.append(
            {
                "area": "Class Imbalance",
                "severity": "high" if severity in {"moderate", "severe"} else "medium",
                "what_is_wrong": f"{imbalance.get('classification_type')} target '{imbalance.get('target_column')}' shows {severity} imbalance ({ratio}:1; minority '{minority.get('label')}' = {minority.get('percentage')}%).",
                "why_it_matters": "Models trained on skewed targets optimize majority accuracy while missing rare minority cases.",
                "recommended_technique": f"Recommended inside-CV methods: {rec_methods}.",
                "why_recommended": "Class weighting adjusts loss without synthetic noise; SMOTENC/SMOTE inside training folds increases minority boundary visibility without leaking into validation/test splits.",
                "risks": "Oversampling can increase false positives and reduce probability calibration; undersampling discards majority evidence.",
                "how_to_verify": "Compare validation Macro-F1, PR-AUC, and per-class recall on unmodified validation folds.",
            }
        )

    # 3. Fairness & Statistical Bias
    if fairness and fairness.get("status") == "completed":
        rep = fairness.get("representation_bias", {})
        mf = fairness.get("model_fairness", {})
        if rep.get("underrepresented_groups"):
            findings.append(
                {
                    "area": "Group Representation & Sampling Bias",
                    "severity": "medium",
                    "what_is_wrong": f"Underrepresented group(s) in '{fairness.get('sensitive_column')}': {', '.join(rep['underrepresented_groups'])}.",
                    "why_it_matters": "Small subgroup sample counts increase metric variance and weaken learned decision boundaries for minority groups.",
                    "recommended_technique": "Collect representative samples, evaluate subgroup metrics separately, and benchmark against external population statistics.",
                    "why_recommended": "Population representativeness cannot be confirmed from internal dataset proportions alone.",
                    "risks": "Synthetic oversampling of sensitive attributes does not fix real-world measurement or sampling bias.",
                    "how_to_verify": "Check per-group test sample counts and measurement missingness gaps in Fairness Analysis.",
                }
            )
        if mf.get("status") == "completed":
            dpd = mf.get("demographic_parity_difference")
            eod = mf.get("equalized_odds_difference")
            if (dpd is not None and dpd > 0.1) or (eod is not None and eod > 0.1):
                findings.append(
                    {
                        "area": "Model Prediction Fairness",
                        "severity": "high",
                        "what_is_wrong": f"Fairlearn screening reports Demographic Parity Diff = {dpd} and Equalized Odds Diff = {eod} across '{fairness.get('sensitive_column')}'.",
                        "why_it_matters": "Substantial disparity in selection rates or error rates across groups can result in inequitable outcomes.",
                        "recommended_technique": "Audit correlated proxy features, review label semantics, and explore Fairlearn threshold/reduction constraints.",
                        "why_recommended": "Excluding the sensitive column alone rarely removes proxy correlations; direct disparity auditing is required.",
                        "risks": "Enforcing demographic parity can conflict with equalized odds or reduce accuracy when group base rates differ.",
                        "how_to_verify": "Inspect per-group TPR, FPR, and selection rates across sufficient subgroup sample sizes.",
                    }
                )

    # 4. ML Bias & Variance
    if diagnostics and diagnostics.get("best_model"):
        best = diagnostics["best_model"]
        diag_label = best.get("diagnosis", "unknown")
        if diag_label in {"high_bias", "high_variance", "mixed_bias_variance"}:
            findings.append(
                {
                    "area": f"ML Model Diagnostics ({best.get('model_name')})",
                    "severity": "high" if diag_label == "mixed_bias_variance" else "medium",
                    "what_is_wrong": (
                        f"Model '{best.get('model_name')}' shows {diag_label.replace('_', ' ')}: "
                        f"train={best.get('train_score')}, val={best.get('validation_score')}, "
                        f"CV={best.get('cv_mean')}±{best.get('cv_std')}, gap={best.get('generalization_gap')}."
                    ),
                    "why_it_matters": "High bias indicates systematic underfitting; high variance indicates overfitting to training noise that fails to generalize.",
                    "recommended_technique": "; ".join(best.get("recommendations", [])[:2]) or "Tune regularization and feature set.",
                    "why_recommended": "Directly targets the observed train-vs-validation learning curve gap.",
                    "risks": "Over-tuning hyperparameters on small validation splits can overfit the validation set itself.",
                    "how_to_verify": "Inspect learning curve convergence and evaluate the final locked test split once.",
                }
            )

    # Answer user question directly from verified facts
    answer_summary = ""
    if question:
        q_low = question.lower()
        if "missing" in q_low or "null" in q_low:
            answer_summary = (
                f"Based on the persisted profile of '{dataset.get('name', 'dataset')}', there are {profile.get('missing_cells', 0)} missing cells "
                f"({profile.get('missing_pct', 0)}%) affecting {profile.get('missing_rows', 0)} rows. "
                "Use training-split-fitted median/mode imputation plus missingness indicators for columns >=5% missing."
            )
        elif "imbal" in q_low or "smote" in q_low or "class" in q_low:
            if imbalance and imbalance.get("classes"):
                answer_summary = (
                    f"Target '{imbalance.get('target_column')}' has {imbalance.get('num_classes')} classes with imbalance ratio {imbalance.get('ratio')}:1 "
                    f"({imbalance.get('severity')}). Apply {', '.join(imbalance.get('recommended_methods', []))} strictly inside training folds."
                )
            else:
                answer_summary = "No class imbalance profile is available yet—select a classification target and run Class Imbalance Analysis."
        elif "fair" in q_low or "bias" in q_low or "group" in q_low:
            if fairness and fairness.get("status") == "completed":
                mf = fairness.get("model_fairness", {})
                answer_summary = (
                    f"Statistical bias and Fairlearn analysis for '{fairness.get('sensitive_column')}' shows "
                    f"{len(fairness.get('representation_bias', {}).get('underrepresented_groups', []))} underrepresented group(s). "
                    + (
                        f"Model DPD={mf.get('demographic_parity_difference')}, EOD={mf.get('equalized_odds_difference')}."
                        if mf.get("status") == "completed"
                        else mf.get("message", "")
                    )
                )
            else:
                answer_summary = "Run Fairness & Statistical Bias Analysis with a sensitive column to inspect representation, measurement, label, and Fairlearn metrics."
        elif "model" in q_low or "overfit" in q_low or "underfit" in q_low or "variance" in q_low:
            best = diagnostics.get("best_model")
            if best:
                answer_summary = (
                    f"Best evaluated model '{best.get('model_name')}' achieved train={best.get('train_score')}, "
                    f"val={best.get('validation_score')}, test={best.get('test_score')}, CV std={best.get('cv_std')}. "
                    f"Diagnosis: {best.get('diagnosis')}. {best.get('diagnosis_explanation')}"
                )
            else:
                answer_summary = "No trained ML experiment found yet. Run Baseline ML Diagnostics to measure training, validation, CV, and learning curves."
        elif "compar" in q_low or "improv" in q_low or "optim" in q_low:
            mc = comparison.get("model_comparison", {})
            if mc.get("baseline_model") and mc.get("optimized_model"):
                b = mc["baseline_model"]
                o = mc["optimized_model"]
                answer_summary = (
                    f"Baseline '{b.get('model_name')}' validation={b.get('validation_score')} vs Optimized '{o.get('model_name')}' "
                    f"validation={o.get('validation_score')}. Warnings: {'; '.join(comparison.get('warnings', []) or ['None'])}"
                )
            else:
                answer_summary = "Apply optimization steps and train an optimized model to compare baseline vs optimized metrics."

    if not answer_summary:
        health = profile.get("quality_score")
        best = diagnostics.get("best_model")
        answer_summary = (
            f"Summary for '{dataset.get('name', 'dataset')}' ({dataset.get('row_count', 0)} rows × {dataset.get('column_count', 0)} cols): "
            + (f"Health Score = {health}/100. " if health is not None else "Run profiling to compute Health Score. ")
            + (
                f"Best model '{best.get('model_name')}' validation {best.get('primary_metric_name')}={best.get('validation_score')} ({best.get('diagnosis')})."
                if best
                else "No supervised model trained yet."
            )
        )

    return {
        "provider": "deterministic_rule_engine",
        "focus_area": focus_area,
        "summary": answer_summary,
        "findings": findings,
        "source_of_truth_notice": "All figures, ratios, and scores above come directly from verified backend statistical and ML computations—no metrics are estimated by an LLM.",
    }


def generate_assistant_explanation(
    context: dict[str, Any],
    focus_area: str = "overall",
    question: str | None = None,
) -> dict[str, Any]:
    deterministic = _deterministic_explain(context, focus_area, question)

    # Optional external LLM narration adapter (strictly reads backend JSON, never calculates metrics)
    provider = (settings.llm_provider or "deterministic").lower()
    if provider == "openai" and settings.openai_api_key:
        try:
            prompt = (
                "You are DataDoctor AI's explanation assistant. Explain ONLY the verified backend JSON metrics provided below. "
                "Never invent numbers or recalculate metrics. Address: what is wrong, why it matters, suitable technique, why recommended, risks, and verification.\n"
                f"Focus: {focus_area}\nQuestion: {question or 'Provide a structured diagnostic briefing.'}\n"
                f"Verified Backend Results JSON:\n{json.dumps(deterministic, default=str)[:8000]}"
            )
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json={
                    "model": settings.llm_model or "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                },
                timeout=20.0,
            )
            if resp.status_code == 200:
                text = resp.json()["choices"][0]["message"]["content"]
                deterministic["llm_narrative"] = text
                deterministic["provider"] = "openai+deterministic_facts"
        except Exception:
            pass
    elif provider == "gemini" and settings.gemini_api_key:
        try:
            model_name = settings.llm_model or "gemini-2.0-flash"
            prompt = (
                "You are DataDoctor AI's explanation assistant. Explain ONLY the verified backend JSON metrics below without inventing numbers.\n"
                f"Focus: {focus_area}\nQuestion: {question or 'Provide a structured diagnostic briefing.'}\n"
                f"Facts:\n{json.dumps(deterministic, default=str)[:8000]}"
            )
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={settings.gemini_api_key}",
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=20.0,
            )
            if resp.status_code == 200:
                candidates = resp.json().get("candidates", [])
                if candidates:
                    deterministic["llm_narrative"] = candidates[0]["content"]["parts"][0]["text"]
                    deterministic["provider"] = "gemini+deterministic_facts"
        except Exception:
            pass

    return deterministic
