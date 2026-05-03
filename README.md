# Vera Bot — magicpin AI Challenge Submission

## What I Built

A stateful FastAPI server that implements Vera's message engine — composing context-aware WhatsApp messages for merchants across 5 verticals (dentists, salons, restaurants, gyms, pharmacies) using the 4-context framework.

---

## Installation

### Prerequisites
- Python 3.11+
- Git
- A free Groq API key from https://console.groq.com/keys

### Step 1 — Clone and enter the project
```bash
git clone https://github.com/YOUR_USERNAME/vera-bot.git
cd vera-bot
```

### Step 2 — Create virtual environment
```bash
# Mac/Linux
python3 -m venv venv
source venv/bin/activate

# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Set your API key
```bash
# Mac/Linux
echo "GROQ_API_KEY=your_groq_key_here" > .env

# Windows PowerShell
New-Item .env -ItemType File
Add-Content .env "GROQ_API_KEY=your_groq_key_here"
```

### Step 5 — Generate the dataset
```bash
# Mac/Linux
python dataset/generate_dataset.py --seed-dir dataset --out expanded

# Windows PowerShell
python dataset\generate_dataset.py --seed-dir dataset --out expanded
```

Expected output:
```
Generating dataset into ./expanded/
  categories: 5 written
  merchants:  50 written
  customers:  200 written
  triggers:   100 written
  test_pairs: 30 written
Done.
```

---

## Running Locally

### Start the server
```bash
# Mac/Linux
uvicorn bot:app --reload --port 8080

# Windows PowerShell
uvicorn bot:app --reload --port 8080
```

Server starts at: `http://localhost:8080`

### Load the dataset into the bot

**Mac/Linux:**
```bash
BASE="http://localhost:8080/v1/context"
DATE='"delivered_at":"2026-05-03T10:00:00Z"'

for cat in dentists salons restaurants gyms pharmacies; do
  payload=$(cat expanded/categories/$cat.json)
  curl -s -X POST $BASE \
    -H "Content-Type: application/json" \
    -d "{\"scope\":\"category\",\"context_id\":\"$cat\",\"version\":1,\"payload\":$payload,$DATE}" \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  category/{cat}: {d.get(\"accepted\")}')"
done

for f in expanded/merchants/*.json; do
  id=$(python3 -c "import json; print(json.load(open('$f'))['merchant_id'])")
  payload=$(cat $f)
  curl -s -X POST $BASE -H "Content-Type: application/json" \
    -d "{\"scope\":\"merchant\",\"context_id\":\"$id\",\"version\":1,\"payload\":$payload,$DATE}" > /dev/null
done
echo "Merchants loaded"

for f in expanded/customers/*.json; do
  id=$(python3 -c "import json; print(json.load(open('$f'))['customer_id'])")
  payload=$(cat $f)
  curl -s -X POST $BASE -H "Content-Type: application/json" \
    -d "{\"scope\":\"customer\",\"context_id\":\"$id\",\"version\":1,\"payload\":$payload,$DATE}" > /dev/null
done
echo "Customers loaded"

for f in expanded/triggers/*.json; do
  id=$(python3 -c "import json; print(json.load(open('$f'))['id'])")
  payload=$(cat $f)
  curl -s -X POST $BASE -H "Content-Type: application/json" \
    -d "{\"scope\":\"trigger\",\"context_id\":\"$id\",\"version\":1,\"payload\":$payload,$DATE}" > /dev/null
done
echo "Triggers loaded"
```

**Windows PowerShell — save as `load_all.ps1` and run:**
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\load_all.ps1
```

### Verify everything loaded
```bash
curl http://localhost:8080/v1/healthz
```

Expected:
```json
{
  "status": "ok",
  "uptime_seconds": 120,
  "contexts_loaded": {
    "category": 5,
    "merchant": 50,
    "customer": 200,
    "trigger": 100
  }
}
```

### Test a tick (compose a real message)
```bash
# Mac/Linux
curl -s -X POST http://localhost:8080/v1/tick \
  -H "Content-Type: application/json" \
  -d '{"now":"2026-05-03T10:35:00Z","available_triggers":["trg_000_research_digest_m_001_dr_meeras_dental_clinic_dentists_delhi"]}' \
  | python3 -m json.tool
```

### Test a reply
```bash
curl -s -X POST http://localhost:8080/v1/reply \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "conv_test",
    "merchant_id": "m_001_dr_meeras_dental_clinic_dentists_delhi",
    "from_role": "merchant",
    "message": "Yes please send more details",
    "received_at": "2026-05-03T10:40:00Z",
    "turn_number": 2
  }' | python3 -m json.tool
```

### Generate submission.jsonl
```bash
python generate_submission.py --expanded expanded --out submission.jsonl
```

---

## Running the Judge Simulator

```bash
# Edit vera_judge.py and set your Groq API key at the top
# Then run:
python vera_judge.py
```

---

## Approach

### Core Architecture

Every outbound message is composed from 4 context layers:

```
category + merchant + trigger + customer? → body, cta, send_as, rationale
```

The composer picks the **single strongest signal** from the trigger before writing. Different trigger kinds get different composition strategies:

| Trigger Kind | Strategy |
|---|---|
| `research_digest` | Lead with source-cited finding + merchant's patient cohort |
| `perf_dip` | Lead with exact drop metric — loss aversion framing |
| `perf_spike` | Lead with spike number — momentum framing |
| `recall_due` | Customer-facing, slot + price + language preference |
| `festival_upcoming` | Urgency + specific offer from catalog |
| `competitor_opened` | Loss aversion + differentiation action |
| `dormant_with_vera` | Curiosity re-engagement hook |

### Model Choice

**Groq / Llama 3.3 70B** — chosen for:
- Sub-second response times (critical for 30s judge timeout)
- Reliable JSON output via `response_format: json_object`
- Free tier with 14,400 requests/day
- `temperature=0` for deterministic outputs

### Multi-turn Handling

`conversation.py` handles 3 reply patterns before falling back to LLM:

1. **Exit signal** — "stop", "band karo", "not interested" → `action: end`
2. **Auto-reply detection** — regex on 9 patterns (EN + HI) → back off then end
3. **Intent transition** — "yes", "chalega", "let's do it" on turn ≤3 → switch to action mode immediately

### What Scores Well

- Service+price format ("Dental Cleaning @ ₹299") not discount ("10% off")
- Source citations for research triggers ("JIDA Oct 2026, p.14")
- Real merchant numbers (their CTR vs peer median, their lapsed count)
- Hindi-English code-mix for merchants with `languages: ["en", "hi"]`
- Single binary CTA at the end of every message

---

## Tradeoffs

**Groq over GPT/Gemini** — speed and reliability mattered more than marginal quality gain at temperature=0.

**In-memory state over Redis** — sufficient for the 60-minute judge test window.

**Trigger-kind routing over single prompt** — research digest needs clinical peer tone; perf dip needs loss aversion framing. One prompt for all triggers produces generic output.

**Regex intent detection before LLM** — the 3 critical routing decisions happen in <1ms via regex, ensuring they never timeout or hallucinate.

---

## What Additional Context Would Help

1. **Real merchant offer catalog** — more offers = more specific CTAs
2. **Conversation history depth** — enables content-level anti-repetition
3. **Customer appointment slots** — recall triggers much stronger with real slot times
4. **Locality-level peer benchmarks** — unlocks social proof ("3 dentists in Lajpat Nagar did X this month")

---

## Stack

- **Runtime**: Python 3.11, FastAPI, Uvicorn
- **LLM**: Groq API (Llama 3.3 70B Versatile)
- **State**: In-memory dict (stateful per-session)
- **Deploy**: Railway (auto-deploy from GitHub)

---

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | /v1/healthz | Liveness + context counts |
| GET | /v1/metadata | Team + model info |
| POST | /v1/context | Receive category/merchant/customer/trigger |
| POST | /v1/tick | Compose proactive messages |
| POST | /v1/reply | Handle merchant replies (multi-turn) |
| POST | /v1/teardown | Wipe state at end of test |

---

## Project Structure

```
vera-bot/
├── bot.py                  # FastAPI server — all 5 endpoints
├── composer.py             # Groq LLM composition with trigger routing
├── conversation.py         # Multi-turn: auto-reply, intent, exit
├── generate_submission.py  # Generates submission.jsonl (30 test pairs)
├── vera_judge.py           # Local judge simulator
├── load_all.ps1            # Windows: load full dataset into bot
├── Procfile                # Railway deployment
├── requirements.txt        # Dependencies
├── .env                    # API keys (never commit)
├── dataset/
│   ├── categories/         # 5 category JSONs
│   └── generate_dataset.py # Expands seeds to full dataset
├── expanded/               # Generated dataset (50 merchants, 200 customers, 100 triggers)
└── submission.jsonl        # 30 pre-composed canonical test pair responses
```

---

## Deployment (Railway)

```bash
# 1. Push to GitHub
git init
git add .
git commit -m "Vera bot submission"
git remote add origin https://github.com/YOUR_USERNAME/vera-bot.git
git push -u origin main

# 2. Go to railway.app
# 3. New Project → Deploy from GitHub → vera-bot
# 4. Add environment variable: GROQ_API_KEY = your_key
# 5. Railway gives you a public URL like:
#    https://vera-bot-production-xxxx.up.railway.app
```

Test your deployed URL:
```bash
curl https://your-railway-url.up.railway.app/v1/healthz
```