import os
import pandas as pd
import numpy as np
import joblib
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Model, load_model
from tensorflow.keras.layers import Input, LSTM, Dense, Embedding, RepeatVector, TimeDistributed
from sklearn.svm import OneClassSVM

def train():
    df = pd.read_csv('/app/data/real_traffic.csv')
    requests = df['payload'].tolist()
    
    # Step 1: Tokenization
    tokenizer = Tokenizer(char_level=True, lower=True, oov_token='<UNK>')
    tokenizer.fit_on_texts(requests)
    X = pad_sequences(tokenizer.texts_to_sequences(requests), maxlen=50, padding='post')
    vocab_size = len(tokenizer.word_index) + 1

    # Step 2: Autoencoder
    inputs = Input(shape=(50,))
    x = Embedding(vocab_size, 16)(inputs)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    latent = LSTM(64, activation='relu', return_sequences=False)(x)
    x = RepeatVector(50)(latent)
    x = LSTM(64, activation='relu', return_sequences=True)(x)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    outputs = TimeDistributed(Dense(vocab_size, activation='softmax'))(x)
    
    ae = Model(inputs, outputs)
    ae.compile(optimizer='adam', loss='sparse_categorical_crossentropy')
    ae.fit(X, np.expand_dims(X, -1), epochs=50, batch_size=2)
    ae.save('/app/models/waf_autoencoder.keras')

    # Step 3: OC-SVM
    encoder = Model(inputs=ae.input, outputs=ae.layers[3].output)
    compressed = encoder.predict(X)
    oc_svm = OneClassSVM(kernel='rbf', gamma="scale", nu=0.15)
    oc_svm.fit(compressed)
    
    joblib.dump(oc_svm, '/app/models/waf_oc_svm.pkl')
    joblib.dump(tokenizer, '/app/models/waf_tokenizer.pkl')
    print("Models Trained Successfully.")

if __name__ == "__main__": train()

