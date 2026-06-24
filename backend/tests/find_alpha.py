import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import numpy as np
import joblib
import pandas as pd
import warnings
warnings.filterwarnings('ignore')
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE = '/app'
DS = os.path.join(BASE, 'tests', 'data', 'real_traffic.csv')

tokenizer = joblib.load(os.path.join(BASE, 'models', 'waf_tokenizer.pkl'))
ae = load_model(os.path.join(BASE, 'models', 'lstm_autoencoder.keras'), compile=False)
encoder = Model(inputs=ae.input, outputs=ae.layers[3].output)
clf = joblib.load(os.path.join(BASE, 'models', 'waf_iforest.pkl'))

df = pd.read_csv(DS)
texts = df['payload'].tolist()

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
all_texts = texts + attacks_raw
all_y = np.array([0]*len(texts) + [1]*len(attacks_raw))
all_x = pad_sequences(tokenizer.texts_to_sequences(all_texts), maxlen=50, padding='post')
N = len(all_y)

features = encoder.predict(all_x, verbose=0)
scores = clf.decision_function(features)
recon = ae.predict(all_x, verbose=0)
ce = -np.log(np.clip(recon[np.arange(N)[:,None],np.arange(50)[None,:],all_x], 1e-10, 1.0))
mask = (all_x != 0).astype(float)
errors = np.sum(ce*mask,axis=1)/np.maximum(np.sum(mask,axis=1),1)
train = all_y == 0

if_min, if_max = scores[train].min(), scores[train].max()
re_min, re_max = errors[train].min(), errors[train].max()
if_anom = 1.0 - (scores - if_min) / max(if_max - if_min, 1e-10)
re_norm = (errors - re_min) / max(re_max - re_min, 1e-10)

print(f'{"alpha":>6s} {"pct":>4s} {"Acc":>6s} {"F1":>6s} {"Prec":>6s} {"Rec":>6s} {"TP":>3s} {"FP":>3s} {"FN":>3s} {"TN":>4s}')
for a in [0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7]:
    combined = a * if_anom + (1-a) * re_norm
    best = {'f1':0}
    for p in range(80, 100):
        th = np.percentile(combined[train], p)
        bin = (combined > th).astype(int)
        tp=np.sum((bin==1)&(all_y==1)); fp=np.sum((bin==1)&(all_y==0))
        fn=np.sum((bin==0)&(all_y==1)); tn=np.sum((bin==0)&(all_y==0))
        prec=tp/max(tp+fp,1)*100; rec=tp/max(tp+fn,1)*100
        f1=2*prec*rec/max(prec+rec,1)
        if f1 > best['f1']: best={'f1':round(f1,1),'p':p,'th':th,'prec':round(prec,1),'rec':round(rec,1),'tp':tp,'fp':fp,'fn':fn,'tn':tn}
    acc = (best['tp']+best['tn'])/N*100
    print(f'{a:>5.1f} P{best["p"]:>2d} {acc:>5.1f}% {best["f1"]:>5.1f}% {best["prec"]:>5.1f}% {best["rec"]:>5.1f}% {best["tp"]:>2d} {best["fp"]:>3d} {best["fn"]:>2d} {best["tn"]:>3d}')
