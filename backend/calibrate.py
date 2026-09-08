"""
Calibrate reconstruction error threshold for LSTM Autoencoder + IFOREST.
Computes RECON threshold (P89) from normal training data.

Usage:
  python calibrate.py                              # honeypot model
  python calibrate.py --dataset csic               # CSIC 2010 model
  python calibrate.py --dataset csic --ae gru      # GRU+CSIC model
"""
import os, argparse
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import numpy as np
import pandas as pd
import joblib
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE, 'models')
MAX_LEN = 50
PERCENTILE = 89

DATASETS = {
    'honeypot': os.path.join(BASE, 'tests', 'data', 'real_traffic.csv'),
    'csic':     os.path.join(BASE, 'tests', 'data', 'csic_normal.csv'),
}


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


def main():
    parser = argparse.ArgumentParser(description='Calibrate recon threshold')
    parser.add_argument('--dataset', default='csic', choices=['honeypot', 'csic'])
    parser.add_argument('--ae', default='lstm', choices=['lstm', 'gru'])
    parser.add_argument('--clf', default='iforest', choices=['iforest', 'ocsvm'])
    args = parser.parse_args()

    suffix = f'{args.dataset}_{args.ae}_{args.clf}'

    print(f"Loading models ({suffix})...")
    tokenizer = joblib.load(os.path.join(MODELS_DIR, f'waf_tokenizer_{suffix}.pkl'))
    ae = load_model(os.path.join(MODELS_DIR, f'{args.ae}_autoencoder_{suffix}.keras'), compile=False)

    print("Loading training data...")
    df = pd.read_csv(DATASETS[args.dataset])
    texts = df['payload'].tolist()
    print(f"Training samples: {len(texts)}")

    print("Computing reconstruction errors...")
    errors = recon_error_batch(ae, tokenizer, texts)
    threshold = float(np.percentile(errors, PERCENTILE))

    print(f"Recon errors on training: min={errors.min():.4f}, max={errors.max():.4f}")
    print(f"P{PERCENTILE} threshold: {threshold:.4f}")

    out = os.path.join(MODELS_DIR, f'recon_threshold_{suffix}.pkl')
    joblib.dump({
        "recon_threshold": threshold,
        "percentile": PERCENTILE,
        "dataset": args.dataset,
    }, out)
    print(f"\nSaved: {out}")


if __name__ == '__main__':
    main()
