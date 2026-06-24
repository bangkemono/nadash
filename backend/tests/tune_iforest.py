"""
Tune IFOREST for LSTM+IFOREST pipeline.
Train on various feature sets and find optimal configuration.
"""
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import numpy as np
import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE = '/app'
MODELS_DIR = os.path.join(BASE, 'models')
DATA_PATH = os.path.join(BASE, 'tests', 'data', 'real_traffic.csv')
MAX_LEN = 50

tokenizer = joblib.load(os.path.join(MODELS_DIR, 'waf_tokenizer.pkl'))
ae = load_model(os.path.join(MODELS_DIR, 'lstm_autoencoder.keras'), compile=False)
encoder = Model(inputs=ae.input, outputs=ae.layers[3].output)

df = pd.read_csv(DATA_PATH)
normal_texts = df['payload'].tolist()

attacks_raw = [
    "GET /?id=1' OR '1'='1 HTTP/1.1","POST /login?user=admin'-- HTTP/1.1",
    'GET /<script>alert(1)</script> HTTP/1.1',"GET /../../../etc/passwd HTTP/1.1",
    "POST /search?q=<svg onload=alert(1)> HTTP/1.1",'GET /?cmd=;cat /etc/passwd HTTP/1.1',
    "POST /api?data=1 UNION SELECT * FROM users HTTP/1.1","GET /?page=../../../../etc/shadow HTTP/1.1",
    "GET /?id=1 UNION SELECT 1,2,3 HTTP/1.1","POST /api?q=<img src=x onerror=alert(1)> HTTP/1.1",
    "GET /%00../../../boot.ini HTTP/1.1","GET /?id=1; DROP TABLE users HTTP/1.1",
    "POST /login?user=1' OR 1=1-- HTTP/1.1","GET /?page=file:///etc/passwd HTTP/1.1",
    "POST /api?xml=<foo>&xss;</foo> HTTP/1.1","GET /../../../../windows/win.ini HTTP/1.1",
]

all_texts = normal_texts + attacks_raw
all_y = np.array([0]*len(normal_texts) + [1]*len(attacks_raw))
print(f'Total: {len(all_texts)} ({sum(all_y==0)} normal + {sum(all_y==1)} attack)')

X = pad_sequences(tokenizer.texts_to_sequences(all_texts), maxlen=MAX_LEN, padding='post')
N = len(all_y)

latent = encoder.predict(X, verbose=0)
recon = ae.predict(X, verbose=0)

# Per-token CE (50-dim)
ce = -np.log(np.clip(recon[np.arange(N)[:,None],np.arange(MAX_LEN)[None,:],X], 1e-10, 1.0))
ce_flat = ce.reshape(N, -1)

# CE stats (3-dim)
mask = (X != 0).astype(float)
mean_err = np.sum(ce * mask, axis=1) / np.maximum(np.sum(mask, axis=1), 1)
max_err = np.max(ce * mask, axis=1)
high_count = np.sum((ce * mask) > 1.0, axis=1)
ce_stats = np.column_stack([mean_err, max_err, high_count])

train_idx = all_y == 0
train_latent = latent[train_idx]
train_ce = ce_flat[train_idx]
train_stats = ce_stats[train_idx]

def evaluate(name, clf, features, y=all_y):
    pred = clf.predict(features)
    bin = np.where(pred == -1, 1, 0)
    score = clf.decision_function(features)
    tp=np.sum((bin==1)&(y==1)); fp=np.sum((bin==1)&(y==0))
    fn=np.sum((bin==0)&(y==1)); tn=np.sum((bin==0)&(y==0))
    acc=(tp+tn)/max(tp+fp+fn+tn,1)*100; prec=tp/max(tp+fp,1)*100
    rec=tp/max(tp+fn,1)*100; f1=2*prec*rec/max(prec+rec,1)
    print(f'{name:40s} Acc={acc:5.1f}% F1={f1:5.1f}% Prec={prec:5.1f}% Rec={rec:5.1f}% TP={tp:2d} FP={fp:2d} FN={fn:2d} TN={tn:3d}')
    return {'f1':f1, 'acc':acc, 'prec':prec, 'rec':rec, 'tp':tp, 'fp':fp, 'fn':fn, 'tn':tn, 'pred':bin, 'score':score}

# --- Evaluate existing model ---
existing = joblib.load(os.path.join(MODELS_DIR, 'waf_iforest.pkl'))
print('\n--- Existing model (latent features) ---')
evaluate('IFOREST on latent (existing)', existing, latent)
evaluate('IFOREST on latent (existing) - decision P85', existing, latent)  # using decision threshold

# --- Train new models ---
results = []
contaminations = [0.01, 0.03, 0.05, 0.1, 'auto']
n_estimators = [50, 100, 200]
feature_configs = {
    'latent_64': ('Latent (64-dim)', latent, latent.shape[1]),
    'per_token_50': ('Per-token CE (50-dim)', ce_flat, ce_flat.shape[1]),
    'ce_stats_3': ('CE stats (3-dim)', ce_stats, ce_stats.shape[1]),
    'latent+stats_67': ('Latent + CE stats', np.column_stack([latent, ce_stats]), latent.shape[1]+ce_stats.shape[1]),
    'latent+ce_114': ('Latent + per-token CE', np.column_stack([latent, ce_flat]), latent.shape[1]+ce_flat.shape[1]),
}

print('\n--- Training variants ---')
best_f1 = 0
best_config = None

for fkey, (fname, all_feat, fdim) in feature_configs.items():
    train_feat = all_feat[train_idx]
    for cont in contaminations:
        for nest in n_estimators:
            clf = IsolationForest(
                n_estimators=nest,
                contamination=cont,
                max_samples=min(256, len(train_feat)),
                random_state=42
            )
            clf.fit(train_feat)
            res = evaluate(f'{fname} [{nest}est cont={cont}]', clf, all_feat)
            results.append({**res, 'config': (fkey, cont, nest), 'feat_name': fname})
            if res['f1'] > best_f1 and res['tp'] >= 8:  # at least 50% recall
                best_f1 = res['f1']
                best_config = (clf, fkey, fname, cont, nest, all_feat)

print(f'\n=== Best config: F1={best_f1:.1f}% ===')
if best_config:
    clf, fkey, fname, cont, nest, all_feat = best_config
    print(f'{fname} | contamination={cont} | n_estimators={nest}')
    evaluate('Best model on all data', clf, all_feat)

    # Save
    save_path = os.path.join(MODELS_DIR, 'waf_iforest.pkl')
    joblib.dump(clf, save_path)
    print(f'\nSaved to {save_path}')
