import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import numpy as np
import pandas as pd
import joblib
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

def load_waf_system():
    print("Loading WAF components into memory...")
    # 1. Load the translator
    tokenizer = joblib.load('../models/waf_tokenizer.pkl')
    
    # 2. Load the compressor (Encoder)
    autoencoder = load_model('../models/waf_autoencoder.keras')
    encoder = Model(inputs=autoencoder.input, outputs=autoencoder.layers[3].output)
    
    # 3. Load the bouncer
    oc_svm = joblib.load('../models/waf_oc_svm.pkl')
    
    return tokenizer, encoder, oc_svm

def check_payload(payload, tokenizer, encoder, oc_svm):
    # Step A: Translate and Pad
    seq = tokenizer.texts_to_sequences([payload])
    padded = pad_sequences(seq, maxlen=50, padding='post')
    
    # Step B: Compress
    # verbose=0 stops TensorFlow from printing the progress bar for a single prediction
    compressed = encoder.predict(padded, verbose=0) 
    
    # Step C: Classify (+1 is normal, -1 is anomaly)
    prediction = oc_svm.predict(compressed)[0]
    
    if prediction == 1:
        return "\033[92m[OK] Normal Traffic\033[0m" # Green text
    else:
        return "\033[91m[BLOCK] Malicious Anomaly Detected!\033[0m" # Red text

if __name__ == "__main__":
    tokenizer, encoder, oc_svm = load_waf_system()
    
    print("\n--- Initiating WAF Diagnostics ---\n")
    
    # Test 1: A normal request the model hasn't seen before
    df = pd.read_csv('../data/real_traffic.csv')
    for i in range(0, len(df)):
        print(f"Payload: {df['payload'][i]}")
        print(f"Status:  {check_payload(df['payload'][i], tokenizer, encoder, oc_svm)}\n")
