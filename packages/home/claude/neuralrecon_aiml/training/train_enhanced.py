"""
train_enhanced.py
─────────────────────────────────────────────────────────────────────────────
Enhanced training script for NeuralRecon with:
  1. Drop-in swap to EnhancedNeuConNet (CrossViewAttention + ConfidenceGating)
  2. Automatic mixed precision (AMP) with GradScaler
  3. Cosine LR schedule with linear warm-up
  4. Gradient clipping (norm 1.0)
  5. EMA (exponential moving average) of weights for stable inference
  6. TensorBoard scalar/image logging at configurable intervals
  7. Distributed DataParallel support (mirrors original main.py structure)
  8. Checkpoint save/resume with best-model tracking by total_loss

Run (single GPU):
    python train_enhanced.py --cfg config/train.yaml

Run (multi-GPU):
    torchrun --nproc_per_node=4 train_enhanced.py --cfg config/train.yaml
"""

import argparse
import os
import time
from copy import deepcopy
from pathlib import Path

import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.utils.data import DataLoader
from torch.cuda.amp import GradScaler, autocast
from tensorboardX import SummaryWriter
from loguru import logger

# ── NeuralRecon originals (unchanged) ────────────────────────────────────────
from config import cfg, update_config
from datasets import transforms, find_dataset_def
from datasets.sampler import DistributedSampler
from models import NeuralRecon                        # original model — kept for comparison
from utils import tensor2float, save_scalars, DictAverageMeter, SaveScene, make_nograd_func
from ops.comm import synchronize, is_main_process

# ── New enhanced model ────────────────────────────────────────────────────────
from models.enhanced_neucon_network import EnhancedNeuConNet


# ─────────────────────────────────────────────────────────────────────────────
# EMA helper
# ─────────────────────────────────────────────────────────────────────────────

class ModelEMA:
    """
    Maintains an exponential moving average of model parameters.
    Inference with EMA weights typically gives lower loss than the raw model.

    Usage:
        ema = ModelEMA(model, decay=0.9999)
        # after each optimiser step:
        ema.update(model)
        # for evaluation:
        with ema.average_parameters():
            eval(ema.ema_model)
    """

    def __init__(self, model: torch.nn.Module, decay: float = 0.9999):
        self.decay = decay
        # Shadow model lives on CPU during EMA to save VRAM.
        self.ema_model = deepcopy(model).cpu()
        self.ema_model.eval()
        for p in self.ema_model.parameters():
            p.requires_grad_(False)

    @torch.no_grad()
    def update(self, model: torch.nn.Module):
        """Update shadow weights: shadow = decay * shadow + (1-decay) * online."""
        for ema_p, online_p in zip(self.ema_model.parameters(), model.parameters()):
            ema_p.data.mul_(self.decay).add_(online_p.cpu().data, alpha=1 - self.decay)

    def to(self, device):
        self.ema_model = self.ema_model.to(device)
        return self


# ─────────────────────────────────────────────────────────────────────────────
# Warm-up cosine LR schedule
# ─────────────────────────────────────────────────────────────────────────────

class WarmupCosineScheduler(torch.optim.lr_scheduler._LRScheduler):
    """
    Linear warm-up for `warmup_iters` steps, then cosine annealing to `eta_min`.
    More stable than the original epoch-based step-decay from NeuralRecon.
    """

    def __init__(self, optimizer, warmup_iters: int, total_iters: int, eta_min: float = 1e-7):
        self.warmup_iters = warmup_iters
        self.total_iters  = total_iters
        self.eta_min      = eta_min
        super().__init__(optimizer)

    def get_lr(self):
        step = self.last_epoch
        if step < self.warmup_iters:
            scale = (step + 1) / self.warmup_iters
            return [base_lr * scale for base_lr in self.base_lrs]
        progress = (step - self.warmup_iters) / max(1, self.total_iters - self.warmup_iters)
        cosine_factor = 0.5 * (1.0 + torch.cos(torch.tensor(torch.pi * progress)).item())
        return [self.eta_min + (base_lr - self.eta_min) * cosine_factor for base_lr in self.base_lrs]


# ─────────────────────────────────────────────────────────────────────────────
# Build enhanced model (drop-in swap)
# ─────────────────────────────────────────────────────────────────────────────

def build_model(cfg) -> torch.nn.Module:
    """
    Returns a NeuralRecon model whose NeuConNet is replaced by EnhancedNeuConNet.
    The backbone (MnasMulti) and GRU global-fusion wrapper are kept identical.
    """
    model = NeuralRecon(cfg)
    # Swap out the inner coarse-to-fine network only.
    model.neucon_net = EnhancedNeuConNet(cfg.MODEL)
    logger.info("NeuConNet replaced with EnhancedNeuConNet (CrossViewAttention + ConfidenceGating)")
    return model


# ─────────────────────────────────────────────────────────────────────────────
# Dataset + DataLoader (mirrors original main.py)
# ─────────────────────────────────────────────────────────────────────────────

def build_loaders(cfg, is_distributed: bool):
    MVSDataset = find_dataset_def(cfg.DATASET)
    train_transforms = transforms.Compose([
        transforms.RandomTranslation3D(),
        transforms.RandomRotation3D(),
        transforms.IntrinsicsPoseToProjection(cfg.TRAIN.N_VIEWS, 4),
        transforms.ToTensor(),
    ])
    val_transforms = transforms.Compose([
        transforms.IntrinsicsPoseToProjection(cfg.TEST.N_VIEWS, 4),
        transforms.ToTensor(),
    ])

    train_set = MVSDataset(cfg.TRAIN.PATH, 'train', train_transforms, cfg.TRAIN.N_VIEWS, len(cfg.MODEL.THRESHOLDS) - 1)
    val_set   = MVSDataset(cfg.TEST.PATH,  'val',   val_transforms,   cfg.TEST.N_VIEWS,  len(cfg.MODEL.THRESHOLDS) - 1)

    if is_distributed:
        train_sampler = DistributedSampler(train_set, shuffle=True)
        val_sampler   = DistributedSampler(val_set, shuffle=False)
    else:
        train_sampler = None
        val_sampler   = None

    train_loader = DataLoader(
        train_set, cfg.BATCH_SIZE,
        sampler=train_sampler,
        shuffle=(train_sampler is None),
        num_workers=cfg.TRAIN.N_WORKERS,
        pin_memory=True,
        drop_last=True,
    )
    val_loader = DataLoader(
        val_set, 1,
        sampler=val_sampler,
        shuffle=False,
        num_workers=cfg.TEST.N_WORKERS,
        pin_memory=True,
    )
    return train_loader, val_loader, train_sampler


# ─────────────────────────────────────────────────────────────────────────────
# Main training loop
# ─────────────────────────────────────────────────────────────────────────────

def train(args):
    update_config(cfg, args)
    torch.manual_seed(cfg.SEED)
    is_distributed = cfg.DISTRIBUTED

    if is_distributed:
        dist.init_process_group(backend='nccl')
        torch.cuda.set_device(args.local_rank)

    device = torch.device('cuda', args.local_rank) if torch.cuda.is_available() else torch.device('cpu')

    # ── Model ────────────────────────────────────────────────────────────────
    model = build_model(cfg).to(device)
    if is_distributed:
        model = DDP(model, device_ids=[args.local_rank], find_unused_parameters=True)

    ema = ModelEMA(model.module if is_distributed else model, decay=0.9999)

    # ── Optimizer + AMP ──────────────────────────────────────────────────────
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=cfg.TRAIN.LR,
        weight_decay=cfg.TRAIN.WD,
    )
    scaler = GradScaler()   # AMP gradient scaler

    train_loader, val_loader, train_sampler = build_loaders(cfg, is_distributed)
    total_iters = cfg.TRAIN.EPOCHS * len(train_loader)
    warmup_iters = min(500, total_iters // 20)

    scheduler = WarmupCosineScheduler(optimizer, warmup_iters, total_iters)

    # ── Resume ───────────────────────────────────────────────────────────────
    start_epoch = 0
    best_loss   = float('inf')
    ckpt_dir    = Path(cfg.LOGDIR)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    resume_path = ckpt_dir / 'latest.pth'

    if cfg.RESUME and resume_path.exists():
        ckpt = torch.load(resume_path, map_location=device)
        (model.module if is_distributed else model).load_state_dict(ckpt['model'])
        optimizer.load_state_dict(ckpt['optimizer'])
        scaler.load_state_dict(ckpt['scaler'])
        scheduler.load_state_dict(ckpt['scheduler'])
        start_epoch = ckpt['epoch'] + 1
        best_loss   = ckpt.get('best_loss', float('inf'))
        logger.info(f"Resumed from epoch {start_epoch}, best_loss={best_loss:.4f}")

    # ── TensorBoard ──────────────────────────────────────────────────────────
    writer = SummaryWriter(str(ckpt_dir)) if is_main_process() else None

    # ── SaveScene utility (unchanged from original) ───────────────────────────
    save_scene = SaveScene(cfg)

    global_step = start_epoch * len(train_loader)

    # ─────────────────────────────────────────────────────────────────────────
    for epoch in range(start_epoch, cfg.TRAIN.EPOCHS):
        if train_sampler is not None:
            train_sampler.set_epoch(epoch)

        model.train()
        avg_meter = DictAverageMeter()
        t0 = time.time()

        for batch_idx, sample in enumerate(train_loader):
            optimizer.zero_grad(set_to_none=True)

            # AMP forward pass.
            with autocast():
                outputs, loss_dict = model(sample, save_mesh=False)
                loss = loss_dict['total_loss']

            # AMP backward + gradient clip.
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()

            # EMA update.
            ema.update(model.module if is_distributed else model)

            loss_scalar = tensor2float(loss_dict)
            avg_meter.update(loss_scalar)
            global_step += 1

            if is_main_process() and global_step % cfg.SUMMARY_FREQ == 0:
                save_scalars(writer, 'train', loss_scalar, global_step)
                lr_now = scheduler.get_last_lr()[0]
                logger.info(
                    f"E{epoch} [{batch_idx}/{len(train_loader)}] "
                    f"loss={loss_scalar['total_loss']:.4f} lr={lr_now:.2e} "
                    f"t={time.time()-t0:.1f}s"
                )
                t0 = time.time()

        # ── Validation ───────────────────────────────────────────────────────
        if epoch % cfg.SAVE_FREQ == 0 and is_main_process():
            val_loss = _validate(model, val_loader, device, writer, epoch, save_scene, cfg)
            mean_train = avg_meter.mean()
            is_best = val_loss < best_loss
            if is_best:
                best_loss = val_loss

            # Save checkpoint.
            ckpt_data = {
                'epoch':     epoch,
                'model':     (model.module if is_distributed else model).state_dict(),
                'optimizer': optimizer.state_dict(),
                'scaler':    scaler.state_dict(),
                'scheduler': scheduler.state_dict(),
                'best_loss': best_loss,
            }
            torch.save(ckpt_data, ckpt_dir / 'latest.pth')
            if is_best:
                torch.save(ckpt_data, ckpt_dir / 'best.pth')
                logger.info(f"New best model at epoch {epoch}: val_loss={val_loss:.4f}")

            # Save EMA weights separately.
            torch.save(ema.ema_model.state_dict(), ckpt_dir / 'ema_latest.pth')

    if writer:
        writer.close()


@make_nograd_func
def _validate(model, val_loader, device, writer, epoch, save_scene, cfg):
    model.eval()
    avg = DictAverageMeter()
    for batch_idx, sample in enumerate(val_loader):
        with autocast():
            outputs, loss_dict = model(sample, save_mesh=(batch_idx == 0))
        avg.update(tensor2float(loss_dict))
        if batch_idx == 0 and writer:
            # Log incremental mesh visualisation for first batch.
            save_scene(outputs, sample, epoch)

    mean = avg.mean()
    if writer:
        save_scalars(writer, 'val', mean, epoch)
    logger.info(f"Validation epoch {epoch}: {mean}")
    return mean.get('total_loss', float('inf'))


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cfg', required=True, type=str)
    parser.add_argument('--local_rank', default=0, type=int)
    parser.add_argument('opts', nargs=argparse.REMAINDER, default=None)
    args = parser.parse_args()
    train(args)
