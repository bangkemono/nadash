"""
Evaluate ML detection pipeline trained on CSIC 2010.
Tests IFOREST, RECON threshold, AND/OR combinations.
"""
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

SUFFIX = 'csic_lstm_iforest'
BASE = '/app' if os.path.exists('/app') else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(BASE, 'models')
DATA = os.path.join(BASE, 'tests', 'data')

print(f"Loading {SUFFIX} models...")
tokenizer = joblib.load(os.path.join(MODELS, f'waf_tokenizer_{SUFFIX}.pkl'))
ae = load_model(os.path.join(MODELS, f'lstm_autoencoder_{SUFFIX}.keras'), compile=False)
encoder = Model(inputs=ae.input, outputs=ae.layers[3].output)
clf = joblib.load(os.path.join(MODELS, f'waf_iforest_{SUFFIX}.pkl'))

# Load testing data: CSIC normal test set + CSIC anomalous test set
df_norm = pd.read_csv(os.path.join(DATA, 'csic_normal.csv'))
df_anom = pd.read_csv(os.path.join(DATA, 'csic_anomalous.csv'))

# Use subset for balanced eval
normal = df_norm['payload'].tolist()
attacks = df_anom['payload'].tolist()

# Use first 5000 normal + first 5000 anomalous
NORM_N = 5000
ATK_N  = 5000
normal = normal[:NORM_N]
attacks = attacks[:ATK_N]

all_t = normal + attacks
all_y = np.array([0]*len(normal) + [1]*len(attacks))

X = pad_sequences(tokenizer.texts_to_sequences(all_t), maxlen=50, padding='post')
N = len(all_y)

latent = encoder.predict(X, verbose=0)
recon = ae.predict(X, verbose=0)
ce = -np.log(np.clip(recon[np.arange(N)[:,None],np.arange(50)[None,:],X], 1e-10, 1.0))
mask = (X != 0).astype(float)
errors = np.sum(ce * mask, axis=1) / np.maximum(np.sum(mask, axis=1), 1)
train = all_y == 0

# Predictions
pred = clf.predict(latent)
if_bin = np.where(pred == -1, 1, 0)
re_th = np.percentile(errors[train], 89)
re_bin = (errors > re_th).astype(int)

def metrics(b):
    tp=np.sum((b==1)&(all_y==1)); fp=np.sum((b==1)&(all_y==0))
    fn=np.sum((b==0)&(all_y==1)); tn=np.sum((b==0)&(all_y==0))
    acc=(tp+tn)/max(tp+fp+fn+tn,1)*100; prec=tp/max(tp+fp,1)*100
    rec=tp/max(tp+fn,1)*100; f1=2*prec*rec/max(prec+rec,1)
    return round(acc,1), round(prec,1), round(rec,1), round(f1,1), tp, fp, fn, tn

print(f"\n{'Method':<20s} {'Acc':>7s} {'F1':>7s} {'Prec':>7s} {'Rec':>7s} {'TP':>4s} {'FP':>4s} {'FN':>4s} {'TN':>5s}")
print('-'*70)
for name, bin in [
    ('IFOREST', if_bin),
    ('RECON (P89)', re_bin),
    ('OR (IF+RE)', (if_bin|re_bin).astype(int)),
    ('AND (IF&RE)', (if_bin&re_bin).astype(int)),
]:
    a,p,r,f1,tp,fp,fn,tn = metrics(bin)
    print(f'{name:<20s} {a:>6.1f}% {f1:>6.1f}% {p:>6.1f}% {r:>6.1f}% {tp:>3d} {fp:>3d} {fn:>3d} {tn:>4d}')
print(f"\nTested on {NORM_N} normal + {ATK_N} anomalous = {N} total")
