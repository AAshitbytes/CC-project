#!/usr/bin/env bash
# Run on each Ubuntu VM, including the combined controller/private VM, never on the laptop host.
set -euo pipefail
[[ "$(id -u)" -eq 0 ]] || { echo "Run with sudo"; exit 1; }
kind="${1:-}"; runtime="${2:-docker}"; controller_ip="${3:-}"
[[ "$kind" == private || "$kind" == public ]] || { echo "Usage: sudo $0 private|public docker|k3s CONTROLLER_IPV4_CIDR"; exit 1; }
[[ "$runtime" == docker || "$runtime" == k3s ]] || exit 1
python3 -c 'import ipaddress,sys; ipaddress.IPv4Network(sys.argv[1],strict=False)' "$controller_ip"
apt-get update
apt-get install -y docker.io openssh-server curl python3 ufw
systemctl enable --now docker ssh
id deploy >/dev/null 2>&1 || useradd -m -s /bin/bash deploy
usermod -aG docker deploy
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
touch /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys
chmod 600 /home/deploy/.ssh/authorized_keys
install -m 0755 -o root -g root "$(dirname "$0")/hybrid-firewall" /usr/local/sbin/hybrid-firewall
echo "deploy ALL=(root) NOPASSWD: /usr/local/sbin/hybrid-firewall" > /etc/sudoers.d/hybrid-firewall
chmod 440 /etc/sudoers.d/hybrid-firewall
visudo -cf /etc/sudoers.d/hybrid-firewall
ufw allow from "$controller_ip" to any port 22 proto tcp comment 'controller ssh'
echo "UFW not enabled or reset by this script. Verify administrator SSH rules before enabling from VM console."
if [[ "$runtime" == k3s ]]; then
    echo "Install single-node K3s separately per README, then allow deploy to run k3s (root-equivalent lab privilege)."
fi
echo "Add both controller public keys to /home/deploy/.ssh/authorized_keys and verify SSH from the controller."
