import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import pandas as pd
import joblib
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import load_model, Model
from sklearn.svm import OneClassSVM

def train_anomaly_detector():
    print("1. Re-loading data and preprocessing...")
    df = pd.read_csv('../data/real_traffic.csv')
    requests = df['payload'].tolist()

    tokenizer = Tokenizer(char_level=True, lower=True)
    tokenizer.fit_on_texts(requests)
    sequences = tokenizer.texts_to_sequences(requests)
    
    MAX_LEN = 50
    X_train = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')

    print("\n2. Loading the trained Autoencoder...")
    # Load the full model we saved in Step 4
    autoencoder = load_model('../models/waf_autoencoder.keras')
    
    # We only want the Encoder part. 
    # Layer 0 is Input, 1 is Embedding, 2 is LSTM(16), 3 is LSTM(8) (the bottleneck)
    encoder_output = autoencoder.layers[3].output
    encoder = Model(inputs=autoencoder.input, outputs=encoder_output)

    print("\n3. Compressing the HTTP requests...")
    # This turns our 50-character padded arrays into tight 8-dimensional vectors
    compressed_features = encoder.predict(X_train)
    print(f"Compressed shape: {compressed_features.shape}")

    print("\n4. Training the One-Class SVM...")
    # Using the hyperparameters suggested by the Elsayed paper
    oc_svm = OneClassSVM(kernel='rbf', gamma="scale", nu=0.15)
    oc_svm.fit(compressed_features)

    print("\n5. Saving the Anomaly Detector and Tokenizer...")
    joblib.dump(oc_svm, '../models/waf_oc_svm.pkl')
    
    # We also need to save the tokenizer so our FastAPI app knows the exact character mapping
    joblib.dump(tokenizer, '../models/waf_tokenizer.pkl')
    
    print("Success! All models are saved and ready for production inference.")

if __name__ == "__main__":
    train_anomaly_detector()
