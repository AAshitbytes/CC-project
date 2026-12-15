# CloudBridge: Simple setup — one VirtualBox VM + one Azure VM

This guide is for a **classroom lab**, not a production service. No Azure CLI is required. You create each VM yourself; CloudBridge manages sample-app deployments and portal-created UFW rules.

## What you need

- A laptop with VirtualBox and an Ubuntu Server ISO. 8 GB laptop RAM can work with a 4 GB local VM, though performance varies; 16 GB is more comfortable.
- An Azure subscription with permission to create a VM and its network security group (NSG). Azure resources can cost money, including disks and public IPs. Check charges and delete the lab resource group when finished.
- Internet access for VM packages and an account/repository to host this project for Jenkins. GitHub repositories are fine; **do not use GitHub Actions**.
- A 64-bit x86 Ubuntu Server VM on both sides. The provided Docker build is not configured for cross-architecture images.

## Design

```
 Laptop browser
     │ SSH tunnel (8000 dashboard, 8080 Jenkins)
     ▼
 ┌──────────────────────────────────────────┐
 │ ONE VirtualBox Ubuntu VM                 │
 │ Dashboard + Jenkins + Docker sample + UFW │
 └───────────────────┬──────────────────────┘
                     │ SSH over Internet
                     ▼
            Azure NSG: allow selected traffic once
                     ▼
 ┌──────────────────────────────────────────┐
 │ ONE Azure Ubuntu VM                      │
 │ Docker sample + UFW                       │
 └──────────────────────────────────────────┘
```

You can deploy Private (local VM), Public (Azure), or Hybrid (both). For private deployment, Jenkins connects over SSH to `127.0.0.1` — the **same local VM**, not a second VM. This is a shared management/workload demonstration: if the local VM stops, dashboard, Jenkins and the local workload stop together.

An SSH deployment connection manages two environments. If the professor expects a direct application-to-application hybrid network or private VPN, clarify this: a separate WireGuard setup would be needed. It is not automatically provisioned in this simplified version.

## 1. Create the local VirtualBox VM

1. Create one Ubuntu Server 24.04 x86-64 VM, with approximately 4 GB RAM, 2 CPUs and 30 GB disk. Install OpenSSH Server during setup.
2. In VirtualBox VM settings add **Adapter 1 = NAT** (Internet), and **Adapter 2 = Host-only** (laptop access). In VirtualBox's network tools create a host-only network if needed; enable DHCP or give the host-only interface a static address. Keep NAT as the default route.
3. Start the VM and log in using its console. Run:
```bash
sudo apt update
sudo apt install -y openssh-server
sudo systemctl enable --now ssh
ip -br -4 address
```
Find the host-only IP. This guide calls it `LOCAL_VM_IP` (e.g. 192.168.56.101); the laptop host-only interface might be 192.168.56.1. Values depend on your network.

4. From a laptop terminal, test SSH (use your own username):
```bash
ssh STUDENT_USER@LOCAL_VM_IP
```
Before accepting a new host key, compare its fingerprint with the one displayed on the VirtualBox console:
```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```
If SSH fails, fix VirtualBox networking first. From here on, commands labelled **local VM** run inside it via SSH or VM console.

5. Extract this ZIP on the laptop, then copy the project folder to your local VM. Example from the laptop (adjust paths and IP):
```bash
scp -r hybrid-cloud-simple STUDENT_USER@LOCAL_VM_IP:~/
```
Or upload the project to a trusted Git repository and clone it inside the VM. Go to the project folder:
```bash
cd ~/hybrid-cloud-simple
```

## 2. Create the Azure VM

1. In https://portal.azure.com create a dedicated resource group such as `cloudbridge-lab`.
2. Create an Ubuntu Server 24.04 x86-64 VM (22.04 is also suitable). A modest size with roughly 2 GB RAM can work for the Docker workload. Use SSH public-key authentication and save the generated admin private key securely.
3. Give it a public IPv4 address. On the VM network settings use a dedicated NSG, and add two **inbound** rules in the Azure portal:
   - **TCP 22 / SSH:** source = your laptop/local VM Internet egress public IPv4 address as `YOUR_PUBLIC_IP/32`. If this differs between laptop and local VM, allow each required trusted source separately.
   - **TCP 8081:** source = the laptop/browser public IPv4 as `YOUR_PUBLIC_IP/32` (for testing the deployed sample).
   Use specific trusted IPs, not open SSH to the world. The IP is your Internet-facing IP, **not** the VM's host-only address. If it changes, update the Azure NSG and UFW rules. Check any subnet NSG as well as the NIC NSG.
4. Save the Azure VM public IP and admin username (e.g. `azureuser`). From your laptop or local VM, verify SSH with the admin key:
```bash
ssh -i PATH_TO_AZURE_ADMIN_KEY azureuser@AZURE_VM_PUBLIC_IP
```
Verify the host key fingerprint using Azure's trusted console/serial console or another trusted channel before accepting it. Don't paste private keys into chat or commit them.

**Why two firewalls?** The NSG filters traffic at Azure's network layer; UFW filters on Ubuntu. An allow in one does not override a deny in the other. The dashboard will edit **only UFW**, so Azure must allow the port first. If you choose another port in the dashboard, permit it in the NSG too.

## 3. Install Jenkins on the local VM

In the project folder on the local VM:
```bash
chmod +x scripts/*.sh
./scripts/install-controller.sh
```
The script installs Java, Docker, Jenkins and prerequisites. Jenkins receives Docker access, which is **root-equivalent**; use only this isolated lab VM and trusted source code.

Check Jenkins and Docker:
```bash
sudo systemctl status jenkins --no-pager
sudo -u jenkins -H docker info
sudo ss -ltnp | grep 8080
```
Jenkins must listen on **127.0.0.1:8080** only. If it doesn't, correct the Jenkins service listen address before continuing. Retrieve the initial password:
```bash
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

On the **laptop**, open a second terminal and keep this tunnel running:
```bash
ssh -N -L 8000:127.0.0.1:8000 -L 8080:127.0.0.1:8080 STUDENT_USER@LOCAL_VM_IP
```
Open http://127.0.0.1:8080 on the laptop. Unlock Jenkins; install suggested plugins including Git and Pipeline; create an admin user. Do not disable Jenkins security. In the Jenkins user profile, under Security → API Token, generate a token for the portal and keep it private.

## 4. Prepare the *same* local VM as a deployment target

Still on the local VM in the project folder:
```bash
sudo bash scripts/setup-target.sh private docker 127.0.0.1/32
```
This creates a dedicated `deploy` user, installs the UFW helper, allows loopback SSH, and adds `deploy` to the Docker group. **Docker access is root-equivalent**. The script does not enable/reset UFW.

Before enabling UFW, explicitly allow SSH from the laptop's **host-only** IP as well. Use the VM console, so you can recover if SSH is interrupted:
```bash
sudo ufw allow from LAPTOP_HOST_ONLY_IP/32 to any port 22 proto tcp
sudo ufw status verbose
sudo ufw enable
sudo ufw status numbered
```
Do not allow port 8081 manually here if you want to demo the dashboard opening it. The example app is exposed using Docker host networking, so the host's UFW INPUT rules apply.

## 5. Prepare the Azure VM as a deployment target

From the laptop, copy the two helper files into the Azure VM using the admin account/key:
```bash
scp -i PATH_TO_AZURE_ADMIN_KEY hybrid-cloud-simple/scripts/setup-target.sh hybrid-cloud-simple/scripts/hybrid-firewall azureuser@AZURE_VM_PUBLIC_IP:~/
```
SSH into the Azure VM as its administrator. Set the trusted Internet egress IP of the local VM/laptop (whichever makes SSH connections) as a /32:
```bash
sudo bash setup-target.sh public docker YOUR_PUBLIC_IP/32
sudo ufw status verbose
```
The setup script installs the same UFW helper used on the local VM and allows SSH from the supplied IP; it does not enable UFW or remove existing rules. Make sure UFW and Azure NSG both allow administrator SSH from every required trusted source. Use Azure serial console as an out-of-band recovery path, and verify your access before enabling:
```bash
sudo ufw enable
sudo ufw status numbered
```
**Warning:** enabling UFW without a working allow rule for your actual SSH source can lock you out. If IPs differ or change, adjust both layers first. Don't add an unmanaged UFW 8081 rule if you want to demonstrate it through the dashboard.

## 6. Keys so Jenkins and dashboard can reach both VMs

On the **local VM**:
```bash
mkdir -p ~/.ssh && chmod 700 ~/.ssh
ssh-keygen -t ed25519 -f ~/.ssh/hybrid_portal -C hybrid-portal
sudo -u jenkins -H mkdir -p /var/lib/jenkins/.ssh
sudo -u jenkins -H chmod 700 /var/lib/jenkins/.ssh
sudo -u jenkins -H ssh-keygen -t ed25519 -f /var/lib/jenkins/.ssh/hybrid_deploy -C hybrid-jenkins
cat ~/.ssh/hybrid_portal.pub
sudo cat /var/lib/jenkins/.ssh/hybrid_deploy.pub
```
For unattended lab execution these dedicated keys need empty passphrases; protect the controller VM and never share the private keys. Copy both **public key lines** to `/home/deploy/.ssh/authorized_keys` on **each** VM using its administrator account:
```bash
sudoedit /home/deploy/.ssh/authorized_keys
sudo chown deploy:deploy /home/deploy/.ssh/authorized_keys
sudo chmod 600 /home/deploy/.ssh/authorized_keys
```
Each key occupies one line. The first file is on the local VM itself; repeat on Azure.

On each VM, get the SSH host key fingerprint from its trusted console:
```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```
Then, on the **local VM**, use both keys against **both** destinations. Check each displayed fingerprint before answering yes. This records trusted hosts separately for the portal user and Jenkins:
```bash
ssh -i ~/.ssh/hybrid_portal deploy@127.0.0.1 true
sudo -u jenkins -H ssh -i /var/lib/jenkins/.ssh/hybrid_deploy deploy@127.0.0.1 docker version

ssh -i ~/.ssh/hybrid_portal deploy@AZURE_VM_PUBLIC_IP true
sudo -u jenkins -H ssh -i /var/lib/jenkins/.ssh/hybrid_deploy deploy@AZURE_VM_PUBLIC_IP docker version
```
For `127.0.0.1`, the host fingerprint is the local VM's own host fingerprint. Also test the firewall helper on both:
```bash
ssh -i ~/.ssh/hybrid_portal deploy@127.0.0.1 'sudo -n /usr/local/sbin/hybrid-firewall list'
ssh -i ~/.ssh/hybrid_portal deploy@AZURE_VM_PUBLIC_IP 'sudo -n /usr/local/sbin/hybrid-firewall list'
```
Each should show a JSON array, initially usually `[]`. Fix SSH, sudo permissions or UFW status if not.

## 7. Configure the two targets

On the local VM:
```bash
sudo mkdir -p /etc/hybrid-cloud
sudo cp config/targets.example.json /etc/hybrid-cloud/targets.json
sudoedit /etc/hybrid-cloud/targets.json
```
Replace the examples:
- Local `host`: leave **127.0.0.1**.
- Local `app_host`: your actual **LOCAL_VM_IP** reachable from the laptop.
- Azure `host` and `app_host`: actual **AZURE_VM_PUBLIC_IP**.
- `user`: leave `deploy` unless you deliberately configured a different user.
- `runtime`: leave `docker` on both for the simple project.

The file contains no passwords or keys. Make it readable by Jenkins:
```bash
sudo chmod 644 /etc/hybrid-cloud/targets.json
sudo -u jenkins -H cat /etc/hybrid-cloud/targets.json
```
When targets change, restart the portal. Jenkins reads the same config for each build.

## 8. Give Jenkins the source code

1. Upload this project folder to a trusted Git repository. The included `.gitignore` excludes `.env`, local data and keys/config. **Do not upload passwords, API tokens, private keys or Azure credentials.**
2. In Jenkins choose **New Item → Pipeline**, name it `hybrid-deploy`.
3. Under Pipeline select **Pipeline script from SCM → Git**, enter the repository clone URL, choose its actual branch (e.g. `*/main`), and use `Jenkinsfile` as Script Path. For private repos, add a read-only Git credential in Jenkins.
4. Save and click **Build Now** once to initialize the pipeline parameter. That initial run may fail because the dashboard has not sent a payload; no target should deploy. Confirm **Build with Parameters** then appears.

The app is the included sample in `sample/`. To use another app, adapt its Dockerfile, test and health endpoint in the trusted repository; arbitrary user repositories are not supported by this demo.

## 9. Start the real dashboard

On the local VM in the project folder:
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
chmod 600 .env
nano .env
```
Set a strong `HC_PORTAL_PASSWORD`, Jenkins username and its API token. Leave `HC_MODE=live`, `HC_CONFIG=/etc/hybrid-cloud/targets.json`, Jenkins URL `http://127.0.0.1:8080`, and job `hybrid-deploy`. SSH paths refer to the current local VM user; the sample uses `$HOME`.

Start:
```bash
source .env
.venv/bin/python -m uvicorn portal.app:app --host 127.0.0.1 --port 8000 --workers 1
```
Keep this process running. With the laptop SSH tunnel from Step 3 running, open http://127.0.0.1:8000 and sign in with the portal credentials. Sidebar should show **Live mode**. Do not put either Jenkins or this classroom portal directly on the Internet.

## 10. Run the demonstration

1. On Infrastructure, check connections to both targets. A successful check only confirms SSH connectivity.
2. In Firewall rules, select local VM and add **TCP 8081** from the laptop's **host-only** IP /32.
3. Select Azure VM and add **TCP 8081** from the laptop's **public Internet** IP /32. Azure's separate NSG must already allow that source and port. The dashboard only lists portal-created rules, not all rules.
4. Choose **Private**, select the local VM, start deployment and inspect Jenkins logs. After success visit `http://LOCAL_VM_IP:8081/health`.
5. Choose **Public**, select Azure, deploy and visit `http://AZURE_VM_PUBLIC_IP:8081/health`.
6. Choose **Hybrid** and select both; the same build is deployed to both. Compare their health endpoint build versions.
7. Edit/delete a portal-created UFW rule and demonstrate that a *new* connection from a non-permitted source is blocked. Existing connections or other UFW/NSG allow rules can affect results. Don't edit/remove SSH access.
8. Explain Jenkins stages: checkout, build Docker image, test, deploy and verify health. A failure on one target causes the pipeline to fail, but other targets might already have been deployed.

The dashboard simulates these actions when started without the live environment variables; never present simulation as proof of a real deployment.

## Troubleshooting

- **Can't open portal/Jenkins:** VM running? SSH tunnel running? Services bound to 127.0.0.1? Check `sudo systemctl status jenkins`.
- **Target unreachable:** both keys appended to the correct `deploy` account, host fingerprints accepted for the correct Linux users, SSH service running, local UFW and Azure NSG allow source.
- **Azure app won't open:** is app healthy with `curl http://127.0.0.1:8081/health` on Azure? Then check UFW **and** effective Azure NSG for 8081, actual public source IP, and any subnet NSG. Check rule priorities. Try a fresh connection after rule changes.
- **Jenkins can't start:** verify API token/job name, `docker info` as Jenkins, Git URL/branch, and the first parameter-initialization run. If submission status is unknown, check Jenkins before retrying.
- **No firewall rules:** UFW must be active. The dashboard displays only rules with its own managed IDs; use `sudo ufw status numbered` to see all.
- **No hybrid connection between apps:** this simple setup deploys to both via a shared controller; it doesn't set up a private site-to-site network. A VPN is a separate optional step.
- **Build/deployment failure:** review the per-target Jenkins logs. For Docker, a previous app container is restored if the new one fails its local health check. Hybrid deployments are not atomic.

## Cleanup

Stop the dashboard/tunnel, remove demo UFW rules, and stop the app with `docker rm -f hybrid-sample` on each VM. Stop/deallocate the Azure VM between demos; delete the dedicated resource group when finished after verifying it contains no unrelated resources. Disks and public IPs can still cost money. Revoke the Jenkins token and remove demo keys when done.

## Verification

Run the included automated tests on a Python environment with FastAPI, Uvicorn and httpx:
```bash
.venv/bin/pip install httpx
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m unittest discover -s sample -v
```
Live testing on the actual VMs, browser, Azure NSG, UFW, Docker and Jenkins remains essential.
