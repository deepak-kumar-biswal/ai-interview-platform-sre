# Observability

- Prometheus + Grafana via kube-prometheus-stack (Helmfile)
- /metrics exposed on all services; ServiceMonitors included in charts
- Realtime service exports basic counters
- Optional: add OpenTelemetry exporters to send traces to X-Ray

## Bring up monitoring
```bash
aws eks update-kubeconfig --name aiint-dev-eks --region us-east-1
helmfile -f helmfile.d/dev/helmfile.yaml apply
# Grafana LB will be created; get its hostname:
kubectl -n monitoring get svc kube-prometheus-stack-grafana -o wide
# Default credentials are set by the chart; change via values for production.
```
