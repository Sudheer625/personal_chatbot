# Personal Chat Model (Streamlit)

A simple Streamlit-based personal chatbot that can use Google's Gemini (GenAI) models.

## Features
- Streamlit chat UI with history
- Dropdown to select available models (falls back to recommended defaults)
- Compatibility shim to work across `google-genai` / `google.generativeai` variants
- Debug panel to help troubleshoot API compatibility issues

## Prerequisites
- Python 3.10+ (or a recent 3.x)
- A Google GenAI API key (Gemini) — set via environment variable `GEMINI_API_KEY`

## Quick start
1. Create & activate a virtual environment:

   Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:

   - Copy the provided `.env` file and set your key:
     ```powershell
     copy .env .env.local
     # edit .env.local and set GEMINI_API_KEY and (optionally) GEMINI_MODEL
     ```

   - Example `.env.local` contents:
     ```env
     GEMINI_API_KEY=YOUR_API_KEY_HERE
     GEMINI_MODEL=models/gemini-1.5-flash
     ```

4. Run the app:

   ```bash
   streamlit run app.py
   ```

## Security
- **Do NOT commit API keys or `.env` files to source control.**
- Use the included `.gitignore` (created in this repo) to exclude `.env`, virtual environments, and common secret/key files.
- For production, prefer a secrets manager (Cloud Secret Manager, Vault, etc.) rather than storing keys in files.

## Troubleshooting
- If the app cannot list available models it will show a warning and fall back to recommended models.
- Use the **GenAI debug info** expander in the app to inspect installed package attributes and function signatures when errors occur.

## Contributing
- Feel free to open issues or pull requests to improve compatibility, add tests, or support new GenAI client versions.

---

*Quick note:* This project prefers `google-genai` where present but will attempt interoperability with `google.generativeai` if needed.
