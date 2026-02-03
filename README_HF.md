---
title: Medical AI Assistant
emoji: 🩺
colorFrom: blue
colorTo: purple
sdk: docker
pinned: false
license: mit
---

# 🩺 Medical AI Assistant

Enterprise-grade AI-powered document analysis system for healthcare professionals.

## Features

- 🤖 **Dual-LLM System** - Groq (Llama 3.3 70B) + Gemini 2.5 Flash fallback
- 📁 **Multi-Format Support** - PDF, DOCX, XLSX, Images
- 💬 **Intelligent Q&A** - RAG-based answers with citations
- 📊 **Report Generation** - Professional PDF reports
- ☁️ **Google Drive Integration** - Access documents from Drive
- ⚡ **Performance Optimized** - 2-3x faster embeddings

## How to Use

1. **Upload Documents** - Click sidebar to upload medical documents
2. **Ask Questions** - Chat with your documents using AI
3. **Generate Reports** - Create professional PDF reports

## Configuration

Add your API keys in the Hugging Face Space settings:

- `GROQ_API_KEY` - Get from [console.groq.com](https://console.groq.com)
- `GOOGLE_API_KEY` - Get from [ai.google.dev](https://ai.google.dev)

## GitHub Repository

[View on GitHub](https://github.com/hcthakur2004/Medical-AI-Assistant)

## Tech Stack

- FastAPI (Backend)
- Streamlit (Frontend)
- LangChain (RAG)
- ChromaDB (Vector Store)
- Groq + Gemini (LLMs)

---

**Built with ❤️ for healthcare professionals**
