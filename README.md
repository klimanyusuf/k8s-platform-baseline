# k8s-platform-baseline

A baseline for running a service on Kubernetes safely. It has Terraform for the network and EKS control plane, and a Helm chart with production guardrails for the workload.

## What's in it

- **`terraform/`**: a VPC across two availability zones, with public and private subnets, NAT, and a private-endpoint EKS cluster that ships audit and authenticator logs. Inputs are validated (environment, name, CIDR).
- **`charts/app/`**: a stateless service chart with:
  - non-root user, read-only root filesystem, all capabilities dropped, seccomp RuntimeDefault
  - requests and limits on every container
  - rolling updates with `maxUnavailable: 0`
  - HPA (CPU), and a PodDisruptionBudget so node drains keep at least two pods up
  - readiness and liveness probes

## Validate

```bash
# Terraform (no AWS credentials needed for validation)
cd terraform
terraform init -backend=false
terraform fmt -check
terraform validate

# Helm
helm lint charts/app
helm template demo charts/app
pytest -q   # renders the chart and checks the guardrails
```

CI runs all of these on every pull request.

## Design decisions

- **Private API endpoint.** The control plane is reachable only from inside the VPC. Operators use a bastion or VPN.
- **Guardrails as tests, not review comments.** A chart change that drops `readOnlyRootFilesystem` fails CI.
- **`maxUnavailable: 0`.** Capacity never drops during a deploy. Cost is one extra pod per rollout.

## Not included, on purpose

- Node groups, IRSA roles and add-ons. They follow the same pattern and add length without new decisions.
- Argo CD / GitOps wiring. The chart is ready for it.
- A `terraform apply` run. Nothing here creates AWS resources; it is validated, not deployed.

## Limits

- The chart does not manage secrets. Use External Secrets Operator or the cloud secret manager.
- The NetworkPolicy default-deny is not included yet; it belongs in a platform-level policy.
