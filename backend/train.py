#!/usr/bin/env python3
"""
Train the full WAF detection pipeline:
  Autoencoder (LSTM or GRU) + Classifier (Isolation Forest or One-Class SVM)

Usage:
  python train.py                          # default: honeypot (113 samples), LSTM+IF
  python train.py --dataset csic           # CSIC 2010 (36000 samples), LSTM+IF
  python train.py gru                      # GRU+IF on honeypot
  python train.py --dataset csic gru       # GRU+IF on CSIC 2010
  python train.py --dataset csic lstm ocsvm
"""

import os, argparse
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import numpy as np
import pandas as pd
import joblib
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, GRU, Dense, Embedding, RepeatVector, TimeDistributed
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM

BASE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE, 'models')
MAX_LEN = 50

DATASETS = {
    'honeypot': os.path.join(BASE, 'tests', 'data', 'real_traffic.csv'),
    'csic':     os.path.join(BASE, 'tests', 'data', 'csic_normal.csv'),
}


def build_autoencoder(vocab_size, cell_type):
    inputs = Input(shape=(MAX_LEN,))
    x = Embedding(input_dim=vocab_size, output_dim=16, input_length=MAX_LEN)(inputs)
    Cell = LSTM if cell_type == 'lstm' else GRU
    x = Cell(128, activation='relu', return_sequences=True)(x)
    latent = Cell(64, activation='relu', return_sequences=False, name='bottleneck_encoder')(x)
    x = RepeatVector(MAX_LEN)(latent)
    x = Cell(64, activation='relu', return_sequences=True)(x)
    x = Cell(128, activation='relu', return_sequences=True)(x)
    outputs = TimeDistributed(Dense(vocab_size, activation='softmax'))(x)
    model = Model(inputs, outputs)
    model.compile(optimizer='adam', loss='sparse_categorical_crossentropy')
    encoder = Model(inputs=model.input, outputs=model.layers[3].output)
    return model, encoder


def main():
    parser = argparse.ArgumentParser(description='Train WAF ML pipeline')
    parser.add_argument('--dataset', default='csic', choices=['honeypot', 'csic'],
                        help='Training dataset (default: csic)')
    parser.add_argument('ae', nargs='?', default='lstm', choices=['lstm', 'gru'])
    parser.add_argument('clf', nargs='?', default='iforest', choices=['iforest', 'ocsvm'])
    args = parser.parse_args()

    data_path = DATASETS[args.dataset]
    suffix = f'{args.dataset}_{args.ae}_{args.clf}'

    print(f"Dataset   : {args.dataset} ({data_path})")
    print(f"Pipeline  : {args.ae.upper()} AE + {args.clf.upper()}")
    print(f"Artifacts : models/*_{suffix}.*")

    # 1. Load & preprocess
    print("\n[1/5] Loading and preprocessing data...")
    df = pd.read_csv(data_path)
    requests = df['payload'].tolist()
    tokenizer = Tokenizer(char_level=True, lower=True)
    tokenizer.fit_on_texts(requests)
    sequences = tokenizer.texts_to_sequences(requests)
    X_train = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')
    vocab_size = len(tokenizer.word_index) + 1
    print(f"  {len(requests)} samples, vocab size: {vocab_size}")

    # 2. Train autoencoder
    print(f"\n[2/5] Training {args.ae.upper()} autoencoder...")
    ae_model, encoder = build_autoencoder(vocab_size, args.ae)
    y_train = np.expand_dims(X_train, -1)
    ae_model.fit(X_train, y_train, epochs=50, batch_size=2, verbose=2)

    ae_path = os.path.join(MODELS_DIR, f'{args.ae}_autoencoder_{suffix}.keras')
    ae_model.save(ae_path)
    print(f"  Saved: {ae_path}")

    # 3. Encode
    print("\n[3/5] Encoding features...")
    features = encoder.predict(X_train, verbose=0)
    print(f"  Latent shape: {features.shape}")

    # 4. Train classifier
    print(f"\n[4/5] Training {args.clf.upper()}...")
    if args.clf == 'iforest':
        clf = IsolationForest(max_samples=100, random_state=1111, contamination=0.05, n_estimators=100, n_jobs=-1)
    else:
        clf = OneClassSVM(kernel='rbf', gamma='scale', nu=0.15)
    clf.fit(features)

    clf_path = os.path.join(MODELS_DIR, f'waf_{args.clf}_{suffix}.pkl')
    joblib.dump(clf, clf_path)
    print(f"  Saved: {clf_path}")

    # 5. Save tokenizer
    print("\n[5/5] Saving tokenizer...")
    tok_path = os.path.join(MODELS_DIR, f'waf_tokenizer_{suffix}.pkl')
    joblib.dump(tokenizer, tok_path)
    print(f"  Saved: {tok_path}")

    # Quick eval
    preds = clf.predict(features)
    normal_rate = (np.sum(preds == 1) / len(preds)) * 100
    print(f"\n  Training data classified as normal: {normal_rate:.1f}%")
    print(f"\nDone. Artifacts: {suffix}")
    print("Restart backend after copying models to production names or update .env.")


if __name__ == '__main__':
    main()
