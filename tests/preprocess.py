import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
import pandas as pd
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences

def process_text():
    # 1. Load the data
    df = pd.read_csv('../data/normal_traffic.csv')
    requests = df['payload'].tolist()
    
    print(f"Original Request [0]:\n{requests[0]}\n")

    # 2. Initialize the character-level tokenizer
    # lower=True ensures 'G' and 'g' are treated as the same character
    tokenizer = Tokenizer(char_level=True, lower=True)
    tokenizer.fit_on_texts(requests)
    
    # 3. Convert the text into sequences of integers
    sequences = tokenizer.texts_to_sequences(requests)
    print(f"Translated Sequence [0]:\n{sequences[0]}\n")
    
    # 4. Pad the sequences to a fixed length
    # padding='post' means we add zeros to the END of the string
    MAX_LEN = 50 
    padded_data = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')
    
    print(f"Padded Array Shape: {padded_data.shape}")
    print(f"Final Padded Array [0]:\n{padded_data[0]}")

if __name__ == "__main__":
    process_text()
