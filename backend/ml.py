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
    return 3  # bottleneck layer index (2nd LSTM/GRU with return_sequences=False)


class MLDetector:
    def __init__(self, ae_type: str = "lstm", classifier: str = "iforest"):
        model_dir = os.path.join(os.path.dirname(__file__), "models")

        self.tokenizer = joblib.load(os.path.join(model_dir, "waf_tokenizer.pkl"))

        ae_path = os.path.join(model_dir, f"{ae_type}_autoencoder.keras")
        autoencoder = load_model(ae_path, compile=False)
        encoder_idx = _find_encoder_layer(autoencoder)
        self.encoder = Model(
            inputs=autoencoder.input,
            outputs=autoencoder.layers[encoder_idx].output,
        )

        if classifier == "ocsvm":
            self.clf = joblib.load(os.path.join(model_dir, "waf_oc_svm.pkl"))
        else:
            self.clf = joblib.load(os.path.join(model_dir, "waf_iforest.pkl"))

    def predict(self, payload: str) -> tuple[str, float]:
        seq = self.tokenizer.texts_to_sequences([payload])
        padded = pad_sequences(seq, maxlen=MAX_LEN, padding="post")
        features = self.encoder.predict(padded, verbose=0)
        pred = self.clf.predict(features)[0]
        if pred == -1:
            return "block", 1.0
        return "allow", 0.0

    async def predict_async(self, payload: str) -> tuple[str, float]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(_executor, self.predict, payload)
