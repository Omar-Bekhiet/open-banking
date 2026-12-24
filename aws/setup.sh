#!/bin/bash
# Builds the whole project on AWS. Run it in AWS CloudShell (us-east-1):
#   bash aws/setup.sh
# Safe to run again: it continues or updates instead of starting over.
set -euo pipefail
cd "$(dirname "$0")/.."
export AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
CONFIG=aws/settings.env

step() { echo; echo "=== $* ==="; }

WHO=$(aws sts get-caller-identity --query Arn --output text)
if [[ $WHO == *:root ]]; then
  echo "You are signed in as root. Sign in as ob-admin and run this again."; exit 1
fi
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)

# Ask once and remember. Delete aws/settings.env to be asked again.
if [[ ! -f $CONFIG ]]; then
  read -rp "Site address, for example bank.yourdomain.com: " SITE
  read -rp "Your laptop's public IPv4 address (from https://checkip.amazonaws.com): " MYIP
  read -rp "GitHub username (press Enter to skip for now): " OWNER
  read -rp "GitHub repo name [open-banking]: " REPO
  SITE=${SITE,,}; SITE=${SITE#https://}; SITE=${SITE%/}
  [[ $SITE =~ ^([a-z0-9-]+\.)+[a-z]{2,}$ ]] || { echo "That site address does not look right."; exit 1; }
  [[ $MYIP =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || { echo "That is not an IPv4 address."; exit 1; }
  printf 'SITE=%q\nSSH_CIDR=%q\nOWNER=%q\nREPO=%q\n' "$SITE" "$MYIP/32" "$OWNER" "${REPO:-open-banking}" > "$CONFIG"
fi
source "$CONFIG"

step "1/5 HTTPS certificate for $SITE"
CERT=$(aws acm list-certificates --certificate-statuses PENDING_VALIDATION ISSUED \
  --query "CertificateSummaryList[?DomainName=='$SITE'] | [0].CertificateArn" --output text)
if [[ $CERT == None ]]; then
  CERT=$(aws acm request-certificate --domain-name "$SITE" --validation-method DNS --query CertificateArn --output text)
fi
RECORD=None
for _ in {1..20}; do
  RECORD=$(aws acm describe-certificate --certificate-arn "$CERT" \
    --query 'Certificate.DomainValidationOptions[0].ResourceRecord.[Name,Value]' --output text)
  [[ $RECORD == None* ]] || break
  sleep 3
done
read -r NAME VALUE <<< "$RECORD"
echo "In Cloudflare > DNS, add this record. Set Proxy to 'DNS only' (grey cloud):"
echo "  Type:   CNAME"
echo "  Name:   ${NAME%.}"
echo "  Target: ${VALUE%.}"
echo "Add it now. The script carries on meanwhile."

step "2/5 Image storage"
aws cloudformation deploy --stack-name ob-registry --template-file aws/registry.yaml --no-fail-on-empty-changeset

step "3/5 Build and upload the images"
REGISTRY=$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
for name in web gateway bank-a bank-b; do
  docker build -q -t "$REGISTRY/ob-$name:latest" "./$name"
  docker push -q "$REGISTRY/ob-$name:latest"
done

step "4/5 SSH key and certificate check"
if ! aws ec2 describe-key-pairs --key-names ob-key > /dev/null 2>&1; then
  (umask 077; aws ec2 create-key-pair --key-name ob-key --key-type ed25519 --query KeyMaterial --output text > ~/ob-key.pem)
  echo "Saved ob-key.pem. Download it: CloudShell Actions > Download file > ob-key.pem"
fi
echo "Waiting for the certificate. If this takes over 10 minutes, check the Cloudflare record."
aws acm wait certificate-validated --certificate-arn "$CERT"

step "5/5 Network, database, jump server, load balancer, containers, IAM"
echo "This usually takes 10 to 20 minutes. Press a key now and then so CloudShell stays open."
aws cloudformation deploy --stack-name ob-main --template-file aws/main.yaml \
  --capabilities CAPABILITY_NAMED_IAM --disable-rollback --no-fail-on-empty-changeset \
  --parameter-overrides CertificateArn="$CERT" SshCidr="$SSH_CIDR" GitHubOwner="$OWNER" GitHubRepo="$REPO"

step "Done"
aws cloudformation describe-stacks --stack-name ob-main --query 'Stacks[0].Outputs[].[OutputKey,OutputValue]' --output table
echo "Next: in Cloudflare add a CNAME for $SITE pointing to LoadBalancer, with Proxy ON."
