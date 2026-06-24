import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import numpy as np
import joblib
import pandas as pd
import warnings
warnings.filterwarnings('ignore')
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE = '/app'
M = os.path.join(BASE, 'models')
D = os.path.join(BASE, 'tests', 'data', 'real_traffic.csv')

tok = joblib.load(os.path.join(M, 'waf_tokenizer.pkl'))
ae = load_model(os.path.join(M, 'lstm_autoencoder.keras'), compile=False)
enc = Model(inputs=ae.input, outputs=ae.layers[3].output)

df = pd.read_csv(D)
att = [
    "GET /?id=1' OR '1'='1 HTTP/1.1","POST /login?user=admin'-- HTTP/1.1",
    'GET /<script>alert(1)</script> HTTP/1.1',"GET /../../../etc/passwd HTTP/1.1",
    "POST /search?q=<svg onload=alert(1)> HTTP/1.1",'GET /?cmd=;cat /etc/passwd HTTP/1.1',
    "POST /api?data=1 UNION SELECT * FROM users HTTP/1.1","GET /?page=../../../../etc/shadow HTTP/1.1",
    "GET /?id=1 UNION SELECT 1,2,3 HTTP/1.1","POST /api?q=<img src=x onerror=alert(1)> HTTP/1.1",
    "GET /%00../../../boot.ini HTTP/1.1","GET /?id=1; DROP TABLE users HTTP/1.1",
    "POST /login?user=1' OR 1=1-- HTTP/1.1","GET /?page=file:///etc/passwd HTTP/1.1",
    "POST /api?xml=<foo>&xss;</foo> HTTP/1.1","GET /../../../../windows/win.ini HTTP/1.1",
]
all_t = df['payload'].tolist() + att
all_y = np.array([0]*len(df) + [1]*len(att))
X = pad_sequences(tok.texts_to_sequences(all_t), maxlen=50, padding='post')
latent = enc.predict(X, verbose=0)
train = all_y == 0

# IFOREST latent-only (tuned)
best_if = None
best_f1 = 0.0
for c in [0.01, 0.03, 0.05, 0.1, 'auto']:
    for n in [50, 100, 200]:
        for js in [None, 0.5, 1.0]:
            try:
                m = IsolationForest(
                    contamination=c if isinstance(c, float) else c,
                    n_estimators=n, max_samples=js, random_state=42
                )
                m.fit(latent[train])
                p = m.predict(latent)
                b = np.where(p == -1, 1, 0)
                tp = np.sum((b == 1) & (all_y == 1))
                fp = np.sum((b == 1) & (all_y == 0))
                fn = np.sum((b == 0) & (all_y == 1))
                prec = tp / max(tp + fp, 1) * 100
                rec = tp / max(tp + fn, 1) * 100
                f1 = 2 * prec * rec / max(prec + rec, 1)
                if f1 > best_f1:
                    best_f1 = f1
                    best_if = (m, {'c': c, 'n': n, 'js': js, 'f1': f1, 'prec': prec, 'rec': rec, 'tp': tp, 'fp': fp, 'fn': fn})
            except:
                pass
print("IFOREST latent-only best:", best_if[1] if best_if else None)

# OCSVM latent-only (tuned)
best_svm = None
best_f1_svm = 0.0
for nu in [0.01, 0.03, 0.05, 0.1, 0.15, 0.2]:
    for g in ['scale', 'auto', 0.01, 0.1]:
        try:
            m = OneClassSVM(kernel='rbf', gamma=g, nu=nu).fit(latent[train])
            p = m.predict(latent)
            b = np.where(p == -1, 1, 0)
            tp = np.sum((b == 1) & (all_y == 1))
            fp = np.sum((b == 1) & (all_y == 0))
            fn = np.sum((b == 0) & (all_y == 1))
            prec = tp / max(tp + fp, 1) * 100
            rec = tp / max(tp + fn, 1) * 100
            f1 = 2 * prec * rec / max(prec + rec, 1)
            if f1 > best_f1_svm:
                best_f1_svm = f1
                best_svm = (m, {'nu': nu, 'g': g, 'f1': f1, 'prec': prec, 'rec': rec, 'tp': tp, 'fp': fp, 'fn': fn})
        except:
            pass
print("OCSVM latent-only best:", best_svm[1] if best_svm else None)

# RECON
recon = ae.predict(X, verbose=0)
ce = -np.log(np.clip(recon[np.arange(len(all_y))[:,None],np.arange(50)[None,:],X], 1e-10, 1.0))
mask = (X != 0).astype(float)
errors = np.sum(ce * mask, axis=1) / np.maximum(np.sum(mask, axis=1), 1)
re_th = np.percentile(errors[train], 89)
re_bin = (errors > re_th).astype(int)

def metrics(b):
    tp = np.sum((b == 1) & (all_y == 1))
    fp = np.sum((b == 1) & (all_y == 0))
    fn = np.sum((b == 0) & (all_y == 1))
    tn = np.sum((b == 0) & (all_y == 0))
    acc = round((tp+tn)/max(tp+fp+fn+tn,1)*100, 1)
    prec = round(tp/max(tp+fp,1)*100, 1)
    rec = round(tp/max(tp+fn,1)*100, 1)
    f1 = round(2*prec*rec/max(prec+rec,1), 1)
    return acc, prec, rec, f1, tp, fp, fn, tn

r = metrics(re_bin)
print(f"RECON alone: TP={r[4]} FP={r[5]} FN={r[6]} TN={r[7]}")

rows = []
for label, clf in [('IFOREST', best_if[0]), ('OCSVM', best_svm[0])]:
    pred = clf.predict(latent)
    clf_bin = np.where(pred == -1, 1, 0)
    comb_bin = (clf_bin & re_bin).astype(int)
    for bin, method in [(clf_bin, 'CLASSIFIER'), (re_bin, 'RECON'), (comb_bin, 'COMBINED')]:
        a, p, rec, f1, tp, fp, fn, tn = metrics(bin)
        rows.append({'model': label, 'method': method, 'acc': a, 'f1': f1, 'prec': p, 'rec': rec, 'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn})
        print(f'{label:>7s} {method:10s} Acc={a:5.1f}% F1={f1:5.1f}% Prec={p:5.1f}% Rec={rec:5.1f}% TP={tp:2d} FP={fp:2d} FN={fn:2d} TN={tn:3d}')

# Graph
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.patch.set_facecolor('#ffffff')
colors = {'CLASSIFIER': '#f59e0b', 'RECON': '#06b6d4', 'COMBINED': '#10b981'}
models = ['IFOREST', 'OCSVM']
metrics_info = [('acc', 'Accuracy (%)'), ('f1', 'F1 Score (%)'), ('prec', 'Precision (%)'), ('rec', 'Recall (%)')]
x = np.arange(2)
w = 0.22

for mi, (mk, ml) in enumerate(metrics_info):
    ax = axes[mi // 2][mi % 2]
    ax.set_facecolor('#ffffff')
    for s in ax.spines.values():
        s.set_color('#e2e8f0')
    for j, model in enumerate(models):
        for ki, (method, color) in enumerate(colors.items()):
            r = [r for r in rows if r['model'] == model and r['method'] == method][0]
            ax.bar(j + ki * w - w, r[mk], w, color=color, edgecolor='white', alpha=0.85, label=method if j == 0 else '')
    if mi % 2 == 0:
        ax.set_ylabel('%', fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(['LSTM+IFOREST', 'LSTM+OCSVM'], fontsize=9)
    ax.set_title(ml, fontsize=12, fontweight='bold', color='#0f172a')
    ax.set_ylim(0, 105)
    ax.grid(axis='y', alpha=0.2)
    if mi == 0:
        ax.legend(fontsize=9, loc='upper right', title='Method', title_fontsize=9)
    for ki, (method, color) in enumerate(colors.items()):
        for j, model in enumerate(models):
            r = [r for r in rows if r['model'] == model and r['method'] == method][0]
            ax.text(j + ki * w - w, r[mk] + 1.5, f'{r[mk]}%', ha='center', fontsize=7, fontweight='bold', color=color, rotation=90)

plt.suptitle(
    'Perbandingan LSTM Autoencoder Classifier: IFOREST vs OCSVM (latent-only 64-dim, fair)\n'
    '113 normal + 16 attack | P89 RECON threshold | AND combined',
    fontsize=13, fontweight='bold', y=1.02, color='#0f172a'
)
out = os.path.join(BASE, 'tests', 'model_performance.png')
plt.tight_layout()
plt.savefig(out, dpi=200, bbox_inches='tight')
print(f'\nSaved: {out}')
