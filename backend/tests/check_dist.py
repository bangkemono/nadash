import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import numpy as np
import joblib
import pandas as pd
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences
import random

BASE = '/app'
DS = os.path.join(BASE, 'tests', 'data', 'real_traffic.csv')
random.seed(42)

tokenizer = joblib.load(os.path.join(BASE, 'models', 'waf_tokenizer.pkl'))
ae = load_model(os.path.join(BASE, 'models', 'lstm_autoencoder.keras'), compile=False)

df = pd.read_csv(DS)
real = df['payload'].tolist()

paths = ['/index.html','/login','/api/data','/home','/about','/contact','/css/style.css',
         '/js/app.js','/images/logo.png','/favicon.ico','/robots.txt','/sitemap.xml',
         '/api/users','/api/products','/api/search','/category/all','/page/1','/blog',
         '/api/auth','/health','/status','/api/config','/api/version','/api/docs',
         '/api/notifications','/api/settings','/api/profile','/api/upload']
methods = ['GET','POST']
protocols = ['HTTP/1.1','HTTP/2.0']
query_keys = ['q','page','limit','offset','sort','filter','id','lang','callback',
              'token','session','timestamp','format','type','view','tab','section']
query_vals = ['value','test','data','true','false','1','0','en','id','json',
              'abc123','user','admin','all','desc','asc','home','default']

aug = []
for t in real:
    aug.append(t)
    for _ in range(4):
        m = random.choice(methods)
        p = random.choice(paths)
        if random.random() > 0.3:
            k = random.choice(query_keys); v = random.choice(query_vals)
            p += f'?{k}={v}'
        aug.append(f'{m} {p} {random.choice(protocols)}')
aug = aug[:500]

attacks = [
    "GET /?id=1' OR '1'='1 HTTP/1.1",
    "POST /login?user=admin'-- HTTP/1.1",
    'GET /<script>alert(1)</script> HTTP/1.1',
    "GET /../../../etc/passwd HTTP/1.1",
    "POST /search?q=<svg onload=alert(1)> HTTP/1.1",
    'GET /?cmd=;cat /etc/passwd HTTP/1.1',
    "POST /api?data=1 UNION SELECT * FROM users HTTP/1.1",
    "GET /?page=../../../../etc/shadow HTTP/1.1",
    "GET /?id=1 UNION SELECT 1,2,3 HTTP/1.1",
    "POST /api?q=<img src=x onerror=alert(1)> HTTP/1.1",
    "GET /%00../../../boot.ini HTTP/1.1",
    "GET /?id=1; DROP TABLE users HTTP/1.1",
    "POST /login?user=1' OR 1=1-- HTTP/1.1",
    "GET /?page=file:///etc/passwd HTTP/1.1",
    "POST /api?xml=<foo>&xss;</foo> HTTP/1.1",
    "GET /../../../../windows/win.ini HTTP/1.1",
]

for label, texts in [('REAL', real), ('AUGMENTED', aug), ('ATTACKS', attacks)]:
    X = pad_sequences(tokenizer.texts_to_sequences(texts), maxlen=50, padding='post')
    recon = ae.predict(X, verbose=0)
    N = len(X)
    ce = -np.log(np.clip(recon[np.arange(N)[:,None],np.arange(50)[None,:],X], 1e-10, 1.0))
    mask = (X != 0).astype(float)
    err = np.sum(ce*mask,axis=1)/np.maximum(np.sum(mask,axis=1),1)
    print(f'{label:10s} n={len(err):3d} mean={err.mean():.3f} std={err.std():.3f} min={err.min():.3f} max={err.max():.3f} P95={np.percentile(err,95):.3f}')
