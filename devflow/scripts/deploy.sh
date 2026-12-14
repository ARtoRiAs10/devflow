#!/usr/bin/env bash
# Manual deployment script — useful when you want to deploy without git push
# Usage: AWS_PROFILE=my-profile bash scripts/deploy.sh

set -euo pipefail

CLUSTER="${CLUSTER:-devflow-cluster}"
SERVICES=("devflow-user-service" "devflow-product-service" "devflow-frontend")

echo "==> Forcing new ECS deployment on cluster: $CLUSTER"
for svc in "${SERVICES[@]}"; do
    echo "    Updating service: $svc"
    aws ecs update-service \
        --cluster "$CLUSTER" \
        --service "$svc" \
        --force-new-deployment \
        --output text --query 'service.serviceName'
done

echo "==> Waiting for all services to stabilise..."
aws ecs wait services-stable \
    --cluster "$CLUSTER" \
    --services "${SERVICES[@]}"

echo "==> Deployment complete!"
