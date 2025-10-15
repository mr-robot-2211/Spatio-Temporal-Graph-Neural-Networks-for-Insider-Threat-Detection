import numpy as np
import torch
from src.data_loader import get_dataloaders
from src.graph_builder import build_similarity_graph
from src.model import STGNN
from src.train_eval import train, anomaly_detection
from src.utils import get_device

device = get_device()

# --- Step 1: Load and preprocess data ---
csv_path = "data/ExtractedData/user_features.csv"
train_loader, val_loader, test_loader, users, timestamps = get_dataloaders(
    csv_path=csv_path,
    top_k_users=1000,     # choose based on inspect_users output
    time_agg='D',         # 'D' daily reduces T; use 'H' if you want hourly
    batch_size=8,
    window=10,
    horizon=1
)

# --- Step 2: Build similarity graph ---
print("Building similarity graph...")
# Extract one batch to compute adjacency
for X_batch, _ in train_loader:
    X_np = X_batch.numpy()
    break
edge_index, edge_weight = build_similarity_graph(X_np)
edge_index, edge_weight = edge_index.to(device), edge_weight.to(device)

# --- Step 3: Define and train model ---
N = X_np.shape[2]  # number of users
F = X_np.shape[3]  # number of features
model = STGNN(num_nodes=N, input_dim=F, hidden_dim=64).to(device)

train(model, train_loader, val_loader, edge_index, edge_weight, device, epochs=10)

# --- Step 4: Evaluate and compute anomaly scores ---
model.load_state_dict(torch.load("best_model.pt"))
scores, preds = anomaly_detection(model, test_loader, edge_index, edge_weight, device)
