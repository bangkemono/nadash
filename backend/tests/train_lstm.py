import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import pandas as pd
import numpy as np
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, Dense, Embedding, RepeatVector, TimeDistributed

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def train_autoencoder():
    print("1. Loading and preprocessing data...")
    df = pd.read_csv(os.path.join(BASE, 'tests', 'data', 'real_traffic.csv'))
    requests = df['payload'].tolist()

    tokenizer = Tokenizer(char_level=True, lower=True)
    tokenizer.fit_on_texts(requests)
    sequences = tokenizer.texts_to_sequences(requests)
    
    MAX_LEN = 50
    X_train = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')
    vocab_size = len(tokenizer.word_index) + 1 

    print(f"Vocab size: {vocab_size}, Input shape: {X_train.shape}")

    print("\n2. Building the LSTM-Autoencoder...")
    inputs = Input(shape=(MAX_LEN,))
    x = Embedding(input_dim=vocab_size, output_dim=16, input_length=MAX_LEN)(inputs)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    latent_space = LSTM(64, activation='relu', return_sequences=False)(x)
    x = RepeatVector(MAX_LEN)(latent_space)
    x = LSTM(64, activation='relu', return_sequences=True)(x)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    outputs = TimeDistributed(Dense(vocab_size, activation='softmax'))(x)

    autoencoder = Model(inputs, outputs)
    autoencoder.compile(optimizer='adam', loss='sparse_categorical_crossentropy')
    autoencoder.summary()

    print("\n3. Training the model...")
    y_train = np.expand_dims(X_train, -1)
    autoencoder.fit(X_train, y_train, epochs=50, batch_size=2)

    print("\n4. Saving the model...")
    out = os.path.join(BASE, 'models', 'lstm_autoencoder.keras')
    autoencoder.save(out)
    print(f"Training complete! Model saved to {out}")

if __name__ == "__main__":
    train_autoencoder()
