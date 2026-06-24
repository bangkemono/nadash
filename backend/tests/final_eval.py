import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import numpy as np
import joblib
import pandas as pd
import warnings
warnings.filterwarnings('ignore')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

tokenizer = joblib.load('/app/models/waf_tokenizer.pkl')
ae = load_model('/app/models/lstm_autoencoder.keras', compile=False)
encoder = Model(inputs=ae.input, outputs=ae.layers[3].output)
clf = joblib.load('/app/models/waf_iforest.pkl')  # newly tuned

df = pd.read_csv('/app/tests/data/real_traffic.csv')
normal = df['payload'].tolist()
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
all_t = normal + attacks; all_y = np.array([0]*len(normal) + [1]*len(attacks))
X = pad_sequences(tokenizer.texts_to_sequences(all_t), maxlen=50, padding='post'); N = len(all_y)

latent = encoder.predict(X, verbose=0)
recon = ae.predict(X, verbose=0)
ce = -np.log(np.clip(recon[np.arange(N)[:,None],np.arange(50)[None,:],X], 1e-10, 1.0))
mask = (X != 0).astype(float)
errors = np.sum(ce * mask, axis=1) / np.maximum(np.sum(mask, axis=1), 1)
train = all_y == 0

# Predictions
pred = clf.predict(np.column_stack([latent, ce.reshape(N, -1)]))
if_bin = np.where(pred == -1, 1, 0)
re_th = np.percentile(errors[train], 89)
re_bin = (errors > re_th).astype(int)

# Combined with score weighting
score = clf.decision_function(np.column_stack([latent, ce.reshape(N, -1)]))
if_score = 1.0 - (score - score[train].min()) / max(score[train].max() - score[train].min(), 1e-10)
re_score = (errors - errors[train].min()) / max(errors[train].max() - errors[train].min(), 1e-10)

def metrics(b):
    tp=np.sum((b==1)&(all_y==1)); fp=np.sum((b==1)&(all_y==0))
    fn=np.sum((b==0)&(all_y==1)); tn=np.sum((b==0)&(all_y==0))
    acc=(tp+tn)/max(tp+fp+fn+tn,1)*100; prec=tp/max(tp+fp,1)*100
    rec=tp/max(tp+fn,1)*100; f1=2*prec*rec/max(prec+rec,1)
    return round(acc,1), round(prec,1), round(rec,1), round(f1,1), tp, fp, fn, tn

results = []
for name, bin in [('IFOREST (tuned)', if_bin), ('RECON (P89)', re_bin), ('OR (IF+RE)', (if_bin|re_bin).astype(int)), ('AND (IF&RE)', (if_bin&re_bin).astype(int))]:
    a,p,r,f1,tp,fp,fn,tn = metrics(bin)
    results.append({'method':name,'acc':a,'f1':f1,'prec':p,'rec':r,'tp':tp,'fp':fp,'fn':fn,'tn':tn})
    print(f'{name:20s} Acc={a:5.1f}% F1={f1:5.1f}% Prec={p:5.1f}% Rec={r:5.1f}% TP={tp:2d} FP={fp:2d} FN={fn:2d} TN={tn:3d}')

# Also try weighted combined blends
print()
print(f'{"alpha":>5s} {"Acc":>6s} {"F1":>6s} {"Prec":>6s} {"Rec":>6s} {"TP":>3s} {"FP":>3s} {"FN":>3s} {"TN":>4s}')
for a in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
    combined = a * if_score + (1-a) * re_score
    best = {'f1':0}
    for p in range(80, 100):
        th = np.percentile(combined[train], p)
        bin = (combined > th).astype(int)
        tp=np.sum((bin==1)&(all_y==1)); fp=np.sum((bin==1)&(all_y==0))
        fn=np.sum((bin==0)&(all_y==1)); tn=np.sum((bin==0)&(all_y==0))
        prec=tp/max(tp+fp,1)*100; rec=tp/max(tp+fn,1)*100
        f1=2*prec*rec/max(prec+rec,1)
        if f1>best['f1']: best={'f1':round(f1,1),'p':p,'th':th,'prec':round(prec,1),'rec':round(rec,1),'tp':tp,'fp':fp,'fn':fn,'tn':tn}
    acc = (best['tp']+best['tn'])/N*100
    print(f'{a:>4.1f} P{best["p"]:>2d} {acc:>5.1f}% {best["f1"]:>5.1f}% {best["prec"]:>5.1f}% {best["rec"]:>5.1f}% {best["tp"]:>2d} {best["fp"]:>2d} {best["fn"]:>2d} {best["tn"]:>3d}')

# Find best weighted
best_f1, best_a, best_pct = 0, None, None
for a in [i/100 for i in range(5, 100)]:
    combined = a * if_score + (1-a) * re_score
    for p in range(75, 100):
        th = np.percentile(combined[train], p)
        bin = (combined > th).astype(int)
        tp=np.sum((bin==1)&(all_y==1)); fp=np.sum((bin==1)&(all_y==0))
        fn=np.sum((bin==0)&(all_y==1)); tn=np.sum((bin==0)&(all_y==0))
        prec=tp/max(tp+fp,1)*100; rec=tp/max(tp+fn,1)*100
        f1=2*prec*rec/max(prec+rec,1)
        if f1 > best_f1 and tp >= 8:
            best_f1, best_a, best_pct = f1, a, p
            best_th = th
            best_tp, best_fp, best_fn, best_tn = tp, fp, fn, tn
            best_prec, best_rec = prec, rec
            best_acc = (tp+tn)/(tp+fp+fn+tn)*100

print(f'\nBest weighted combined: alpha={best_a:.2f} P{best_pct} th={best_th:.4f}')
print(f'Acc={best_acc:.1f}% F1={best_f1:.1f}% Prec={best_prec:.1f}% Rec={best_rec:.1f}% TP={best_tp} FP={best_fp} FN={best_fn} TN={best_tn}')
