import os
import asyncio
from concurrent.futures import ThreadPoolExecutor
import joblib
import numpy as np
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

MAX_LEN = 50
_executor = ThreadPoolExecutor(max_workers=2)


def _find_encoder_layer(model: Model) -> int:
    for i, layer in enumerate(model.layers):
        if layer.name.endswith("_encoder") or ("encoding" in layer.name):
            return i
    return 3


def _compute_ce(recon: np.ndarray, padded: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(
        recon[np.arange(len(padded))[:, None], np.arange(MAX_LEN)[None, :], padded],
        1e-10, 1.0,
    ))


def _recon_error(ce: np.ndarray, padded: np.ndarray) -> float:
    mask = (padded != 0).astype(float)
    per_sample = np.sum(ce * mask, axis=1) / np.maximum(np.sum(mask, axis=1), 1)
    return float(per_sample[0])


class MLDetector:
    def __init__(self, ae_type: str = "lstm", classifier: str = "iforest"):
        model_dir = os.path.join(os.path.dirname(__file__), "models")

        self.tokenizer = joblib.load(os.path.join(model_dir, "waf_tokenizer.pkl"))

        ae_path = os.path.join(model_dir, f"{ae_type}_autoencoder.keras")
        self.autoencoder = load_model(ae_path, compile=False)
        encoder_idx = _find_encoder_layer(self.autoencoder)
        self.encoder = Model(
            inputs=self.autoencoder.input,
            outputs=self.autoencoder.layers[encoder_idx].output,
        )

        if classifier == "ocsvm":
            self.clf = joblib.load(os.path.join(model_dir, "waf_oc_svm.pkl"))
        else:
            self.clf = joblib.load(os.path.join(model_dir, "waf_iforest.pkl"))

        recon_path = os.path.join(model_dir, "recon_threshold.pkl")
        if os.path.exists(recon_path):
            data = joblib.load(recon_path)
            self.recon_threshold = data.get("recon_threshold", 3.2)
        else:
            self.recon_threshold = 3.2

    def predict(self, payload: str) -> tuple[str, float]:
        seq = self.tokenizer.texts_to_sequences([payload])
        padded = pad_sequences(seq, maxlen=MAX_LEN, padding="post")

        recon = self.autoencoder.predict(padded, verbose=0)
        ce = _compute_ce(recon, padded)
        err = _recon_error(ce, padded)
        latent = self.encoder.predict(padded, verbose=0)
        feat = np.column_stack([latent, ce.reshape(1, -1)])
        pred = self.clf.predict(feat)[0]
        is_anomaly = (pred == -1) and (err > self.recon_threshold)

        if is_anomaly:
            return "block", min(err / max(self.recon_threshold, 0.1), 1.0)
        return "allow", 0.0

    async def predict_async(self, payload: str) -> tuple[str, float]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(_executor, self.predict, payload)
