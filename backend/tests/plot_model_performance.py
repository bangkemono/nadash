#!/usr/bin/env python3
"""
Evaluate and plot performance of all trained model combinations.
Compares IsolationForest vs Reconstruction Error vs Combined approach.
"""
import os, time, sys
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from tensorflow.keras.models import load_model, Model
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE, '..', 'models')
DATA_PATH = os.path.join(BASE, 'data', 'real_traffic.csv')
MAX_LEN = 50

INJECT_ATTACKS = [
    "GET /?id=1' OR '1'='1 HTTP/1.1",
    "POST /login?user=admin'-- HTTP/1.1",
    'GET /<script>alert(1)</script> HTTP/1.1',
    'GET /../../../etc/passwd HTTP/1.1',
    'POST /search?q=<svg onload=alert(1)> HTTP/1.1',
    'GET /?cmd=;cat /etc/passwd HTTP/1.1',
    'POST /api?data=1 UNION SELECT * FROM users HTTP/1.1',
    'GET /?page=../../../../etc/shadow HTTP/1.1',
]


def _find_encoder_layer(model):
    for i, layer in enumerate(model.layers):
        if layer.name.endswith('_encoder') or 'encoding' in layer.name or 'bottleneck' in layer.name:
            return i
    return 3


def recon_errors(model, X):
    recon = model.predict(X, verbose=0)
    ce = -np.log(np.clip(
        recon[np.arange(len(X))[:, None], np.arange(MAX_LEN)[None, :], X],
        1e-10, 1.0,
    ))
    mask = (X != 0).astype(float)
    return np.sum(ce * mask, axis=1) / np.maximum(np.sum(mask, axis=1), 1)


def load_models():
    tokenizer = joblib.load(os.path.join(MODELS_DIR, 'waf_tokenizer.pkl'))
    threshold_data = joblib.load(os.path.join(MODELS_DIR, 'recon_threshold.pkl'))
    recon_threshold = threshold_data['threshold']

    combos = []
    for ae_type in ('lstm', 'gru'):
        ae_path = os.path.join(MODELS_DIR, f'{ae_type}_autoencoder.keras')
        autoencoder = load_model(ae_path, compile=False)
        encoder_idx = _find_encoder_layer(autoencoder)
        encoder = Model(inputs=autoencoder.input, outputs=autoencoder.layers[encoder_idx].output)

        for clf_name, clf_file in (('iforest', 'waf_iforest.pkl'), ('ocsvm', 'waf_oc_svm.pkl')):
            clf_path = os.path.join(MODELS_DIR, clf_file)
            clf = joblib.load(clf_path)
            combos.append({
                'name': f'{ae_type.upper()}+{clf_name.upper()}',
                'full_ae': autoencoder,
                'encoder': encoder,
                'clf': clf,
                'recon_threshold': recon_threshold,
            })

    return tokenizer, combos


def load_data(tokenizer):
    df = pd.read_csv(DATA_PATH)
    requests = df['payload'].tolist()
    labels = df['label'].tolist() if 'label' in df.columns else [0] * len(requests)

    for a in INJECT_ATTACKS:
        requests.append(a)
        labels.append(1)

    sequences = tokenizer.texts_to_sequences(requests)
    X = pad_sequences(sequences, maxlen=MAX_LEN, padding='post')
    return X, np.array(labels), requests


def evaluate(combo, X, y):
    full_ae = combo['full_ae']
    encoder = combo['encoder']
    clf = combo['clf']
    recon_th = combo['recon_threshold']

    t0 = time.perf_counter()
    features = encoder.predict(X, verbose=0)
    enc_time = time.perf_counter() - t0

    t0 = time.perf_counter()
    preds = clf.predict(features)
    clf_time = time.perf_counter() - t0

    pred_binary = np.where(preds == -1, 1, 0)

    t0 = time.perf_counter()
    errors = recon_errors(full_ae, X)
    recon_time = time.perf_counter() - t0

    recon_pred = (errors > recon_th).astype(int)
    combined_pred = ((pred_binary == 1) | (recon_pred == 1)).astype(int)

    def metrics(pred):
        tp = np.sum((pred == 1) & (y == 1))
        fp = np.sum((pred == 1) & (y == 0))
        fn = np.sum((pred == 0) & (y == 1))
        tn = np.sum((pred == 0) & (y == 0))
        acc = (tp + tn) / len(y) * 100
        prec = tp / max(tp + fp, 1) * 100
        rec = tp / max(tp + fn, 1) * 100
        f1 = 2 * prec * rec / max(prec + rec, 1)
        return acc, prec, rec, f1, tp, fp, fn, tn

    return {
        'iforest': metrics(pred_binary),
        'recon': metrics(recon_pred),
        'combined': metrics(combined_pred),
        'enc_time': enc_time * 1000,
        'clf_time': clf_time * 1000,
        'recon_time': recon_time * 1000,
    }


def benchmark(combos, X, y):
    rows = []
    for combo in combos:
        m = evaluate(combo, X, y)
        for method in ('iforest', 'recon', 'combined'):
            acc, prec, rec, f1, tp, fp, fn, tn = m[method]
            rows.append({
                'Pipeline': combo['name'],
                'Method': method.upper(),
                'Accuracy (%)': round(acc, 1),
                'Precision (%)': round(prec, 1),
                'Recall (%)': round(rec, 1),
                'F1 (%)': round(f1, 1),
                'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
            })
    return pd.DataFrame(rows)


def plot_results(df, combos, X, y):
    from sklearn.metrics import roc_curve, auc

    methods_order = ['IFOREST', 'RECON', 'COMBINED']
    pipelines = df['Pipeline'].unique()
    n_pipelines = len(pipelines)
    n_methods = len(methods_order)

    fig, axes = plt.subplots(2, 3, figsize=(18, 11))
    fig.patch.set_facecolor('#f8fafc')

    metric_config = [
        ('Accuracy (%)', 'Detection Accuracy', axes[0, 0], '#3b82f6', '#bfdbfe', 105),
        ('F1 (%)', 'F1 Score', axes[0, 1], '#8b5cf6', '#c4b5fd', 105),
        ('Precision (%)', 'Precision', axes[0, 2], '#10b981', '#a7f3d0', 105),
        ('Recall (%)', 'Recall', axes[1, 0], '#f59e0b', '#fde68a', 105),
    ]

    colors = {'IFOREST': '#94a3b8', 'RECON': '#3b82f6', 'COMBINED': '#8b5cf6'}
    hatches = {'IFOREST': '', 'RECON': '///', 'COMBINED': 'xxx'}

    for metric, title, ax, _, _, ylim in metric_config:
        ax.set_facecolor('#ffffff')
        for spine in ax.spines.values():
            spine.set_color('#e2e8f0')
        ax.tick_params(colors='#64748b')

        x = np.arange(n_pipelines)
        w = 0.22

        for i, method in enumerate(methods_order):
            vals = df[df['Method'] == method][metric].values
            bars = ax.bar(x + (i - 1) * w, vals, w,
                         color=colors[method], edgecolor='white', linewidth=0.5,
                         label=method, alpha=0.85)
            for bar, v in zip(bars, vals):
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8,
                        f'{v:.0f}', ha='center', fontsize=8, fontweight='bold',
                        color='#1e293b')

        ax.set_title(title, fontweight='bold', fontsize=13, pad=12, color='#0f172a')
        ax.set_ylabel('%', color='#475569')
        ax.set_ylim(0, ylim)
        ax.set_xticks(x)
        ax.set_xticklabels(pipelines, rotation=20, fontsize=9)
        ax.legend(fontsize=9, loc='lower right')
        ax.grid(axis='y', alpha=0.3, color='#cbd5e1')

    # Threshold sweep: reconstruction error vs F1/Precision/Recall
    ax = axes[1, 1]
    ax.set_facecolor('#ffffff')
    for spine in ax.spines.values():
        spine.set_color('#e2e8f0')
    ax.tick_params(colors='#64748b')

    sweep_colors = ['#3b82f6', '#f59e0b', '#10b981', '#ef4444']
    for ci, combo in enumerate(combos):
        if 'IFOREST' not in combo['name']:
            continue
        errors = recon_errors(combo['full_ae'], X)
        normal_errors = errors[y == 0]
        percentiles = np.arange(50, 100)
        ths = np.percentile(normal_errors, percentiles)
        f1s, precs, recs = [], [], []
        for th in ths:
            pred = (errors > th).astype(int)
            tp = np.sum((pred == 1) & (y == 1))
            fp = np.sum((pred == 1) & (y == 0))
            fn = np.sum((pred == 0) & (y == 1))
            prec = tp / max(tp + fp, 1) * 100
            rec = tp / max(tp + fn, 1) * 100
            f1 = 2 * prec * rec / max(prec + rec, 1)
            f1s.append(f1)
            precs.append(prec)
            recs.append(rec)

        c = sweep_colors[ci % len(sweep_colors)]
        ax.plot(percentiles, f1s, label=f'{combo["name"]} F1', linewidth=2, color=c, marker='o', markersize=3)
        ax.plot(percentiles, recs, label=f'{combo["name"]} Recall', linewidth=1.5, color=c, linestyle='--', marker='s', markersize=2)

        recon_th = combo['recon_threshold']
        idx = np.searchsorted(ths, recon_th)
        if idx < len(ths):
            ax.axvline(x=percentiles[idx], color=c, linewidth=1, linestyle=':', alpha=0.5)

    ax.set_title('Threshold Sweep (Reconstruction Error)', fontweight='bold', fontsize=13, pad=12, color='#0f172a')
    ax.set_xlabel('Normal Percentile Threshold', color='#475569')
    ax.set_ylabel('Score (%)', color='#475569')
    ax.set_ylim(0, 105)
    ax.legend(fontsize=8, loc='center right')
    ax.grid(alpha=0.3, color='#cbd5e1')

    # Confusion matrix summary (bottom-right)
    ax = axes[1, 2]
    ax.axis('off')
    ax.set_facecolor('#ffffff')

    summary_data = []
    col_labels = ['Pipeline', 'Method', 'TP', 'FP', 'FN', 'TN', 'Acc', 'F1']
    for _, row in df.iterrows():
        summary_data.append([
            row['Pipeline'], row['Method'],
            int(row['TP']), int(row['FP']), int(row['FN']), int(row['TN']),
            f"{row['Accuracy (%)']:.0f}%", f"{row['F1 (%)']:.0f}%",
        ])

    table = ax.table(cellText=summary_data, colLabels=col_labels,
                     loc='center', cellLoc='center')
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    table.scale(1, 1.35)

    for (i, j), cell in table.get_celld().items():
        if i == 0:
            cell.set_facecolor('#1e293b')
            cell.set_text_props(color='white', fontweight='bold', fontsize=8)
        else:
            method = summary_data[i - 1][1]
            if method == 'IFOREST':
                cell.set_facecolor('#f1f5f9' if i % 2 == 0 else '#f8fafc')
            elif method == 'RECON':
                cell.set_facecolor('#eff6ff' if i % 2 == 0 else '#dbeafe')
            else:
                cell.set_facecolor('#f5f3ff' if i % 2 == 0 else '#ede9fe')

    ax.set_title('Confusion Matrix & Metrics', fontweight='bold',
                 fontsize=13, pad=20, color='#0f172a')

    plt.suptitle('WAF Model Performance: IForest vs Reconstruction Error vs Combined',
                 fontsize=15, fontweight='bold', y=1.01, color='#0f172a')
    plt.tight_layout()
    out_path = os.path.join(BASE, 'model_performance.png')
    plt.savefig(out_path, dpi=200, bbox_inches='tight')
    print(f"Plot saved: {out_path}")


def main():
    print("Loading models...")
    tokenizer, combos = load_models()
    print(f"  {len(combos)} model combinations")

    print("Loading data...")
    X, y, requests = load_data(tokenizer)
    n_attacks = int(np.sum(y == 1))
    print(f"  {len(X)} samples ({n_attacks} attacks, {len(X) - n_attacks} normal)")

    print("Benchmarking...")
    df = benchmark(combos, X, y)

    print("\nResults:")
    for method in ('IFOREST', 'RECON', 'COMBINED'):
        subset = df[df['Method'] == method]
        print(f"\n--- {method} ---")
        for _, row in subset.iterrows():
            print(f"  {row['Pipeline']}: Acc={row['Accuracy (%)']}%  F1={row['F1 (%)']}%  "
                  f"Prec={row['Precision (%)']}%  Rec={row['Recall (%)']}%  "
                  f"TP={int(row['TP'])} FP={int(row['FP'])} FN={int(row['FN'])} TN={int(row['TN'])}")

    print("\nGenerating plots...")
    plot_results(df, combos, X, y)


if __name__ == '__main__':
    main()
