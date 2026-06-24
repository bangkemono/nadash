"""
Calibrate reconstruction error threshold for LSTM Autoencoder + IFOREST.
Computes RECON threshold (P89) from normal training data.
"""
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import numpy as np
import pandas as pd
import joblib
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE, 'models')
DATA_PATH = os.path.join(BASE, 'tests', 'data', 'real_traffic.csv')
MAX_LEN = 50
PERCENTILE = 89

def recon_error_batch(model, tokenizer, texts):
    seqs = tokenizer.texts_to_sequences(texts)
    X = pad_sequences(seqs, maxlen=MAX_LEN, padding='post')
    recon = model.predict(X, verbose=0)
    ce = -np.log(np.clip(
        recon[np.arange(len(X))[:, None], np.arange(MAX_LEN)[None, :], X],
        1e-10, 1.0,
    ))
    mask = (X != 0).astype(float)
    return np.sum(ce * mask, axis=1) / np.maximum(np.sum(mask, axis=1), 1)

print("Loading models...")
tokenizer = joblib.load(os.path.join(MODELS_DIR, 'waf_tokenizer.pkl'))
ae = load_model(os.path.join(MODELS_DIR, 'lstm_autoencoder.keras'), compile=False)

print("Loading training data...")
df = pd.read_csv(DATA_PATH)
texts = df['payload'].tolist()
print(f"Training samples: {len(texts)}")

print("Computing reconstruction errors...")
errors = recon_error_batch(ae, tokenizer, texts)
threshold = float(np.percentile(errors, PERCENTILE))

print(f"Recon errors on training: min={errors.min():.4f}, max={errors.max():.4f}")
print(f"P{PERCENTILE} threshold: {threshold:.4f}")

joblib.dump({
    "recon_threshold": threshold,
    "percentile": PERCENTILE,
}, os.path.join(MODELS_DIR, "recon_threshold.pkl"))
print(f"\nSaved to models/recon_threshold.pkl")
