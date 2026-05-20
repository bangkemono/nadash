import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import pandas as pd
import joblib
import sys
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences
eff = []

def load_waf_system(ae):
    print("Loading WAF components into memory...")
    # 1. Load the translator
    tokenizer = joblib.load('models/waf_tokenizer.pkl')
    
    # 2. Load the compressor (Encoder)
    autoencoder = load_model(f'models/{ae}_autoencoder.keras')
    encoder = Model(inputs=autoencoder.input, outputs=autoencoder.layers[3].output)
    
    # 3. Load the bouncer
    oc_svm = joblib.load('models/waf_oc_svm.pkl')
    iforest = joblib.load('models/waf_iforest.pkl')
    models = [oc_svm, iforest]
    
    return tokenizer, encoder, models

def check_payload(payload, tokenizer, encoder, model):
    # Step A: Translate and Pad
    seq = tokenizer.texts_to_sequences([payload])
    padded = pad_sequences(seq, maxlen=50, padding='post')
    
    # Step B: Compress
    # verbose=0 stops TensorFlow from printing the progress bar for a single prediction
    compressed = encoder.predict(padded, verbose=0) 
    
    # Step C: Classify (+1 is normal, -1 is anomaly)
    prediction = model.predict(compressed)[0]
    
    if prediction == 1:
        eff.append(1)
        return "\033[92m[OK] Normal Traffic\033[0m" # Green text
    else:
        eff.append(0)
        return "\033[91m[BLOCK] Malicious Anomaly Detected!\033[0m" # Red text

if __name__ == "__main__":
    match sys.argv[-2]:
        case "lstm":
            ae = "lstm"
        case "gru":
            ae = "gru"
        case _:
            ae = "lstm"

    tokenizer, encoder, model = load_waf_system(ae)
    
    print("\n--- Initiating WAF Diagnostics ---\n")
    
    # Test 1: A normal request the model hasn't seen before
    df = pd.read_csv('data/real_traffic.csv')

    match sys.argv[-1]:
        case "svm":
            index = 0
            used = "svm"
        case "iforest":
            index = 1
            used = "iforest"

    for i in range(0, len(df)):
        print(f"Payload: {df['payload'][i]}")
        print(f"Status:  {check_payload(df['payload'][i], tokenizer, encoder, model[index])}\n")

    efficiency = (sum(eff) / len(eff))*100
    print(f"{used} detection efficiency = {efficiency:.2f}%")
