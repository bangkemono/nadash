import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import sys
import pandas as pd
import joblib
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import load_model, Model
from sklearn.ensemble import IsolationForest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def train_anomaly_detector():
    print("1. Re-loading data and preprocessing...")
    df = pd.read_csv(os.path.join(BASE, 'tests', 'data', 'real_traffic.csv'))
    requests = df['payload'].tolist()

    tokenizer = Tokenizer(char_level=True, lower=True)
    tokenizer.fit_on_texts(requests)
    sequences = tokenizer.texts_to_sequences(requests)
    
    MAX_LEN = 50
    X_train = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')

    ae_type = sys.argv[1] if len(sys.argv) > 1 else "lstm"

    print(f"\n2. Loading the trained {ae_type.upper()} Autoencoder...")
    ae_path = os.path.join(BASE, 'models', f'{ae_type}_autoencoder.keras')
    autoencoder = load_model(ae_path, compile=False)
    
    encoder_output = autoencoder.layers[3].output
    encoder = Model(inputs=autoencoder.input, outputs=encoder_output)

    print("\n3. Compressing the HTTP requests...")
    compressed_features = encoder.predict(X_train)
    print(f"Compressed shape: {compressed_features.shape}")

    print("\n4. Training the Isolation Forest...")
    iforest = IsolationForest(max_samples=100, random_state=1111, contamination=0.05, max_features=1.0, n_estimators=100, verbose=1, n_jobs=-1)
    iforest.fit(compressed_features)

    print("\n5. Saving the Anomaly Detector and Tokenizer...")
    joblib.dump(iforest, os.path.join(BASE, 'models', 'waf_iforest.pkl'))
    joblib.dump(tokenizer, os.path.join(BASE, 'models', 'waf_tokenizer.pkl'))
    
    print("Success! All models are saved and ready for production inference.")

if __name__ == "__main__":
    train_anomaly_detector()
