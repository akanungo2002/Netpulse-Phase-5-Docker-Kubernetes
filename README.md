# NetPulse

NetPulse is a network operations dashboard for Cisco infrastructure inventory and active alerts. It provides a React frontend, FastAPI backend, PostgreSQL datastore, and a SNMPv3 poller.

## Features

- View and manage network device inventory
- View critical, warning, and informational alerts
- Collect device data with an SNMPv3 poller
- Persist devices and alerts in PostgreSQL
- Run locally with Docker Compose or deploy with Kubernetes
- Seed demo devices and alerts for testing

## Architecture

```text
Browser
  |
  | /api/*
  v
React + nginx frontend
  |
  v
FastAPI backend --> PostgreSQL
  ^
  |
SNMPv3 poller
```

## Repository Layout

```text
backend/     FastAPI application and PostgreSQL integration
frontend/    React dashboard served by nginx
poller/      SNMPv3 polling service
k8s/         Kubernetes namespace, configuration, storage, and workloads
docker-compose.yml
.env.example
```

## Prerequisites

Choose one deployment method:

### Docker Compose

- Docker Engine
- Docker Compose

### Kubernetes

- Kubernetes cluster
- `kubectl`
- Docker, if using Minikube with the Docker driver
- Minikube, if running a local cluster

## Configuration

Copy the example environment file before starting Docker Compose:

```bash
cp .env.example .env
```

Update the values:

```dotenv
SNMP_TARGET=192.0.2.10
SNMP_USER=netpulse-user
SNMP_AUTH_KEY=replace-with-device-auth-key
POLL_INTERVAL=30
```

- `SNMP_TARGET`: IP address or hostname of the SNMPv3 device
- `SNMP_USER`: SNMPv3 username
- `SNMP_AUTH_KEY`: SNMPv3 authentication key
- `POLL_INTERVAL`: Polling interval in seconds

For Kubernetes, update the secrets and values in `k8s/01-config-secret.yaml` before deployment. The checked-in secret is for lab use only and must not contain production credentials.

## Run with Docker Compose

Build and start the complete stack:

```bash
cd netpulse-k8s-lab
docker compose up --build -d
```

Open:

- Dashboard: http://localhost:8080
- Backend Swagger UI: http://localhost:8000/docs
- Backend health: http://localhost:8000/health

View status and logs:

```bash
docker compose ps
docker compose logs -f
```

Stop the stack:

```bash
docker compose down
```

To remove the PostgreSQL volume and reset its data:

```bash
docker compose down -v
```

## Run with Kubernetes

Start a local Minikube cluster:

```bash
minikube start --driver=docker
```

Build or load the application images into Minikube:

```bash
docker compose build
minikube image load netpulse-backend:v1
minikube image load netpulse-frontend:v1
minikube image load netpulse-poller:v1
```

Deploy all manifests:

```bash
kubectl apply -f k8s
```

Check the workload status:

```bash
kubectl get pods,svc,pvc -n netpulse
```

The frontend is exposed through a NodePort on port `30080`:

```text
http://<minikube-node-ip>:30080
```

For this lab, the Minikube node IP may be:

```text
http://192.168.49.2:30080
```

Verify the URL:

```bash
curl http://192.168.49.2:30080/
```

Watch pod logs:

```bash
kubectl logs -n netpulse deployment/netpulse-backend
kubectl logs -n netpulse deployment/netpulse-poller
```

Remove the deployment:

```bash
kubectl delete -f k8s
```

## Demo Data

Seed the database with sample devices and alerts:

```bash
curl -X POST http://localhost:8000/seed-demo
```

From Kubernetes, forward the backend service or run:

```bash
kubectl port-forward -n netpulse svc/netpulse-backend 8000:8000
curl -X POST http://localhost:8000/seed-demo
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Backend health check |
| `GET` | `/devices` | List managed devices |
| `POST` | `/devices` | Add or update a device |
| `PUT` | `/devices/{address}` | Update a device |
| `DELETE` | `/devices/{address}` | Delete a device |
| `GET` | `/alerts` | List alerts |
| `POST` | `/seed-demo` | Seed demo devices and alerts |
| `GET` | `/docs` | Swagger API documentation |

## Troubleshooting

### Container not starting

```bash
docker compose ps
docker compose logs backend postgres poller
```

Confirm the database health check passes before troubleshooting backend startup.

### Kubernetes pod stuck in `ImagePullBackOff`

Load local images into the Minikube runtime:

```bash
minikube image load netpulse-backend:v1
minikube image load netpulse-frontend:v1
minikube image load netpulse-poller:v1
```

### SNMP collection fails

- Confirm the SNMP target is reachable from the poller container or pod.
- UDP port `161` must allow SNMP traffic.
- Verify the SNMPv3 username and authentication key.
- The default lab target `192.0.2.10` is a documentation address and may not respond.

### Kubernetes NodePort is unreachable

```bash
minikube status
kubectl get svc -n netpulse
kubectl get pods -n netpulse
minikube ip
```

Make sure the cluster is running and the frontend pods are ready.

## Security Notes

- Replace lab database credentials before production use.
- Do not commit `.env` or real SNMP keys.
- Replace Kubernetes `stringData` secrets with Kubernetes Secrets or a secret manager.
- Restrict PostgreSQL and Kubernetes API access through appropriate network and RBAC policies.
