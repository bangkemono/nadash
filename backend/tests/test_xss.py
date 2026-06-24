import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import joblib
import numpy as np
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

tokenizer = joblib.load('/app/models/waf_tokenizer.pkl')
ae = load_model('/app/models/lstm_autoencoder.keras', compile=False)
encoder = Model(inputs=ae.input, outputs=ae.layers[3].output)
clf = joblib.load('/app/models/waf_iforest.pkl')
data = joblib.load('/app/models/recon_threshold.pkl')

ALPHA = 0.3
payload = 'GET /<script>alert(1)</script> HTTP/1.1'
seq = tokenizer.texts_to_sequences([payload])
X = pad_sequences(seq, maxlen=50, padding='post')

recon = ae.predict(X, verbose=0)
ce = -np.log(np.clip(recon[np.arange(1)[:,None],np.arange(50)[None,:],X], 1e-10, 1.0))
mask = (X != 0).astype(float)
err = float(np.sum(ce*mask) / max(np.sum(mask), 1))
print(f'Recon error: {err:.4f}')

features = encoder.predict(X, verbose=0)
score = float(clf.decision_function(features)[0])
print(f'IFOREST score: {score:.4f}')

if_anom = 1.0 - (score - data['if_min']) / max(data['if_max'] - data['if_min'], 1e-10)
re_norm = (err - data['re_min']) / max(data['re_max'] - data['re_min'], 1e-10)
combined = ALPHA * if_anom + (1 - ALPHA) * re_norm
print(f'Combined: {combined:.4f} (threshold={data["combo_threshold"]:.4f})')
print(f'Detected: {combined > data["combo_threshold"]}')
