# 🚀 Deploying to Hugging Face Spaces

## Prerequisites

1. **Hugging Face Account** - Sign up at [huggingface.co](https://huggingface.co)
2. **API Keys Ready**:
   - Groq API Key from [console.groq.com](https://console.groq.com)
   - Google Gemini API Key from [ai.google.dev](https://ai.google.dev)

---

## 📋 Step-by-Step Deployment

### **Step 1: Create a New Space**

1. Go to [huggingface.co/spaces](https://huggingface.co/spaces)
2. Click **"Create new Space"**
3. Fill in details:
   - **Space name**: `medical-ai-assistant`
   - **License**: MIT
   - **SDK**: Docker
   - **Hardware**: CPU Basic (Free)
   - **Visibility**: Public or Private

4. Click **"Create Space"**

---

### **Step 2: Clone Your Space**

```bash
# Install git-lfs if not already installed
git lfs install

# Clone your new space
git clone https://huggingface.co/spaces/YOUR_USERNAME/medical-ai-assistant
cd medical-ai-assistant
```

---

### **Step 3: Copy Project Files**

Copy these files from your project to the space directory:

```bash
# Copy all necessary files
cp -r agents/ ../medical-ai-assistant/
cp -r backend/ ../medical-ai-assistant/
cp -r services/ ../medical-ai-assistant/
cp app.py ../medical-ai-assistant/
cp requirements.txt ../medical-ai-assistant/
cp Dockerfile ../medical-ai-assistant/
cp .dockerignore ../medical-ai-assistant/
cp -r .streamlit/ ../medical-ai-assistant/

# Copy HF-specific README
cp README_HF.md ../medical-ai-assistant/README.md
```

**Or manually:**
1. Copy all folders: `agents/`, `backend/`, `services/`
2. Copy files: `app.py`, `requirements.txt`, `Dockerfile`, `.dockerignore`
3. Copy `.streamlit/` folder
4. Rename `README_HF.md` to `README.md`

---

### **Step 4: Configure Secrets**

1. Go to your Space settings
2. Click **"Settings"** → **"Variables and secrets"**
3. Add these secrets:

```
GROQ_API_KEY = your_groq_api_key_here
GROQ_MODEL = llama-3.3-70b-versatile

GOOGLE_API_KEY = your_gemini_api_key_here
GOOGLE_MODEL = gemini-2.5-flash
GOOGLE_EMBEDDING_MODEL = models/embedding-001

API_HOST = 0.0.0.0
API_PORT = 8000
```

---

### **Step 5: Push to Hugging Face**

```bash
cd medical-ai-assistant

# Add all files
git add .

# Commit
git commit -m "Initial deployment: Medical AI Assistant"

# Push to Hugging Face
git push
```

---

### **Step 6: Wait for Build**

1. Hugging Face will automatically build your Docker image
2. This takes **5-10 minutes** (first time)
3. Watch the build logs in the Space interface
4. Once complete, your app will be live! 🎉

---

## 🔧 Troubleshooting

### **Build Fails**

**Check:**
- All dependencies in `requirements.txt` are correct
- Dockerfile syntax is valid
- No large files (>10MB) in repo

**Solution:**
```bash
# Test Docker locally first
docker build -t medical-ai-test .
docker run -p 8501:8501 -p 8000:8000 medical-ai-test
```

### **App Crashes on Startup**

**Check:**
- API keys are set correctly in Space settings
- All required directories are created in Dockerfile
- Logs in Hugging Face Space interface

### **Out of Memory**

**Solution:**
- Upgrade to **CPU Upgrade** ($0.60/hour) or **GPU** hardware
- Or optimize dependencies in `requirements.txt`

---

## 📊 Expected Resources

| Resource | Usage | HF Free Tier |
|----------|-------|--------------|
| **RAM** | 1-2 GB | 16 GB ✅ |
| **Disk** | 1-2 GB | 50 GB ✅ |
| **Build Time** | 5-10 min | Unlimited ✅ |
| **Sleep** | After 30 min | Yes ⚠️ |

---

## 🎯 Post-Deployment

### **Test Your App**

1. Visit: `https://huggingface.co/spaces/YOUR_USERNAME/medical-ai-assistant`
2. Upload a test PDF
3. Ask a question
4. Generate a report

### **Share Your Space**

- Share the URL with colleagues
- Embed in your website
- Add to your portfolio

### **Monitor Usage**

- Check Space analytics
- Monitor build logs
- Track API usage

---

## 🔄 Updating Your Space

```bash
# Make changes locally
git add .
git commit -m "Update: description of changes"
git push

# Hugging Face will auto-rebuild
```

---

## 💰 Costs

| Tier | Cost | Features |
|------|------|----------|
| **CPU Basic** | **FREE** | 16GB RAM, sleeps after 30min |
| **CPU Upgrade** | $0.60/hour | Always-on, faster |
| **GPU T4** | $0.60/hour | GPU acceleration |

**Recommendation:** Start with **FREE** tier, upgrade if needed.

---

## 📝 Notes

- **Sleep Mode**: Free tier sleeps after 30 min of inactivity
- **Wake Time**: ~30-60 seconds to wake up
- **Persistent Storage**: Data persists across restarts
- **Logs**: Available in Space interface

---

## ✅ Checklist

- [ ] Created Hugging Face account
- [ ] Got Groq API key
- [ ] Got Gemini API key
- [ ] Created new Space
- [ ] Copied all files
- [ ] Added secrets
- [ ] Pushed to HF
- [ ] Build successful
- [ ] App running
- [ ] Tested upload
- [ ] Tested chat
- [ ] Tested report generation

---

**Need help?** Check [Hugging Face Spaces Documentation](https://huggingface.co/docs/hub/spaces)

**Good luck with your deployment!** 🚀
