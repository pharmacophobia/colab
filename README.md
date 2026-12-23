# Qwen3.8-27B Abliterated (4-bit) — Secure Colab GPU API Server

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/pharmacophobia/colab/blob/m/go.ipynb)

- **1-Click Open in Colab:** https://colab.research.google.com/github/pharmacophobia/colab/blob/m/go.ipynb
- **Local Notebook:** `/home/k/colab_qwen38_27b/Qwen3_8_27B_Abliterated_Colab_Server.ipynb`

## Quick Usage
1. Click **Open in Colab** above.
2. In Colab, set **Runtime → Change runtime type → L4 GPU** (or **A100 GPU**) and click **Runtime → Run all**.
3. Copy `BASE_URL` and `API_KEY` from **Step 4**, then test and register it into NexusFlow locally:
   ```bash
   cd /home/k/colab_qwen38_27b
   python3 -m venv .venv && .venv/bin/pip install openai
   .venv/bin/python client_test.py \
     --base-url "https://YOUR-TUNNEL.trycloudflare.com/v1" \
     --api-key "YOUR_API_KEY" \
     --register-nexusflow
   ```
