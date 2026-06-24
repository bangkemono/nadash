import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import numpy as np
import joblib
import pandas as pd
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

tokenizer = joblib.load('/app/models/waf_tokenizer.pkl')
ae = load_model('/app/models/lstm_autoencoder.keras', compile=False)
encoder = Model(inputs=ae.input, outputs=ae.layers[3].output)
clf = joblib.load('/app/models/waf_iforest.pkl')

df = pd.read_csv('/app/tests/data/real_traffic.csv')
texts = df['payload'].tolist()

attacks = [
    "GET /?id=1' OR '1'='1 HTTP/1.1","POST /login?user=admin'-- HTTP/1.1",
    'GET /<script>alert(1)</script> HTTP/1.1',"GET /../../../etc/passwd HTTP/1.1",
    "POST /search?q=<svg onload=alert(1)> HTTP/1.1",'GET /?cmd=;cat /etc/passwd HTTP/1.1',
    "POST /api?data=1 UNION SELECT * FROM users HTTP/1.1","GET /?page=../../../../etc/shadow HTTP/1.1",
    "GET /?id=1 UNION SELECT 1,2,3 HTTP/1.1","POST /api?q=<img src=x onerror=alert(1)> HTTP/1.1",
    "GET /%00../../../boot.ini HTTP/1.1","GET /?id=1; DROP TABLE users HTTP/1.1",
    "POST /login?user=1' OR 1=1-- HTTP/1.1","GET /?page=file:///etc/passwd HTTP/1.1",
    "POST /api?xml=<foo>&xss;</foo> HTTP/1.1","GET /../../../../windows/win.ini HTTP/1.1",
]
all_t = texts + attacks
all_y = np.array([0]*len(texts) + [1]*len(attacks))
X = pad_sequences(tokenizer.texts_to_sequences(all_t), maxlen=50, padding='post')
N = len(all_y)

features = encoder.predict(X, verbose=0)
scores = clf.decision_function(features)
recon = ae.predict(X, verbose=0)
ce = -np.log(np.clip(recon[np.arange(N)[:,None],np.arange(50)[None,:],X], 1e-10, 1.0))
mask = (X != 0).astype(float)
errors = np.sum(ce*mask,axis=1)/np.maximum(np.sum(mask,axis=1),1)

train = all_y == 0
re_th = np.percentile(errors[train], 89)
re_bin = (errors > re_th).astype(int)

# Check the false positives from RECON
fp_idx = np.where((re_bin == 1) & (all_y == 0))[0]
print(f'RECON false positives: {len(fp_idx)} samples')
print(f'IFOREST scores for these FP samples:')
for i in fp_idx:
    print(f'  sample[{i}] error={errors[i]:.3f} iforest_score={scores[i]:.4f} (P{np.sum(scores[train]<scores[i])/np.sum(train)*100:.0f})')
print(f'\nAll normal IFOREST scores: min={scores[train].min():.4f} mean={scores[train].mean():.4f} max={scores[train].max():.4f}')
print(f'\nIFOREST scores for actual attacks:')
for i, idx in enumerate(np.where(all_y == 1)[0]):
    print(f'  attack[{i}] error={errors[idx]:.3f} iforest_score={scores[idx]:.4f} (P{np.sum(scores[train]<scores[idx])/np.sum(train)*100:.0f})')
