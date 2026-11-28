"""Mock classifier first; replacement real model uses same predict_category contract."""
from pathlib import Path
from threading import RLock


class ModelUnavailable(Exception):
    pass


class ClassifierService:
    def __init__(self, mode: str, path: str, version: str, labels: tuple[str, ...]):
        if mode not in ("mock", "real"):
            raise ValueError("CLASSIFIER_MODE must be mock or real")
        self.mode = mode
        self.path = Path(path)
        self.version = version
        self.labels = labels
        self._model = None
        self._lock = RLock()

    def predict_category(self, text: str) -> dict[str, str]:
        if self.mode == "mock":
            # Deliberately NOT a rule-based or trained classification. Never claim this is ML.
            return {"category": self.labels[0], "model_version": "mock-development"}
        with self._lock:
            if self._model is None:
                if not self.path.is_file():
                    raise ModelUnavailable("The NLP model is not available")
                try:
                    import joblib  # installed when NLP teammate delivers model
                    self._model = joblib.load(self.path)
                except Exception as exc:
                    raise ModelUnavailable("The NLP model could not be loaded") from exc
            model = self._model
        try:
            category = str(model.predict([text])[0])
        except Exception as exc:
            raise ModelUnavailable("The NLP model could not classify this query") from exc
        if category not in self.labels:
            raise ModelUnavailable("The NLP model returned an unknown category")
        return {"category": category, "model_version": self.version}
