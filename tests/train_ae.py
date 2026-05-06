import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # Silences the C++ CUDA/AVX warnings

import pandas as pd
import numpy as np
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, Dense, Embedding, RepeatVector, TimeDistributed

def train_autoencoder():
    print("1. Loading and preprocessing data...")
    df = pd.read_csv('../data/real_traffic.csv')
    requests = df['payload'].tolist()

    # Tokenize and pad just like Step 3
    tokenizer = Tokenizer(char_level=True, lower=True)
    tokenizer.fit_on_texts(requests)
    sequences = tokenizer.texts_to_sequences(requests)
    
    MAX_LEN = 50
    X_train = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')
    vocab_size = len(tokenizer.word_index) + 1 

    print(f"Vocab size: {vocab_size}, Input shape: {X_train.shape}")

    print("\n2. Building the LSTM-Autoencoder...")
    inputs = Input(shape=(MAX_LEN,))
    
    # 2a. Embedding Layer: Translates your integers into dense math vectors
    x = Embedding(input_dim=vocab_size, output_dim=16, input_length=MAX_LEN)(inputs)
    
    # 2b. ENCODER: Compresses the sequence down to 8 dimensions (the bottleneck)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    latent_space = LSTM(64, activation='relu', return_sequences=False)(x)
    
    # 2c. DECODER: Attempts to rebuild the sequence from the 8-dimension bottleneck
    x = RepeatVector(MAX_LEN)(latent_space)
    x = LSTM(64, activation='relu', return_sequences=True)(x)
    x = LSTM(128, activation='relu', return_sequences=True)(x)
    
    # 2d. OUTPUT: Predicts the exact character at every single position
    outputs = TimeDistributed(Dense(vocab_size, activation='softmax'))(x)

    # Compile the model engine
    autoencoder = Model(inputs, outputs)
    autoencoder.compile(optimizer='adam', loss='sparse_categorical_crossentropy')
    
    # Print the architectural blueprint to the terminal
    autoencoder.summary()

    print("\n3. Training the model...")
    # np.expand_dims is required because the loss function expects a 3D target array
    y_train = np.expand_dims(X_train, -1)
    
    # Train for 50 cycles (epochs)
    autoencoder.fit(X_train, y_train, epochs=50, batch_size=2)

    print("\n4. Saving the model...")
    autoencoder.save('../models/waf_autoencoder.keras')
    print("Training complete! Model saved to models/waf_autoencoder.keras")

if __name__ == "__main__":
    train_autoencoder()
