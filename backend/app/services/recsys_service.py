from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.schemas import ProvenanceEnvelope
from app.services.provenance import build_envelope
from app.warehouse.db import fetch_dicts, get_read_conn


def run_recommendation_lab(
    dataset_id: str,
    customer_key: str | None = None,
    top_k: int = 8,
) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        interactions = fetch_dicts(
            conn,
            """
            SELECT
                o.customer_key,
                COALESCE(c.pseudo_id, o.customer_key) AS pseudo_id,
                o.order_id,
                o.ordered_at,
                i.product_key,
                COALESCE(p.product_name, i.product_key) AS product_name,
                COALESCE(p.category_name, 'General') AS category_name
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            LEFT JOIN dim_customer c ON c.dataset_id = o.dataset_id AND c.customer_key = o.customer_key
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ?
              AND NOT i.is_cancelled
              AND NOT o.is_cancelled
              AND NOT o.is_anonymous_customer
              AND o.customer_key IS NOT NULL
            ORDER BY o.ordered_at ASC
            """,
            [dataset_id],
        )

    df = pd.DataFrame(interactions)
    if df.empty or df["product_key"].nunique() < 5:
        return build_envelope(
            dataset_id,
            analytical_grain="user_item_interaction",
            sample_size=0,
            methodology_note="Insufficient user-item interactions.",
            data={"supported": False, "benchmarks": [], "recommendations": []},
        )

    # Keep top 500 active products & up to 4000 repeat-eligible buyers for fast exact matrix factorization
    top_prods = df["product_key"].value_counts().head(450).index
    df = df[df["product_key"].isin(top_prods)].copy()
    df["ordered_at"] = pd.to_datetime(df["ordered_at"])

    prod_meta = df.drop_duplicates("product_key").set_index("product_key")[["product_name", "category_name"]].to_dict("index")
    all_prods = sorted(df["product_key"].unique())
    prod_to_idx = {p: i for i, p in enumerate(all_prods)}

    # User-level temporal split: hold out each repeat customer's LAST order (never leak future interactions into training!)
    cust_order_counts = df.groupby("customer_key")["order_id"].nunique()
    eval_customers = cust_order_counts[cust_order_counts >= 2].index[:600]

    last_orders = (
        df[df["customer_key"].isin(eval_customers)]
        .groupby("customer_key")["ordered_at"]
        .max()
        .to_dict()
    )
    is_holdout = df.apply(
        lambda r: r["customer_key"] in last_orders and r["ordered_at"] == last_orders[r["customer_key"]],
        axis=1,
    )
    train_df = df[~is_holdout].copy()
    test_df = df[is_holdout].copy()

    if train_df.empty or test_df.empty:
        train_df = df.copy()

    train_users = sorted(train_df["customer_key"].unique())[:3500]
    train_df = train_df[train_df["customer_key"].isin(train_users)].copy()
    user_to_idx = {u: i for i, u in enumerate(train_users)}

    # Build sparse interaction matrix
    rows_u = train_df["customer_key"].map(user_to_idx).values
    cols_p = train_df["product_key"].map(prod_to_idx).values
    mat = csr_matrix((np.ones(len(train_df), dtype=float), (rows_u, cols_p)), shape=(len(train_users), len(all_prods)))
    mat.data = np.ones_like(mat.data)  # binary implicit preference

    # 1. Popularity baseline
    pop_counts = np.asarray(mat.sum(axis=0)).ravel()
    pop_norm = pop_counts / max(float(pop_counts.max()), 1.0)

    # 2. Item-Item Cosine Collaborative Filtering
    item_sim = cosine_similarity(mat.T)
    np.fill_diagonal(item_sim, 0.0)

    # 3. Content-Based TF-IDF similarity over product name + category
    corpus = [f"{prod_meta[p]['category_name']} {prod_meta[p]['product_name']}" for p in all_prods]
    tfidf = TfidfVectorizer(max_features=300, stop_words="english").fit_transform(corpus)
    content_sim = cosine_similarity(tfidf)
    np.fill_diagonal(content_sim, 0.0)

    # 4. Matrix Factorization (TruncatedSVD)
    n_comp = max(2, min(24, min(mat.shape) - 1))
    svd = TruncatedSVD(n_components=n_comp, random_state=42)
    u_factors = svd.fit_transform(mat)
    p_factors = svd.components_
    mf_scores_full = u_factors @ p_factors

    # 5. Sequential Transition Matrix (last bought SKU -> next SKU)
    trans_counts: dict[int, Counter[int]] = defaultdict(Counter)
    for _, grp in train_df.sort_values("ordered_at").groupby("customer_key"):
        seq = [prod_to_idx[p] for p in grp["product_key"]]
        for a, b in zip(seq[:-1], seq[1:]):
            if a != b:
                trans_counts[a][b] += 1

    def score_user(uid: str, model_name: str) -> tuple[np.ndarray, set[int]]:
        if uid not in user_to_idx:
            # Cold-start fallback -> popularity
            return pop_norm.copy(), set()
        ui = user_to_idx[uid]
        u_vec = mat[ui].toarray().ravel()
        bought = set(np.where(u_vec > 0)[0].tolist())
        if model_name == "popularity":
            sc = pop_norm.copy()
        elif model_name == "item_cf":
            sc = u_vec @ item_sim
        elif model_name == "content_tfidf":
            sc = u_vec @ content_sim
        elif model_name == "matrix_factorization":
            sc = mf_scores_full[ui].copy()
        elif model_name == "sequential":
            u_hist = train_df[train_df["customer_key"] == uid]["product_key"].tolist()
            last_idx = prod_to_idx[u_hist[-1]] if u_hist else -1
            sc = pop_norm * 0.1
            if last_idx in trans_counts:
                for nxt, cnt in trans_counts[last_idx].items():
                    sc[nxt] += cnt
        else:  # hybrid
            cf_s = u_vec @ item_sim
            cf_s = cf_s / max(float(cf_s.max()), 1e-6)
            cb_s = u_vec @ content_sim
            cb_s = cb_s / max(float(cb_s.max()), 1e-6)
            mf_s = mf_scores_full[ui]
            mf_s = (mf_s - mf_s.min()) / max(float(mf_s.max() - mf_s.min()), 1e-6)
            sc = 0.45 * cf_s + 0.30 * mf_s + 0.15 * cb_s + 0.10 * pop_norm
        for b in bought:
            sc[b] = -1e9
        return sc, bought

    # Evaluate models on holdout users
    test_truth: dict[str, set[int]] = defaultdict(set)
    for _, row in test_df.iterrows():
        if row["customer_key"] in user_to_idx:
            test_truth[row["customer_key"]].add(prod_to_idx[row["product_key"]])

    k_eval = max(3, min(top_k, 15))
    models_to_eval = ["popularity", "item_cf", "content_tfidf", "matrix_factorization", "sequential", "hybrid"]
    benchmarks = []
    item_probs = np.maximum(pop_counts / max(float(pop_counts.sum()), 1.0), 1e-9)

    for mname in models_to_eval:
        precs, recs, ndcgs, maps, novs = [], [], [], [], []
        covered_items: set[int] = set()
        cat_diversities = []
        for uid, truth in list(test_truth.items())[:250]:
            if not truth:
                continue
            scores, _ = score_user(uid, mname)
            ranked = np.argsort(-scores)[:k_eval]
            covered_items.update(ranked.tolist())

            hits = [1 if idx in truth else 0 for idx in ranked]
            precs.append(sum(hits) / k_eval)
            recs.append(sum(hits) / len(truth))
            dcg = sum(h / np.log2(rank + 2) for rank, h in enumerate(hits))
            idcg = sum(1.0 / np.log2(rank + 2) for rank in range(min(len(truth), k_eval)))
            ndcgs.append(dcg / idcg if idcg > 0 else 0.0)
            ap = sum((sum(hits[: r + 1]) / (r + 1)) * hits[r] for r in range(k_eval)) / min(len(truth), k_eval)
            maps.append(ap)
            novs.append(float(np.mean([-np.log2(item_probs[idx]) for idx in ranked])))
            cats = {prod_meta[all_prods[idx]]["category_name"] for idx in ranked}
            cat_diversities.append(len(cats) / k_eval)

        benchmarks.append({
            "model": mname,
            "precision_at_k": round(float(np.mean(precs)), 4) if precs else 0.0,
            "recall_at_k": round(float(np.mean(recs)), 4) if recs else 0.0,
            "ndcg_at_k": round(float(np.mean(ndcgs)), 4) if ndcgs else 0.0,
            "map_at_k": round(float(np.mean(maps)), 4) if maps else 0.0,
            "coverage_pct": round(len(covered_items) / len(all_prods) * 100.0, 2),
            "diversity": round(float(np.mean(cat_diversities)), 4) if cat_diversities else 0.0,
            "novelty": round(float(np.mean(novs)), 3) if novs else 0.0,
        })

    target_uid = customer_key if customer_key in user_to_idx else (train_users[0] if train_users else "COLD_START")
    is_cold_start = target_uid not in user_to_idx
    rec_scores, bought_set = score_user(target_uid, "hybrid")
    top_indices = np.argsort(-rec_scores)[:k_eval]
    recommendations = []
    for rank, idx in enumerate(top_indices, start=1):
        pk = all_prods[int(idx)]
        recommendations.append({
            "rank": rank,
            "product_key": pk,
            "product_name": prod_meta[pk]["product_name"],
            "category_name": prod_meta[pk]["category_name"],
            "score": round(float(rec_scores[idx]), 4),
            "reason": "Cold-start popularity fallback" if is_cold_start else "Hybrid CF + SVD + Content affinity with prior-purchase exclusion",
        })

    sample_users = train_df[["customer_key", "pseudo_id"]].drop_duplicates().head(20).to_dict("records")

    return build_envelope(
        dataset_id,
        analytical_grain="user_item_temporal_holdout",
        sample_size=len(test_truth),
        methodology_note=f"Evaluated on {len(test_truth)} repeat buyers by holding out each buyer's latest order (preventing future interaction leakage). Cold-start buyers automatically fall back to popularity.",
        data={
            "supported": True,
            "k": k_eval,
            "selected_customer": target_uid,
            "is_cold_start": is_cold_start,
            "evaluated_users": len(test_truth),
            "benchmarks": benchmarks,
            "recommendations": recommendations,
            "sample_customers": sample_users,
        },
    )


def run_market_basket(
    dataset_id: str,
    min_support: float = 0.012,
    min_lift: float = 1.2,
) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT
                i.order_id,
                COALESCE(p.product_name, i.product_key) AS item_label
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND NOT o.is_cancelled
            LIMIT 80000
            """,
            [dataset_id],
        )

    df = pd.DataFrame(rows)
    if df.empty:
        return build_envelope(dataset_id, analytical_grain="order_basket", sample_size=0, methodology_note="No order lines.", data={"rules": [], "network": {"nodes": [], "links": []}})

    # Keep multi-item orders and top 120 frequent items for clean, fast FP-Growth
    top_items = df["item_label"].value_counts().head(120).index
    df = df[df["item_label"].isin(top_items)]
    baskets = df.groupby("order_id")["item_label"].apply(lambda s: list(dict.fromkeys(s.tolist()))).tolist()
    multi_baskets = [b for b in baskets if len(b) >= 2][:12000]

    if len(multi_baskets) < 10:
        return build_envelope(
            dataset_id,
            analytical_grain="multi_item_order_basket",
            sample_size=len(multi_baskets),
            methodology_note="Too few multi-item baskets for association rule mining.",
            warnings=["Dataset consists mostly of single-item orders."],
            data={"rules": [], "network": {"nodes": [], "links": []}},
        )

    te = TransactionEncoder()
    te_ary = te.fit(multi_baskets).transform(multi_baskets)
    basket_df = pd.DataFrame(te_ary, columns=te.columns_)

    eff_support = max(0.005, min(min_support, 0.25))
    freq_sets = fpgrowth(basket_df, min_support=eff_support, use_colnames=True, max_len=3)
    if len(freq_sets) < 2 and eff_support > 0.006:
        freq_sets = fpgrowth(basket_df, min_support=0.005, use_colnames=True, max_len=3)

    rules_list = []
    nodes_set: set[str] = set()
    links = []
    if not freq_sets.empty:
        rules = association_rules(freq_sets, metric="lift", min_threshold=min_lift)
        if not rules.empty:
            rules = rules.sort_values(["lift", "confidence"], ascending=False).head(30)
            for _, r in rules.iterrows():
                ant = ", ".join(sorted(list(r["antecedents"])))
                con = ", ".join(sorted(list(r["consequents"])))
                rules_list.append({
                    "antecedents": ant,
                    "consequents": con,
                    "support": round(float(r["support"]), 4),
                    "confidence": round(float(r["confidence"]), 4),
                    "lift": round(float(r["lift"]), 3),
                    "leverage": round(float(r["leverage"]), 4),
                })
                if len(nodes_set) < 28:
                    nodes_set.add(ant)
                    nodes_set.add(con)
                    links.append({"source": ant, "target": con, "lift": round(float(r["lift"]), 2), "support": round(float(r["support"]), 4)})

    nodes = [{"name": n} for n in sorted(nodes_set)]
    return build_envelope(
        dataset_id,
        analytical_grain="multi_item_order_basket",
        sample_size=len(multi_baskets),
        methodology_note="FP-Growth association rules over multi-item orders. High lift indicates co-occurrence affinity, NOT causal proof that bundling increases total demand.",
        warnings=["Correlation / co-occurrence does not establish causal cross-sell incrementality without a randomized test."],
        data={"rules": rules_list, "network": {"nodes": nodes, "links": links}},
    )


def get_next_purchase_predictions(dataset_id: str, limit: int = 30) -> ProvenanceEnvelope:
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            WITH cust_seq AS (
                SELECT
                    o.customer_key,
                    COALESCE(c.pseudo_id, o.customer_key) AS pseudo_id,
                    o.order_id,
                    CAST(o.ordered_at AS TIMESTAMP) AS ordered_at,
                    LAG(CAST(o.ordered_at AS TIMESTAMP)) OVER (PARTITION BY o.customer_key ORDER BY o.ordered_at) AS prev_dt
                FROM fact_orders o
                LEFT JOIN dim_customer c ON c.dataset_id = o.dataset_id AND c.customer_key = o.customer_key
                WHERE o.dataset_id = ? AND NOT o.is_cancelled AND NOT o.is_anonymous_customer AND o.customer_key IS NOT NULL
            ),
            ref AS (SELECT MAX(ordered_at) AS max_dt FROM cust_seq),
            cust_stats AS (
                SELECT
                    customer_key,
                    pseudo_id,
                    COUNT(*) AS order_count,
                    MAX(ordered_at) AS last_order,
                    AVG(DATE_DIFF('day', prev_dt, ordered_at)) AS mean_cadence_days
                FROM cust_seq
                GROUP BY customer_key, pseudo_id
                HAVING COUNT(*) >= 2
            ),
            last_cat AS (
                SELECT DISTINCT ON (o.customer_key)
                    o.customer_key,
                    COALESCE(p.category_name, 'General') AS last_category
                FROM fact_orders o
                JOIN fact_order_items i ON i.dataset_id = o.dataset_id AND i.order_id = o.order_id
                LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
                WHERE o.dataset_id = ? AND NOT o.is_cancelled
                ORDER BY o.customer_key, o.ordered_at DESC
            )
            SELECT
                cs.customer_key,
                cs.pseudo_id,
                cs.order_count,
                ROUND(cs.mean_cadence_days, 1) AS mean_cadence_days,
                DATE_DIFF('day', cs.last_order, ref.max_dt) AS days_since_last,
                lc.last_category
            FROM cust_stats cs
            CROSS JOIN ref
            LEFT JOIN last_cat lc ON lc.customer_key = cs.customer_key
            ORDER BY cs.order_count DESC, days_since_last ASC
            LIMIT ?
            """,
            [dataset_id, dataset_id, limit],
        )

    predictions = []
    for r in rows:
        cadence = max(float(r["mean_cadence_days"] or 30.0), 3.0)
        elapsed = float(r["days_since_last"] or 0.0)
        expected_remaining = max(1.0, round(cadence - elapsed, 1))
        # Exponential hazard approximation P(T <= 30d | T > elapsed) ~ 1 - exp(-30 / cadence) weighted by recency decay
        hazard = 1.0 / cadence
        prob_30d = float(np.clip((1.0 - np.exp(-30.0 * hazard)) * np.exp(-max(0.0, elapsed - cadence) / (2.0 * cadence)), 0.02, 0.95))
        predictions.append({
            "pseudo_id": r["pseudo_id"],
            "order_count": int(r["order_count"]),
            "mean_cadence_days": cadence,
            "days_since_last": int(elapsed),
            "expected_days_to_next": expected_remaining,
            "repeat_prob_30d": round(prob_30d, 3),
            "likely_next_category": r["last_category"] or "General",
        })

    return build_envelope(
        dataset_id,
        analytical_grain="repeat_customer",
        sample_size=len(predictions),
        methodology_note="Inter-purchase cadence hazard model estimating expected days to next order and 30-day repeat probability from historical order gaps.",
        data={"predictions": predictions},
    )


def get_product_affinity(dataset_id: str, product_key: str | None = None, limit: int = 12) -> ProvenanceEnvelope:
    """Compute item-to-item cosine co-occurrence affinity and category cross-affinity."""
    with get_read_conn() as conn:
        rows = fetch_dicts(
            conn,
            """
            SELECT
                i.order_id,
                i.product_key,
                COALESCE(p.product_name, i.product_key) AS product_name,
                COALESCE(p.category_name, 'General') AS category_name
            FROM fact_order_items i
            JOIN fact_orders o ON o.dataset_id = i.dataset_id AND o.order_id = i.order_id
            LEFT JOIN dim_product p ON p.dataset_id = i.dataset_id AND p.product_key = i.product_key
            WHERE i.dataset_id = ? AND NOT i.is_cancelled AND NOT o.is_cancelled
            LIMIT 100000
            """,
            [dataset_id],
        )

    df = pd.DataFrame(rows)
    if df.empty or df["product_key"].nunique() < 3:
        return build_envelope(
            dataset_id,
            analytical_grain="product_pair",
            sample_size=0,
            methodology_note="Insufficient order-item interactions for product affinity.",
            data={"supported": False, "anchor_products": [], "neighbors": [], "network": {"nodes": [], "links": []}},
        )

    top_prods = df["product_key"].value_counts().head(250).index
    df = df[df["product_key"].isin(top_prods)].copy()
    prod_meta = df.drop_duplicates("product_key").set_index("product_key")[["product_name", "category_name"]].to_dict("index")
    prods = sorted(df["product_key"].unique())
    p2i = {p: idx for idx, p in enumerate(prods)}
    orders = sorted(df["order_id"].unique())
    o2i = {o: idx for idx, o in enumerate(orders)}

    r_idx = df["order_id"].map(o2i).values
    c_idx = df["product_key"].map(p2i).values
    mat = csr_matrix((np.ones(len(df), dtype=float), (r_idx, c_idx)), shape=(len(orders), len(prods)))
    mat.data = np.ones_like(mat.data)
    sim = cosine_similarity(mat.T)
    np.fill_diagonal(sim, 0.0)

    order_counts = np.asarray(mat.sum(axis=0)).ravel()
    anchor_list = [
        {
            "product_key": prods[i],
            "product_name": prod_meta[prods[i]]["product_name"],
            "category_name": prod_meta[prods[i]]["category_name"],
            "orders": int(order_counts[i]),
        }
        for i in np.argsort(-order_counts)[:35]
    ]

    anchor_pk = product_key if product_key in p2i else anchor_list[0]["product_key"]
    ai = p2i[anchor_pk]
    sims = sim[ai]
    top_idx = np.argsort(-sims)[:limit]
    neighbors = []
    nodes = [{"name": prod_meta[anchor_pk]["product_name"], "category": 0}]
    links = []
    for ni in top_idx:
        sc = float(sims[ni])
        if sc <= 0:
            continue
        npk = prods[int(ni)]
        nname = prod_meta[npk]["product_name"]
        neighbors.append({
            "product_key": npk,
            "product_name": nname,
            "category_name": prod_meta[npk]["category_name"],
            "cosine_affinity": round(sc, 4),
            "co_orders": int((mat[:, ai].multiply(mat[:, ni])).sum()),
        })
        nodes.append({"name": nname, "category": 1})
        links.append({"source": prod_meta[anchor_pk]["product_name"], "target": nname, "value": round(sc, 3)})

    return build_envelope(
        dataset_id,
        analytical_grain="sku_pair_cooccurrence",
        sample_size=len(orders),
        methodology_note="Binary order-level cosine similarity across top 250 active SKUs. High cosine affinity indicates co-purchase similarity, not causal cross-sell incrementality.",
        data={
            "supported": True,
            "selected_product": {"product_key": anchor_pk, **prod_meta[anchor_pk]},
            "anchor_products": anchor_list,
            "neighbors": neighbors,
            "network": {"nodes": nodes, "links": links},
        },
    )
