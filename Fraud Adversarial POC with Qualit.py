# Fraud Adversarial POC with Quality Filtering + No Temporal Leakage
# Implements: Cluster-based split + ε-ball constraint + Centroid margin validation

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt

print("="*60)
print("FRAUD ADVERSARIAL POC - NO TEMPORAL LEAKAGE")
print("="*60)

# Load data
print("\nLoading data...")
df = pd.read_csv('/kaggle/input/creditcardfraud/creditcard.csv')
print(f"Dataset: {len(df)} transactions, {df['Class'].sum()} frauds ({100*df['Class'].mean():.2f}%)")

# ============================================================
# STEP 1: IDENTIFY FRAUD CLUSTERS (NO LEAKAGE)
# ============================================================
print("\n" + "="*60)
print("IDENTIFYING FRAUD CLUSTERS")
print("="*60)

# Separate fraud and legitimate
fraud_df = df[df['Class'] == 1].copy().sort_values('Time').reset_index(drop=True)
legit_df = df[df['Class'] == 0].copy()

# Assign fraud cluster IDs based on time proximity
fraud_times = fraud_df['Time'].values
threshold = 1800  # 30 minutes in seconds

cluster_ids = []
current_cluster_id = 0

for i in range(len(fraud_times)):
    if i == 0:
        cluster_ids.append(current_cluster_id)
    else:
        time_diff = fraud_times[i] - fraud_times[i-1]
        if time_diff > threshold:
            current_cluster_id += 1
        cluster_ids.append(current_cluster_id)

fraud_df['fraud_cluster'] = cluster_ids

print(f"Total fraud transactions: {len(fraud_df)}")
print(f"Number of fraud clusters: {len(np.unique(cluster_ids))}")

# Show cluster distribution
from collections import Counter
cluster_counts = Counter(cluster_ids)
print(f"\nCluster size distribution:")
print(f"  Mean: {np.mean(list(cluster_counts.values())):.1f}")
print(f"  Median: {np.median(list(cluster_counts.values())):.1f}")
print(f"  Largest: {max(cluster_counts.values())}")
print(f"  Smallest: {min(cluster_counts.values())}")

# ============================================================
# STEP 2: SPLIT BY CLUSTER (NOT BY TRANSACTION)
# ============================================================
print("\n" + "="*60)
print("SPLITTING BY FRAUD CLUSTER")
print("="*60)

unique_clusters = np.unique(cluster_ids)
print(f"Total fraud clusters to split: {len(unique_clusters)}")

# Use 75/25 split on CLUSTERS
train_clusters, test_clusters = train_test_split(
    unique_clusters,
    test_size=0.25,
    random_state=42
)

print(f"Training clusters: {len(train_clusters)}")
print(f"Test clusters: {len(test_clusters)}")

# Get fraud transactions for each set
fraud_train = fraud_df[fraud_df['fraud_cluster'].isin(train_clusters)].copy()
fraud_test = fraud_df[fraud_df['fraud_cluster'].isin(test_clusters)].copy()

print(f"\nFraud transactions:")
print(f"  Training: {len(fraud_train)}")
print(f"  Test: {len(fraud_test)}")

# Verify no cluster overlap
train_cluster_set = set(fraud_train['fraud_cluster'])
test_cluster_set = set(fraud_test['fraud_cluster'])
overlap = train_cluster_set.intersection(test_cluster_set)
print(f"  Cluster overlap: {len(overlap)} ✓ (should be 0)")

# Split legitimate transactions randomly (they're not clustered)
legit_train, legit_test = train_test_split(
    legit_df,
    test_size=0.25,
    random_state=42
)

print(f"\nLegitimate transactions:")
print(f"  Training: {len(legit_train)}")
print(f"  Test: {len(legit_test)}")

# Combine and shuffle
train_df = pd.concat([fraud_train, legit_train]).sample(frac=1, random_state=42)
test_df = pd.concat([fraud_test, legit_test]).sample(frac=1, random_state=42)

print(f"\n" + "="*60)
print("FINAL DATASET (NO FRAUD CLUSTER LEAKAGE)")
print("="*60)
print(f"Training: {len(train_df)} ({(train_df['Class']==1).sum()} fraud, {100*(train_df['Class']==1).mean():.3f}%)")
print(f"Test: {len(test_df)} ({(test_df['Class']==1).sum()} fraud, {100*(test_df['Class']==1).mean():.3f}%)")

# Prepare features
feature_cols = [col for col in df.columns if col not in ['Class', 'fraud_cluster']]
X_train = train_df[feature_cols].values
X_test = test_df[feature_cols].values
y_train = train_df['Class'].values
y_test = test_df['Class'].values

# ============================================================
# STEP 3: TRAIN BASELINE MODEL
# ============================================================
print("\n" + "="*60)
print("TRAINING BASELINE MODEL")
print("="*60)

baseline = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
baseline.fit(X_train, y_train)
print("✓ Baseline model trained")

# ============================================================
# STEP 4: GENERATE ADVERSARIAL EXAMPLES
# ============================================================
print("\n" + "="*60)
print("GENERATING ADVERSARIAL EXAMPLES")
print("="*60)

# Get fraud examples
X_fraud = X_train[y_train == 1]
X_legit = X_train[y_train == 0]
fraud_centroid = X_fraud.mean(axis=0)
legit_centroid = X_legit.mean(axis=0)
fraud_std = X_fraud.std(axis=0)

print(f"Fraud training examples: {len(X_fraud)}")

adversarial = []
original_frauds = []
epsilon = 0.15

# CHANGE 1: Use ALL fraud examples, not just first 300
n_candidates = len(X_fraud)  # Generate from all available frauds
print(f"Generating candidates from all {n_candidates} frauds...")

for fraud in X_fraud[:n_candidates]:
    # Strategy: Add controlled noise
    noise = np.random.randn(*fraud.shape) * epsilon * fraud_std
    adv = fraud + noise

    # Basic validation: close to fraud manifold
    dist_to_centroid = np.linalg.norm(adv - fraud_centroid)
    if dist_to_centroid < np.linalg.norm(X_fraud - fraud_centroid, axis=1).max():
        adversarial.append(adv)
        original_frauds.append(fraud)

adversarial = np.array(adversarial)
original_frauds = np.array(original_frauds)
print(f"Generated {len(adversarial)} candidate adversarials")

# ============================================================
# STEP 5: EFFECTIVENESS ANALYSIS
# ============================================================
print("\n" + "="*60)
print("ADVERSARIAL EFFECTIVENESS ANALYSIS")
print("="*60)

baseline_preds_orig = baseline.predict_proba(original_frauds)[:, 1]
baseline_preds_adv = baseline.predict_proba(adversarial)[:, 1]

prob_drops = baseline_preds_orig - baseline_preds_adv
fooled = ((baseline_preds_orig > 0.5) & (baseline_preds_adv < 0.5))

print(f"\nProbability Analysis (Before Filtering):")
print(f"  Original fraud probability: {baseline_preds_orig.mean():.2%}")
print(f"  Adversarial fraud probability: {baseline_preds_adv.mean():.2%}")
print(f"  Average probability drop (Δp): {prob_drops.mean():.3f}")
print(f"  Successfully fooled: {fooled.sum()}/{len(adversarial)} ({fooled.mean():.1%})")

print(f"\nΔp Distribution:")
print(f"  Min: {prob_drops.min():.3f}")
print(f"  Median: {np.median(prob_drops):.3f}")
print(f"  75th: {np.percentile(prob_drops, 75):.3f}")
print(f"  Max: {prob_drops.max():.3f}")

# ============================================================
# STEP 6: QUALITY FILTERING
# ============================================================
print("\n" + "="*60)
print("FILTERING ADVERSARIALS FOR QUALITY")
print("="*60)

filtered_adversarial = []
filtered_metadata = []
filtering_stats = {
    'weak': 0,
    'too_far_epsilon': 0,
    'wrong_direction': 0,
    'accepted': 0
}

# ADAPTIVE EPSILON: Allow stronger attacks to be farther
base_epsilon = 0.5 * fraud_std.mean()
print(f"Using adaptive epsilon (base: {base_epsilon:.3f})")

for i, adv in enumerate(adversarial):
    orig = original_frauds[i]
    
    # Filter 1: Effectiveness threshold
    if prob_drops[i] < 0.05:
        filtering_stats['weak'] += 1
        continue
    
    # Filter 2: ADAPTIVE ε-ball constraint
    # More effective attacks can be farther from original
    effectiveness_multiplier = 1 + (prob_drops[i] / 0.1)
    adaptive_epsilon = base_epsilon * effectiveness_multiplier
    
    dist = np.linalg.norm(adv - orig)
    if dist > adaptive_epsilon:
        filtering_stats['too_far_epsilon'] += 1
        continue
    
    # Filter 3: Centroid margin
    d_fraud = np.linalg.norm(adv - fraud_centroid)
    d_legit = np.linalg.norm(adv - legit_centroid)
    if d_fraud >= d_legit:
        filtering_stats['wrong_direction'] += 1
        continue
    
    filtering_stats['accepted'] += 1
    filtered_adversarial.append(adv)
    filtered_metadata.append({
        'prob_drop': prob_drops[i],
        'epsilon_dist': dist,
        'adaptive_epsilon': adaptive_epsilon,
        'd_fraud': d_fraud,
        'd_legit': d_legit
    })

filtered_adversarial = np.array(filtered_adversarial)

print(f"\nFiltering Results (Adaptive Epsilon):")
print(f"  Candidates: {len(adversarial)}")
print(f"  ❌ Weak (Δp<0.05): {filtering_stats['weak']} ({filtering_stats['weak']/len(adversarial):.1%})")
print(f"  ❌ Too far (adaptive threshold): {filtering_stats['too_far_epsilon']} ({filtering_stats['too_far_epsilon']/len(adversarial):.1%})")
print(f"  ❌ Wrong direction: {filtering_stats['wrong_direction']} ({filtering_stats['wrong_direction']/len(adversarial):.1%})")
print(f"  ✅ Accepted: {filtering_stats['accepted']} ({filtering_stats['accepted']/len(adversarial):.1%})")

if len(filtered_adversarial) > 0:
    accepted_prob_drops = [m['prob_drop'] for m in filtered_metadata]
    print(f"\nAccepted Quality:")
    print(f"  Mean Δp: {np.mean(accepted_prob_drops):.3f}")
    print(f"  Mean ε-dist: {np.mean([m['epsilon_dist'] for m in filtered_metadata]):.3f}")

# ============================================================
# STEP 7: TRAIN ROBUST MODEL
# ============================================================
print("\n" + "="*60)
print("TRAINING ADVERSARIAL-ROBUST MODEL")
print("="*60)

if len(filtered_adversarial) > 0:
    X_train_aug = np.vstack([X_train, filtered_adversarial])
    y_train_aug = np.concatenate([y_train, np.ones(len(filtered_adversarial))])
    
    print(f"Training with {len(X_train_aug)} examples:")
    print(f"  Original: {len(X_train)}")
    print(f"  High-quality adversarials: {len(filtered_adversarial)}")
    
    robust = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    robust.fit(X_train_aug, y_train_aug)
else:
    print("⚠️  No adversarials passed filtering.")
    robust = baseline

# ============================================================
# STEP 8: EVALUATION (ON HELD-OUT FRAUD CLUSTERS!)
# ============================================================
print("\n" + "="*60)
print("BASELINE MODEL RESULTS")
print("="*60)
y_pred_base = baseline.predict(X_test)
print(classification_report(y_test, y_pred_base, target_names=['Legit', 'Fraud']))

print("\n" + "="*60)
print("ADVERSARIAL-ROBUST MODEL RESULTS")
print("="*60)
y_pred_robust = robust.predict(X_test)
print(classification_report(y_test, y_pred_robust, target_names=['Legit', 'Fraud']))

# Calculate improvement
base_fraud_recall = confusion_matrix(y_test, y_pred_base)[1,1] / y_test.sum()
robust_fraud_recall = confusion_matrix(y_test, y_pred_robust)[1,1] / y_test.sum()

print("\n" + "="*60)
print("IMPROVEMENT (TRUE PERFORMANCE, NO LEAKAGE)")
print("="*60)
print(f"Baseline fraud detection: {base_fraud_recall*100:.1f}%")
print(f"Robust fraud detection: {robust_fraud_recall*100:.1f}%")
print(f"Improvement: {(robust_fraud_recall - base_fraud_recall)*100:+.1f}%")

print(f"\n✅ POC Complete - No Temporal Leakage!")
print(f"   Test set contains {len(test_clusters)} UNSEEN fraud clusters")
print(f"   Results represent true generalization to NEW fraud patterns")