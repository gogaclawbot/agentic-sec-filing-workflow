# Kaggle Setup Guide

## 🚀 Quick Start (5 minutes)

### Step 1: Create New Kaggle Notebook

1. Go to [kaggle.com/code](https://www.kaggle.com/code)
2. Click **"New Notebook"**
3. Name it: `agentic-8k-extraction`

### Step 2: Add Anthropic API Key

1. In your notebook, go to **Settings** (right sidebar)
2. Scroll to **Add-ons → Secrets**
3. Click **"+ Add a new secret"**
4. Label: `ANTHROPIC_API_KEY`
5. Value: Your Anthropic API key (starts with `sk-ant-...`)
6. Click **Save**

### Step 3: Copy Code to Notebook

Open `kaggle_notebook.py` in this repo and copy the code into your Kaggle notebook:

**Split the code at `### CELL` markers:**
- Each `### CELL N: ...` becomes a new code cell
- The triple-quote comments become markdown cells

**Or:** Copy the entire file into one cell and run it all at once.

### Step 4: Run All Cells

Click **Run All** or press `Shift + Ctrl + Enter` on each cell.

---

## 📊 What the Notebook Does

1. **Loads mock 8-K filings** (5 examples)
2. **Extracts material events** using Agent 1
3. **Evaluates completeness** using Agent 2
4. **Routes via ReviewAgent** (rework or approve)
5. **Deduplicates** using Agent 4
6. **Saves results** to JSON + CSV
7. **Visualizes** event distribution

---

## 💰 Cost Estimate

**Per run (5 filings):**
- ~3-4 API calls to Claude Sonnet 4
- ~10,000 input tokens + ~2,000 output tokens
- **Cost: ~$0.40 per run**

**For real data (100+ filings):**
- Scale linearly
- Consider using Claude Haiku for cheaper runs

---

## 🔄 Extending to Real SEC Data

Replace `MOCK_8K_FILINGS` with SEC EDGAR API calls:

```python
import requests

def fetch_xcel_8ks(start_date="2019-01-01", end_date="2024-12-31"):
    """Fetch real 8-K filings from SEC EDGAR."""
    # SEC EDGAR API: https://www.sec.gov/edgar/sec-api-documentation
    cik = "0000072903"  # Xcel Energy CIK
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    
    headers = {"User-Agent": "your-email@example.com"}
    response = requests.get(url, headers=headers)
    data = response.json()
    
    # Filter for 8-K filings in date range
    filings = []
    for filing in data['filings']['recent']:
        if filing['form'] == '8-K':
            # Add to filings list
            pass
    
    return filings
```

---

## 📁 Output Files

After running, you'll have:
- `extracted_events.json` - Full event data
- `extracted_events.csv` - Spreadsheet format
- Matplotlib chart of event types

**To save as Kaggle Dataset:**
1. Click **Output** tab (right sidebar)
2. Click **"Save Version"**
3. Your data will be saved as a versioned dataset

---

## 🛠️ Troubleshooting

**Error: `ModuleNotFoundError: No module named 'anthropic'`**
- Run: `!pip install anthropic -q` in first cell

**Error: `SecretNotFoundError: ANTHROPIC_API_KEY`**
- Check that you added the secret in Settings → Secrets
- Make sure the label matches exactly: `ANTHROPIC_API_KEY`

**Error: `JSONDecodeError`**
- Claude sometimes wraps JSON in markdown code blocks
- The code handles this, but if issues persist, check the raw response

**Rate limit errors:**
- Add delay between API calls: `import time; time.sleep(1)`
- Or use batch processing

---

## 📅 Schedule Runs

**To automate weekly/monthly:**
1. Save your notebook
2. Click **"Schedule"** button (top right)
3. Set frequency: Daily / Weekly / Monthly
4. Enable **"Run on schedule"**

Kaggle will run your notebook automatically and update the output dataset.

---

## 🔗 Resources

- **SEC EDGAR API:** https://www.sec.gov/edgar/sec-api-documentation
- **Anthropic API:** https://docs.anthropic.com/en/api
- **Kaggle Secrets:** https://www.kaggle.com/docs/api#secrets

---

## 💡 Next Steps

1. ✅ Run with mock data (verify workflow works)
2. 🔄 Replace with real SEC API calls
3. 📊 Analyze results (pandas/matplotlib)
4. 🚀 Schedule for automated runs
5. 📢 Publish notebook publicly
