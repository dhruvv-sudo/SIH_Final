# Deployment security baseline

These manifests implement the SEC-05 network and workload-isolation design. They are deployment artifacts, not a substitute for review of the target cluster, cloud account, WAF, egress gateway, or firewall.

## Kubernetes
- Apply `k8s/00-default-deny.yaml` first in the application namespace.
- Apply `k8s/10-network-policies.yaml` after labeling namespaces and workloads.
- Use the `documind-worker` Pod Security settings as the minimum worker profile.
- Route provider traffic through an approved egress gateway and label that gateway namespace `documind.io/egress-gateway=true`.

## Docker Compose
- `docker-compose.security.yml` is a local or single-host baseline.
- It keeps data services on an internal network and does not publish worker, database, Redis, or Neo4j ports.
- Production deployments must use the cluster/cloud network policy equivalent and must not use Compose as the only isolation control.

## Required labels and identities
Workloads must use separate service identities for API and worker. The policy selectors assume:
- API: `app.kubernetes.io/name=documind-api`
- Worker: `app.kubernetes.io/name=documind-worker`
- PostgreSQL: `app.kubernetes.io/name=postgres`
- Redis: `app.kubernetes.io/name=redis`
- Neo4j: `app.kubernetes.io/name=neo4j`

## Verification
Before deployment, verify external exposure, east-west reachability, worker egress, DNS behavior, resource limits, and denied-connection alerts. The manifests intentionally do not contain production credentials or provider addresses.
