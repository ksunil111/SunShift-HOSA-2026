"""Classifier construction, data loading, inference and the MONET concept probe."""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T

MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def build_model(arch: str, pretrained: bool = True) -> torch.nn.Module:
    import timm
    return timm.create_model(arch, pretrained=pretrained, num_classes=1)


def train_tf(size: int, film_aug=None):
    ops = [T.RandomResizedCrop(size, scale=(0.6, 1.0), ratio=(0.85, 1.18)),
           T.RandomHorizontalFlip(), T.RandomVerticalFlip(), T.RandomRotation(180),
           T.ColorJitter(0.15, 0.15, 0.10, 0.02)]
    if film_aug is not None:
        ops.append(film_aug)          # physical film AFTER generic jitter, BEFORE tensor conversion
    ops += [T.ToTensor(), T.Normalize(MEAN, STD)]
    return T.Compose(ops)


def eval_tf(size: int):
    return T.Compose([T.Resize(size), T.CenterCrop(size), T.ToTensor(), T.Normalize(MEAN, STD)])


class ImageTable(Dataset):
    def __init__(self, paths, labels=None, tf=None):
        self.paths = list(paths)
        self.labels = None if labels is None else np.asarray(labels, np.float32)
        self.tf = tf

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        img = Image.open(self.paths[i]).convert("RGB")
        x = self.tf(img)
        y = -1.0 if self.labels is None else self.labels[i]
        return x, torch.tensor(y)


@torch.no_grad()
def predict(model, paths, size: int, device: str, batch_size: int = 32, num_workers: int = 0,
            temperature: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Return calibrated logits (logit / temperature) and pre-logit embeddings for each path."""
    model.eval().to(device)
    dl = DataLoader(ImageTable(paths, tf=eval_tf(size)), batch_size=batch_size, num_workers=num_workers)
    logits, embs = [], []
    for x, _ in dl:
        x = x.to(device)
        feats = model.forward_features(x)
        pre = model.forward_head(feats, pre_logits=True)
        out = model.get_classifier()(pre).squeeze(1)
        logits.append((out / temperature).cpu().numpy())
        embs.append(pre.cpu().numpy())
    return np.concatenate(logits), np.concatenate(embs)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    """Temperature scaling (Guo et al., 2017) on validation logits: minimise NLL over T > 0."""
    from scipy.optimize import minimize_scalar
    z, y = np.asarray(logits, float), np.asarray(y, float)

    def nll(t):
        p = 1 / (1 + np.exp(-z / t))
        p = np.clip(p, 1e-7, 1 - 1e-7)
        return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))

    return float(minimize_scalar(nll, bounds=(0.05, 20), method="bounded").x)


def threshold_for_sensitivity(logits: np.ndarray, y: np.ndarray, target: float) -> float:
    """Highest logit threshold whose sensitivity on (y==1) is still >= target."""
    pos = np.sort(np.asarray(logits)[np.asarray(y) == 1])
    k = int(np.floor((1 - target) * len(pos)))
    return float(pos[min(k, len(pos) - 1)] - 1e-6)


def load_checkpoint(path: str, device: str = "cpu"):
    ck = torch.load(path, map_location=device, weights_only=False)
    m = build_model(ck["arch"], pretrained=False)
    m.load_state_dict(ck["state_dict"])
    return m, ck


# --------------------------------------------------------------------------- MONET
class MonetProbe:
    """Zero-shot concept scores from MONET (Kim et al., 2024, Nature Medicine), a CLIP ViT-L/14
    trained on 105,550 dermatology image-text pairs. Score = cosine(image, concept prompt).
    Only differences between conditions of the same lesion are interpreted."""

    def __init__(self, hf_id: str, device: str):
        from transformers import AutoModelForZeroShotImageClassification, AutoProcessor
        self.proc = AutoProcessor.from_pretrained(hf_id)
        self.model = AutoModelForZeroShotImageClassification.from_pretrained(hf_id).to(device).eval()
        self.device = device

    @torch.no_grad()
    def scores(self, paths, concepts, batch: int = 16) -> pd.DataFrame:
        prompts = [f"This is a dermatology image of {c}" for c in concepts]
        t = self.proc(text=prompts, return_tensors="pt", padding=True).to(self.device)
        tf = self.model.get_text_features(**t)
        tf = tf / tf.norm(dim=-1, keepdim=True)
        rows = []
        for i in range(0, len(paths), batch):
            ims = [Image.open(p).convert("RGB") for p in paths[i:i + batch]]
            px = self.proc(images=ims, return_tensors="pt").to(self.device)
            f = self.model.get_image_features(**px)
            f = f / f.norm(dim=-1, keepdim=True)
            rows.append((f @ tf.T).cpu().numpy())
        return pd.DataFrame(np.concatenate(rows), columns=list(concepts))
