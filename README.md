# CloudBridge — simple hybrid-cloud project

A classroom demo with **one VirtualBox Ubuntu VM** (dashboard, Jenkins, local app) and **one Azure Ubuntu VM** (public app). Both VMs use **UFW**, edited via the dashboard. Jenkins builds and tests a sample application in Docker and deploys to private, public or both.

Read **SETUP.md** for detailed instructions and **TEST-RESULTS.txt** for tested/unverified functionality.

## Architecture

```
Laptop browser
    │ SSH tunnel
    ▼
VirtualBox Ubuntu VM: Dashboard + Jenkins + Docker app + UFW
    │
    └── SSH deploy and manage UFW ──► Azure Ubuntu VM: Docker app + UFW
                                                │
                                      Azure NSG (set once)
```

Azure NSG and VM UFW are separate filters: both must allow the traffic. The dashboard changes UFW only; set NSG allowances in Azure Portal. It doesn't create the VMs. The app is the included trusted sample, not arbitrary uploaded projects. The sample uses host networking so UFW controls inbound connections.

## Try the dashboard (simulation only)

Windows PowerShell, inside the extracted folder:
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn portal.app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Linux/macOS users can replace the Windows Python path with `.venv/bin/python`. Simulation changes no real resources. Live setup follows SETUP.md.

## Notes
- SSH keys must be configured for both Jenkins and the portal, including SSH to `127.0.0.1` on the same VM.
- Other NSG, host firewall and routing rules still apply. The UI shows only rules created by this portal.
- Keep the dashboard and Jenkins bound to loopback and use the SSH tunnel. Docker-group access is effectively root access; use dedicated lab VMs and trusted code.
- K3s deployment code remains an optional, unverified extra; the simple guide uses Docker.
- No AWS account, Azure CLI, GitHub Actions, Firebase or Vercel is required.
- Local tests and mock tests are not a live VirtualBox, Azure, UFW, Docker or Jenkins acceptance test.
