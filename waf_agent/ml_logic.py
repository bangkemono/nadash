import os
import joblib
import numpy as np
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

MAX_LEN = 50

def load_waf_components():
    try:
        tokenizer = joblib.load('/app/models/waf_tokenizer.pkl')
        autoencoder = load_model('/app/models/waf_autoencoder.keras')
        # Extract encoder part (layer index 3 as per your train_svm.py)
        encoder = Model(inputs=autoencoder.input, outputs=autoencoder.layers[3].output)
        oc_svm = joblib.load('/app/models/waf_oc_svm.pkl')
        return tokenizer, encoder, oc_svm
    except Exception as e:
        print(f"Model loading failed: {e}")
        return None, None, None

def is_malicious(payload, tokenizer, encoder, oc_svm):
    if not tokenizer: return False
    seq = tokenizer.texts_to_sequences([payload])
    padded = pad_sequences(seq, maxlen=MAX_LEN, padding='post')
    compressed = encoder.predict(padded, verbose=0) 
    prediction = oc_svm.predict(compressed)[0] # +1 normal, -1 anomaly
    return prediction == -1
