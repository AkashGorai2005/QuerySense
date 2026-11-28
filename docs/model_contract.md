# QuerySense AI - NLP-to-Flask model handoff (Supabase edition)

Owner: NLP teammate. Consumer: backend developer. Supabase stores the **output**, not the training process.

## Function interface
`predict_category(text: str) -> dict` returns `{"category": "Billing", "model_version": "baseline-v1"}` as an illustrative shape. The backend joins `subject` and `description` with a single space; the NLP teammate must confirm this is exactly how training/inference preprocessing works.

Required: trusted `category_pipeline.joblib` containing the TF-IDF transform + classifier in a single pipeline, exact validated category labels, `model_version`, scikit-learn version, training/test notes, and a model smoke-test script. Never load untrusted `.joblib`/pickle files (loading can execute code). Model training and reported accuracy/precision/recall/F1 happen in the NLP workflow, **not** during ticket submission.

## Backend storage
For each request, save `tickets` plus one `predictions` row (same database transaction). Keep `predicted_category` and `model_version` immutable on later admin review. Admin only modifies `tickets.final_category` and `tickets.status`, with an entry in `ticket_history`. Validate returned category against the agreed label set.

## Mock and failures
While integrating, `CLASSIFIER_MODE=mock` may return a fixed category and `model_version=mock-development`; demo outputs must clearly identify this as simulated. For `CLASSIFIER_MODE=real`, missing/corrupt model or invalid inference must yield a controlled HTTP 503 and **no ticket insert**. Never silently substitute the mock in real mode.
