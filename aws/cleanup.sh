#!/bin/bash
# Deletes everything setup.sh made. Take all your screenshots first: this cannot be undone.
#   bash aws/cleanup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
[[ -f aws/settings.env ]] && source aws/settings.env

read -rp "Type DELETE to remove the project and its database: " ANSWER
[[ $ANSWER == DELETE ]] || { echo "Nothing was deleted."; exit 1; }

# Passwords you added by hand would stop CloudFormation from deleting the users.
for user in ob-frontend-user ob-backend-user ob-dba-user ob-security-user; do
  aws iam delete-login-profile --user-name "$user" 2> /dev/null || true
  for policy in $(aws iam list-attached-user-policies --user-name "$user" --query 'AttachedPolicies[].PolicyArn' --output text 2> /dev/null || true); do
    aws iam detach-user-policy --user-name "$user" --policy-arn "$policy"
  done
done

for stack in ob-main ob-registry; do
  echo "Deleting $stack..."
  aws cloudformation delete-stack --stack-name "$stack"
  aws cloudformation wait stack-delete-complete --stack-name "$stack"
done
aws ec2 delete-key-pair --key-name ob-key > /dev/null
if [[ -n ${SITE:-} ]]; then
  CERT=$(aws acm list-certificates --certificate-statuses PENDING_VALIDATION ISSUED \
    --query "CertificateSummaryList[?DomainName=='$SITE'] | [0].CertificateArn" --output text)
  [[ $CERT == None ]] || aws acm delete-certificate --certificate-arn "$CERT"
fi
echo "AWS is clean. Also remove the Cloudflare DNS records, rules and tunnel, and the ob-admin user if you are finished with it."
