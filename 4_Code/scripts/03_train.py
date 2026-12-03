"""Train a melanoma-vs-nevus classifier on the ISIC 2019 train split.

  --film-aug none     standard augmentation only            -> "baseline" model
  --film-aug priors   + physical film overlay, prior ranges  -> robustness model (pilot only)
  --film-aug pool     + film overlay sampled from MEASURED plate optics (film_params.json)
  --exclude-product   leave one product's measured optics out of the pool (generalisation test)

Saves models/<name>.pt with weights, temperature (fit on validation), the validation operating
threshold for the target sensitivity, and validation AUROC. Same seed for every variant so the
only difference between baseline and robust models is the film augmentation.
Colab (free T4): efficientnet_b0 @320 px, 12 epochs on ~14k images is roughly 1-2 h.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score
from torch.utils.data import DataLoader, WeightedRandomSampler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sunshift import device as pick_device, ensure_dir, load_config  # noqa: E402
from sunshift.models import (ImageTable, build_model, eval_tf, fit_temperature, predict,  # noqa: E402
                             threshold_for_sensitivity, train_tf)
from sunshift.optics import FilmAugment, load_params  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--arch", default=None)
    ap.add_argument("--film-aug", choices=["none", "priors", "pool"], default="none")
    ap.add_argument("--exclude-product", default=None)
    ap.add_argument("--pool-json", default=None,
                    help="measured optics to sample (use the PILOT plates' file, e.g. data/film_params_pilot.json)")
    ap.add_argument("--name", default=None)
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--img-size", type=int, default=None)
    ap.add_argument("--max-train", type=int, default=0, help="subsample for smoke tests")
    ap.add_argument("--no-pretrained", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    M, P = cfg["model"], cfg["paths"]
    arch = args.arch or M["archs"][0]
    size = args.img_size or M["img_size"]
    epochs = args.epochs or M["epochs"]
    seed = cfg["dataset"]["seed"]
    torch.manual_seed(seed)
    np.random.seed(seed)
    dev = pick_device()

    sp = pd.read_csv(P["splits_csv"])
    tr, va = sp[sp.split == "train"], sp[sp.split == "val"]
    if args.max_train:
        tr = tr.groupby("label", group_keys=False).apply(lambda d: d.sample(min(len(d), args.max_train // 2), random_state=seed))

    aug = None
    if args.film_aug == "priors":
        aug = FilmAugment(None, p=M["film_aug_p"], seed=seed)
    elif args.film_aug == "pool":
        pool = load_params(args.pool_json or P["film_params_json"])
        pool = [p for p in pool if p.meta.get("product") in cfg["design"]["products"]]   # films only
        if args.exclude_product:
            pool = [p for p in pool if p.meta.get("product") != args.exclude_product]
        if not pool:
            raise SystemExit("film pool is empty: run 05_fit_optics.py first")
        aug = FilmAugment(pool, p=M["film_aug_p"], seed=seed)
        print(f"film pool: {len(pool)} measured plates")

    # class-balanced sampling (MEL is the minority class)
    w = np.where(tr.label.values == 1, 0.5 / tr.label.mean(), 0.5 / (1 - tr.label.mean()))
    sampler = WeightedRandomSampler(torch.tensor(w, dtype=torch.double), num_samples=len(tr), replacement=True)
    dl = DataLoader(ImageTable(tr.path, tr.label, train_tf(size, aug)), batch_size=M["batch_size"],
                    sampler=sampler, num_workers=M["num_workers"], drop_last=True)
    model = build_model(arch, pretrained=not args.no_pretrained).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=M["lr"], weight_decay=M["weight_decay"])
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=M["lr"], total_steps=epochs * len(dl), pct_start=0.15)
    lossf = torch.nn.BCEWithLogitsLoss()
    name = args.name or f"{arch}_{args.film_aug}" + (f"_no-{args.exclude_product}" if args.exclude_product else "")
    out = ensure_dir(P["models_dir"])
    best = {"auc": -1}
    hist = []
    for ep in range(epochs):
        model.train()
        t0, tot, n = time.time(), 0.0, 0
        for x, y in dl:
            x, y = x.to(dev), y.to(dev)
            loss = lossf(model(x).squeeze(1), y)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            tot += loss.item() * len(x)
            n += len(x)
        zv, _ = predict(model, va.path.tolist(), size, dev, num_workers=M["num_workers"])
        auc = roc_auc_score(va.label, zv)
        hist.append({"epoch": ep + 1, "train_loss": tot / max(n, 1), "val_auc": auc, "sec": time.time() - t0})
        print(f"[{name}] epoch {ep + 1}/{epochs} loss {tot / max(n, 1):.4f} val AUROC {auc:.4f} ({time.time() - t0:.0f}s)")
        if auc > best["auc"]:
            temp = fit_temperature(zv, va.label.values)
            best = {"auc": float(auc), "epoch": ep + 1, "temperature": temp,
                    "threshold": threshold_for_sensitivity(zv / temp, va.label.values, M["target_sensitivity"])}
            torch.save({"arch": arch, "state_dict": model.state_dict(), "img_size": size, "film_aug": args.film_aug,
                        "exclude_product": args.exclude_product, **best}, os.path.join(out, f"{name}.pt"))
    with open(os.path.join(out, f"{name}_history.json"), "w") as f:
        json.dump({"best": best, "history": hist}, f, indent=2)
    print("best:", best)


if __name__ == "__main__":
    main()
