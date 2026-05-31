# Kubernetes — Edge Reader 3D Stitch / Reconstruction

Apply order:

```bash
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f pvc.yaml
kubectl apply -f backend-deployment.yaml
kubectl apply -f frontend-deployment.yaml
kubectl apply -f ingress.yaml
```

Replace `ghcr.io/your-org/*` image tags with your CI-built images.

Persistent volume holds: SQLite DB, mesh outputs, reconstruction sessions.

For GPU NeuralRecon workers, add a separate `Deployment` with `nvidia.com/gpu` limits.
