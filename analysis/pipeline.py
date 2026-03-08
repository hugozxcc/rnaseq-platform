import pandas as pd
import numpy as np
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import pdist
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import plotly.graph_objects as go
import plotly.express as px
import json


def run_analysis(file_path, n_clusters):
    """
    Main analysis pipeline:
    1. Load & validate data
    2. Normalize
    3. PCA
    4. Hierarchical clustering
    5. Generate visualizations
    """

    # Step 1 — Load data
    if file_path.endswith('.tsv'):
        df = pd.read_csv(file_path, sep='\t', index_col=0)
    else:
        df = pd.read_csv(file_path, index_col=0)

    # Drop non-numeric columns if any
    df = df.select_dtypes(include=[np.number])

    if df.shape[0] < 2 or df.shape[1] < 2:
        raise ValueError("Dataset must have at least 2 genes and 2 samples.")

    n_genes, n_samples = df.shape

    # Step 2 — Normalize (log2 + z-score)
    df_log = np.log2(df + 1)  # log2 normalization
    scaler = StandardScaler()
    df_scaled = pd.DataFrame(
        scaler.fit_transform(df_log.T).T,
        index=df_log.index,
        columns=df_log.columns
    )

    # Step 3 — PCA on samples
    pca = PCA(n_components=min(3, n_samples - 1))
    pca_coords = pca.fit_transform(df_scaled.T)  # samples x components
    explained = pca.explained_variance_ratio_ * 100

    # Step 4 — Hierarchical clustering on samples
    sample_distances = pdist(df_scaled.T, metric='euclidean')
    linkage_matrix = linkage(sample_distances, method='ward')
    cluster_labels = fcluster(linkage_matrix, n_clusters, criterion='maxclust')
    cluster_assignments = {
        str(sample): int(label)
        for sample, label in zip(df_scaled.columns, cluster_labels)
    }

    # Step 5 — Generate PCA plot
    colors = px.colors.qualitative.Set2
    pca_traces = []
    for cluster_id in range(1, n_clusters + 1):
        mask = cluster_labels == cluster_id
        samples_in_cluster = [df_scaled.columns[i] for i, m in enumerate(mask) if m]
        coords = pca_coords[mask]
        pca_traces.append(go.Scatter(
            x=coords[:, 0].tolist(),
            y=coords[:, 1].tolist(),
            mode='markers+text',
            name=f'Cluster {cluster_id}',
            text=samples_in_cluster,
            textposition='top center',
            marker=dict(size=10, color=colors[cluster_id % len(colors)]),
        ))

    pca_layout = go.Layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(30,30,30,1)',
        font=dict(color='white'),
        xaxis=dict(title=f'PC1 ({explained[0]:.1f}%)', gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(title=f'PC2 ({explained[1]:.1f}%)' if len(explained) > 1 else 'PC2', gridcolor='rgba(255,255,255,0.1)'),
        legend=dict(bgcolor='rgba(0,0,0,0)'),
        height=500,
    )

    pca_data = json.loads(go.Figure(data=pca_traces, layout=pca_layout).to_json())

    # Step 6 — Generate Heatmap (top 50 most variable genes)
    top_genes = df_scaled.var(axis=1).nlargest(50).index
    heatmap_df = df_scaled.loc[top_genes]

    # Sort samples by cluster
    sorted_samples = sorted(df_scaled.columns, key=lambda s: cluster_assignments[str(s)])
    heatmap_df = heatmap_df[sorted_samples]

    heatmap_trace = go.Heatmap(
        z=heatmap_df.values.tolist(),
        x=heatmap_df.columns.tolist(),
        y=heatmap_df.index.tolist(),
        colorscale='RdBu_r',
        zmid=0,
        colorbar=dict(title='Z-score'),
    )

    heatmap_layout = go.Layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(30,30,30,1)',
        font=dict(color='white'),
        xaxis=dict(title='Samples', tickangle=45),
        yaxis=dict(title='Genes', autorange='reversed'),
        height=600,
    )

    heatmap_data = json.loads(go.Figure(data=[heatmap_trace], layout=heatmap_layout).to_json())

    return {
        'cluster_assignments': cluster_assignments,
        'pca_data': pca_data,
        'heatmap_data': heatmap_data,
        'dendrogram_data': {},  # placeholder for now
        'n_genes': n_genes,
        'n_samples': n_samples,
    }