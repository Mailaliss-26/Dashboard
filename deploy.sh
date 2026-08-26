#!/usr/bin/env bash
# =============================================================================
# deploy.sh
# Manual version of what the CI/CD pipeline (.github/workflows/deploy.yml)
# does automatically. Useful to run live on EC2 during a demo/viva to show
# the exact same steps happening in real time.
#
# Usage (run on the EC2 instance, inside the VPC):
#   chmod +x deploy.sh
#   ./deploy.sh
# =============================================================================
set -euo pipefail

AWS_REGION="ap-southeast-2"
ECR_REGISTRY="658530108265.dkr.ecr.ap-southeast-2.amazonaws.com"
ECR_REPOSITORY="maila1"
IMAGE_TAG="${1:-latest}"
CONTAINER_NAME="deployment-pulse"

echo "▶ Logging in to Amazon ECR ($ECR_REGISTRY)..."
aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "$ECR_REGISTRY"

echo "▶ Pulling image $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG ..."
docker pull "$ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG"

echo "▶ Stopping old container (if running)..."
docker stop "$CONTAINER_NAME" 2>/dev/null || true
docker rm "$CONTAINER_NAME" 2>/dev/null || true

echo "▶ Starting new container, bound to localhost:5000 only..."
# Bound to 127.0.0.1 so the container is ONLY reachable via the Nginx
# reverse proxy in front of it — not directly exposed to the internet.
# This is what the Security Group / VPC setup enforces at the network layer.
docker run -d \
  --name "$CONTAINER_NAME" \
  --restart unless-stopped \
  -p 127.0.0.1:5000:5000 \
  "$ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG"

echo "▶ Cleaning up old dangling images..."
docker image prune -f

echo "✔ Deployed. Verifying health check..."
sleep 2
curl -fs http://127.0.0.1:5000/health && echo -e "\n✔ App is healthy."
echo "✔ Nginx will now serve this container at your domain."
