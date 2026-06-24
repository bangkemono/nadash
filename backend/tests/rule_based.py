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
all_t = texts + attacks; all_y = np.array([0]*len(texts) + [1]*len(attacks))
X = pad_sequences(tokenizer.texts_to_sequences(all_t), maxlen=50, padding='post'); N = len(all_y)

features = encoder.predict(X, verbose=0)
scores = clf.decision_function(features)
recon = ae.predict(X, verbose=0)
ce = -np.log(np.clip(recon[np.arange(N)[:,None],np.arange(50)[None,:],X], 1e-10, 1.0))
mask = (X != 0).astype(float)
errors = np.sum(ce*mask,axis=1)/np.maximum(np.sum(mask,axis=1),1)
train = all_y == 0

# Find percentile thresholds
re_th = np.percentile(errors[train], 89)
if_low = np.percentile(scores[train], 30)   # truly anomalous by IFOREST
if_high = np.percentile(scores[train], 92)  # truly normal by IFOREST

def metrics(b):
    tp=np.sum((b==1)&(all_y==1)); fp=np.sum((b==1)&(all_y==0))
    fn=np.sum((b==0)&(all_y==1)); tn=np.sum((b==0)&(all_y==0))
    acc=(tp+tn)/(tp+fp+fn+tn)*100; prec=tp/max(tp+fp,1)*100
    rec=tp/max(tp+fn,1)*100; f1=2*prec*rec/max(prec+rec,1)
    return round(acc,1), round(prec,1), round(rec,1), round(f1,1), tp, fp, fn, tn

# Try different IF thresholds
print(f're_th=P89={re_th:.3f} (fixed for RECON)')
print(f'{"if_high_pct":>10s} {"Acc":>6s} {"F1":>6s} {"Prec":>6s} {"Rec":>6s} {"TP":>3s} {"FP":>3s} {"FN":>3s} {"TN":>4s} | rule')
print('-'*70)

# Rule: BLOCK if (RECON anomaly AND IFOREST not very normal) OR (RECON normal AND IFOREST very anomalous)
for hp in range(75, 100):
    if_high = np.percentile(scores[train], hp)
    rule_bin = ((errors > re_th) & (scores < if_high)).astype(int)
    a,p,r,f1,tp,fp,fn,tn = metrics(rule_bin)
    print(f'P{hp:>3d}={if_high:.4f} {a:>5.1f}% {f1:>5.1f}% {p:>5.1f}% {r:>5.1f}% {tp:>3d} {fp:>3d} {fn:>3d} {tn:>4d} | RECON AND IF<P{hp}')

print()
print('RECON alone:')
a,p,r,f1,tp,fp,fn,tn = metrics((errors > re_th).astype(int))
print(f'           {a:>5.1f}% {f1:>5.1f}% {p:>5.1f}% {r:>5.1f}% {tp:>3d} {fp:>3d} {fn:>3d} {tn:>4d}')

print()
print('IFOREST alone (P30):')
a,p,r,f1,tp,fp,fn,tn = metrics((scores < np.percentile(scores[train], 30)).astype(int))
print(f'           {a:>5.1f}% {f1:>5.1f}% {p:>5.1f}% {r:>5.1f}% {tp:>3d} {fp:>3d} {fn:>3d} {tn:>4d}')

# Also try simpler: block if RECON anomaly AND IFOREST score is not in top P90
print()
print('Best rule: RECON anomaly AND IFOREST < P90')
if_high = np.percentile(scores[train], 90)
bin = ((errors > re_th) & (scores < if_high)).astype(int)
a,p,r,f1,tp,fp,fn,tn = metrics(bin)
print(f'           {a:>5.1f}% {f1:>5.1f}% {p:>5.1f}% {r:>5.1f}% {tp:>3d} {fp:>3d} {fn:>3d} {tn:>4d}')
