"""
E2E Test: Grep SDK + Google Gemini (robust model selection)
"""

from dotenv import load_dotenv
load_dotenv()

import os
import requests
from grep import Grep

# Try both import names (covers different package versions)
genai = None
try:
    import google.generativeai as genai_mod
    genai = genai_mod
except Exception:
    try:
        import google.genai as genai_mod
        genai = genai_mod
    except Exception as e:
        print("ERROR: Google GenAI SDK not installed:", e)
        print("Install with: pip install google-generativeai google-genai")
        raise SystemExit(1)

print("=" * 60)
print("🚀 E2E Test: Grep SDK + Google Gemini (robust)")
print("=" * 60)

# Step 1: Grep API key
print("\n1️⃣ Loading Grep API Key...")
try:
    with open("../grep-backend/.test_api_key", "r") as f:
        grep_api_key = f.read().strip()
    print(f"   ✅ Key: {grep_api_key[:30]}...")
except FileNotFoundError:
    print("   ❌ Run test_backend.py first!")
    raise SystemExit(1)

# Step 2: Google API key (env)
print("\n2️⃣ Loading Google API Key...")
google_api_key = os.getenv("GOOGLE_API_KEY")
if not google_api_key:
    print("   ❌ GOOGLE_API_KEY not set! export GOOGLE_API_KEY=...")
    raise SystemExit(1)
print(f"   ✅ Key: {google_api_key[:20]}...")

# Step 3: Init Grep SDK
print("\n3️⃣ Initializing Grep SDK...")
Grep.init(
    api_key=grep_api_key,
    collector_endpoint="http://localhost:9000",
    disable_batch=True,
    app_name="google-gemini-test"
)
print("   ✅ Grep SDK initialized!")

# Configure Google client
genai.configure(api_key=google_api_key)

# Step 4: List models and pick one that supports generation
print("\n4️⃣ Listing available Google models (first page)...")
try:
    models_resp = genai.list_models(page_size=200)
except Exception as e:
    print("   ❌ Failed to list models:", e)
    raise SystemExit(1)

# defensive extraction of model names
candidates = []
if hasattr(models_resp, "models"):
    entries = getattr(models_resp, "models")
else:
    entries = models_resp

for m in entries:
    name = getattr(m, "name", None) or str(m)
    candidates.append(name)

print("   Found models (sample):", candidates[:10])

# Prefer modern families
preferred_keywords = [
    "gemini-3", "gemini-2.5", "gemini-pro", "gemini-2.1", "gemini-2.5-flash", "gemini-2.5-pro"
]

chosen = None
for k in preferred_keywords:
    for name in candidates:
        if k in name:
            chosen = name
            break
    if chosen:
        break

# fallback: first model in the list
if not chosen and candidates:
    chosen = candidates[0]

if not chosen:
    print("No models available to your key. Inspect the output of genai.list_models()")
    raise SystemExit(1)

print(f"   ✅ Using model: {chosen}")

# Step 5: Generate content
print("\n5️⃣ Generating content (prompt)...")
try:
    model = genai.GenerativeModel('models/gemini-2.5-flash')
    response = model.generate_content(
        "Explain what LLM observability is in one sentence.",
        generation_config=genai.types.GenerationConfig(max_output_tokens=120, temperature=0.7)
    )
    # Try common response shapes
    text = getattr(response, "text", None)
    if not text:
        if getattr(response, "candidates", None):
            c = response.candidates
            # some SDKs: candidates is a list-like
            text = getattr(c[0], "output", getattr(c[0], "content", str(c[0]))) if c else None
    print("\n   ✅ Gemini Response:")
    print("   ", text)
except Exception as e:
    print("   ❌ Generation failed:", e)
    raise

# Step 6: Check backend usage
print("\n6️⃣ Checking Usage Stats...")
resp = requests.get("http://localhost:9000/v1/traces/usage", headers={"Authorization": f"Bearer {grep_api_key}"})
print("   Usage status:", resp.status_code)
if resp.status_code == 200:
    data = resp.json()
    usage = data.get("usage", {})
    print("      Current:", usage.get("current"))
    print("      Remaining:", usage.get("remaining"))

print("\n" + "=" * 60)
print("✅ Google Gemini E2E Test Complete!")
print("=" * 60)
