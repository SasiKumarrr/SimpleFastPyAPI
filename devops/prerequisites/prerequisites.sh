#!/bin/bash

set -e

while sudo fuser /var/lib/dpkg/lock >/dev/null 2>&1 ; do
  echo "Waiting for other apt processes to finish..."
  sleep 5
done

echo "Updating APT..."
sudo apt-get update -y

# 1. Install dependencies
echo "Installing dependencies..."
sudo apt-get install -y ca-certificates curl unzip jq gnupg lsb-release apt-transport-https software-properties-common

# 2. Install kubectl if not installed
if ! command -v kubectl &> /dev/null; then
    echo "Installing kubectl..."
    curl -LO "https://storage.googleapis.com/kubernetes-release/release/$(curl -s https://storage.googleapis.com/kubernetes-release/release/stable.txt)/bin/linux/amd64/kubectl"
    chmod +x ./kubectl
    sudo mv ./kubectl /usr/local/bin/kubectl
    kubectl version --client
else
    echo "kubectl already installed: $(kubectl version --client --short)"
fi

# 3. Install Helm if not installed
if ! command -v helm &> /dev/null; then
    echo "Installing Helm..."
    curl -fsSL -o get_helm.sh https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3
    chmod 700 get_helm.sh
    ./get_helm.sh
    rm -f get_helm.sh
else
    echo "Helm already installed: $(helm version --short)"
fi

# 4. Setup Docker repository & install Docker if not installed
if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    sudo install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo tee /etc/apt/keyrings/docker.asc > /dev/null
    sudo chmod a+r /etc/apt/keyrings/docker.asc

    echo \
      "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
      $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
      sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

    sudo apt-get update -y
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

    echo "Adding current user to docker group..."
    sudo usermod -aG docker $USER
else
    echo "Docker already installed: $(docker --version)"
fi

# 5. Install cloud-specific CLI
if [[ "$PLATFORM" == "azure" ]]; then
    if ! command -v az &> /dev/null; then
        echo "Installing Azure CLI..."
        curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash
    else
        echo "Azure CLI already installed: $(az version | jq -r '.\"azure-cli\"')"
    fi
elif [[ "$PLATFORM" == "aws" ]]; then
    if ! command -v aws &> /dev/null; then
        echo "Installing AWS CLI..."
        curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
        unzip awscliv2.zip
        sudo ./aws/install
        rm -rf aws awscliv2.zip
    else
        echo "AWS CLI already installed: $(aws --version)"
    fi
else
    echo "Unknown platform: $PLATFORM (skipping cloud CLI install)"
fi

echo "Setup Complete. Please reboot or restart the runner to apply Docker permissions."
