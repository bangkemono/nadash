import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, GRU, Dense, Embedding, RepeatVector, TimeDistributed
from sklearn.svm import OneClassSVM
from sklearn.ensemble import IsolationForest

MAX_LEN = 50

def load_and_preprocess(filepath='data/real_traffic.csv'):
    print("[*] Loading and preprocessing data...")
    if not os.path.exists(filepath):
        # Fallback dummy data if file is missing
        print(f"File {filepath} not found. Generating dummy payload data for demonstration.")
        requests = ["GET / HTTP/1.1"] * 50 + ["POST /login HTTP/1.1"] * 50
    else:
        df = pd.read_csv(filepath)
        requests = df['payload'].tolist()

    tokenizer = Tokenizer(char_level=True, lower=True)
    tokenizer.fit_on_texts(requests)
    sequences = tokenizer.texts_to_sequences(requests)
    
    X_train = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')
    vocab_size = len(tokenizer.word_index) + 1
    
    return X_train, vocab_size, tokenizer, requests

def build_lstm_autoencoder(vocab_size):
    inputs = Input(shape=(MAX_LEN,))
    x = Embedding(input_dim=vocab_size, output_dim=16, input_length=MAX_LEN)(inputs)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    latent_space = LSTM(64, activation='relu', return_sequences=False)(x)
    
    x = RepeatVector(MAX_LEN)(latent_space)
    x = LSTM(64, activation='relu', return_sequences=True)(x)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    outputs = TimeDistributed(Dense(vocab_size, activation='softmax'))(x)
    
    model = Model(inputs, outputs)
    model.compile(optimizer='adam', loss='sparse_categorical_crossentropy')
    
    # Extract the encoder logic (Up to the bottleneck)
    encoder = Model(inputs=model.input, outputs=model.layers[3].output)
    return model, encoder

def build_gru_autoencoder(vocab_size):
    inputs = Input(shape=(MAX_LEN,))
    x = Embedding(input_dim=vocab_size, output_dim=16, input_length=MAX_LEN)(inputs)
    x = GRU(128, activation='relu', return_sequences=True)(x)
    latent_space = GRU(64, activation='relu', return_sequences=False)(x)
    
    x = RepeatVector(MAX_LEN)(latent_space)
    x = GRU(64, activation='relu', return_sequences=True)(x)
    x = GRU(128, activation='relu', return_sequences=True)(x)
    outputs = TimeDistributed(Dense(vocab_size, activation='softmax'))(x)
    
    model = Model(inputs, outputs)
    model.compile(optimizer='adam', loss='sparse_categorical_crossentropy')
    
    encoder = Model(inputs=model.input, outputs=model.layers[3].output)
    return model, encoder

def train_and_evaluate():
    X_train, vocab_size, tokenizer, raw_requests = load_and_preprocess('data/real_traffic.csv')
    y_train = np.expand_dims(X_train, -1)
    
    results = {}

    print("\n--- 1. Training Autoencoders ---")
    
    # Train LSTM
    lstm_ae, lstm_enc = build_lstm_autoencoder(vocab_size)
    start = time.time()
    lstm_ae.fit(X_train, y_train, epochs=5, batch_size=32, verbose=0)
    lstm_train_time = time.time() - start
    
    # Train GRU
    gru_ae, gru_enc = build_gru_autoencoder(vocab_size)
    start = time.time()
    gru_ae.fit(X_train, y_train, epochs=5, batch_size=32, verbose=0)
    gru_train_time = time.time() - start

    print("\n--- 2. Compressing Sequences (Latent Space Extraction) ---")
    start = time.time()
    lstm_features = lstm_enc.predict(X_train, verbose=0)
    lstm_infer_time = time.time() - start

    start = time.time()
    gru_features = gru_enc.predict(X_train, verbose=0)
    gru_infer_time = time.time() - start

    print("\n--- 3. Training Anomaly Classifiers (OC-SVM & I-Forest) ---")
    classifiers = {
        "LSTM + OC-SVM": (OneClassSVM(nu=0.01, kernel="rbf", gamma=0.1), lstm_features, lstm_infer_time),
        "LSTM + I-Forest": (IsolationForest(contamination=0.01, random_state=42), lstm_features, lstm_infer_time),
        "GRU + OC-SVM": (OneClassSVM(nu=0.01, kernel="rbf", gamma=0.1), gru_features, gru_infer_time),
        "GRU + I-Forest": (IsolationForest(contamination=0.01, random_state=42), gru_features, gru_infer_time)
    }

    metrics = []

    for name, (clf, features, ae_infer_time) in classifiers.items():
        # Timing classification training
        start = time.time()
        clf.fit(features)
        clf_train_time = time.time() - start
        
        # Timing Classification Inference
        start = time.time()
        preds = clf.predict(features)
        clf_infer_time = time.time() - start
        
        # Efficiency Metric: Since this is purely normal traffic, efficiency == correctly predicted normal queries
        efficiency = (np.sum(preds == 1) / len(preds)) * 100
        
        total_train_time = clf_train_time + (lstm_train_time if "LSTM" in name else gru_train_time)
        total_infer_time = clf_infer_time + ae_infer_time

        metrics.append({
            "Pipeline": name,
            "Total Train Time (s)": total_train_time,
            "Inference Time (s)": total_infer_time,
            "Efficiency (%)": efficiency
        })

    df_metrics = pd.DataFrame(metrics)
    print("\n--- 4. Summary of Computational Efficiency ---")
    print(df_metrics.to_string(index=False))
    
    plot_metrics(df_metrics)


def plot_metrics(df):
    print("\n[*] Generating Plots...")
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    # 1. Training Time 
    axes[0].bar(df['Pipeline'], df['Total Train Time (s)'], color=['blue', 'lightblue', 'green', 'lightgreen'])
    axes[0].set_title('Total Training Time (seconds)')
    axes[0].set_ylabel('Time (s)')
    axes[0].tick_params(axis='x', rotation=45)

    # 2. Inference Time
    axes[1].bar(df['Pipeline'], df['Inference Time (s)'], color=['blue', 'lightblue', 'green', 'lightgreen'])
    axes[1].set_title('Batch Inference Time (seconds)')
    axes[1].set_ylabel('Time (s)')
    axes[1].tick_params(axis='x', rotation=45)

    # 3. Efficiency
    axes[2].bar(df['Pipeline'], df['Efficiency (%)'], color=['blue', 'lightblue', 'green', 'lightgreen'])
    axes[2].set_title('Traffic Detection Efficiency (True Positive Rate)')
    axes[2].set_ylabel('Efficiency (%)')
    axes[2].set_ylim([0, 110])
    axes[2].tick_params(axis='x', rotation=45)

    plt.tight_layout()
    plt.savefig('waf_performance_analysis.png')
    print("Plot saved as 'waf_performance_analysis.png'")

if __name__ == "__main__":
    train_and_evaluate()
