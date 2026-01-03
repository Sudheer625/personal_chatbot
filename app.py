import streamlit as st

# Prefer `google.generativeai` as requested; fall back to `google.genai` if missing
try:
    import google.generativeai as genai

    genai_pkg = "google.generativeai"
except Exception:
    import google.genai as genai

    genai_pkg = "google.genai"
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()
# Configure API key (both packages provide `configure` in many versions)
try:
    if hasattr(genai, "configure"):
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
except Exception:
    # configuration may be handled differently in some clients; rely on env var as fallback
    pass

# Show which GenAI package is in use
st.info(f"Using {genai_pkg} package")

# Compatibility helpers: wrap model listing and generation so code works across package versions


def list_models_safe():
    """Return a list of model names (strings) available from the imported GenAI package.

    This prioritizes the `google.generativeai` API surface and falls back to common alternatives.
    """
    # Try the common generativeai API
    try:
        if hasattr(genai, "list_models"):
            available = genai.list_models()
            models_raw = (
                available.models if hasattr(available, "models") else list(available)
            )
            return [getattr(m, "name", str(m)) for m in models_raw]
    except Exception:
        pass

    # Try genai.models.list()
    try:
        if hasattr(genai, "models") and hasattr(genai.models, "list"):
            available = genai.models.list()
            models_raw = (
                available.models if hasattr(available, "models") else list(available)
            )
            return [getattr(m, "name", str(m)) for m in models_raw]
    except Exception:
        pass

    # Try client-based ModelServiceClient if available
    try:
        from google.genai import ModelServiceClient

        client = ModelServiceClient()
        available = client.list_models()
        models_raw = (
            available.models if hasattr(available, "models") else list(available)
        )
        return [getattr(m, "name", str(m)) for m in models_raw]
    except Exception:
        pass

    # Nothing worked — raise a clear exception
    raise AttributeError("No list_models API found on imported genai package")


# Backwards-compatible generation helper (replaces the older class-based shim)


def generate_with_model(model_name, prompt):
    """Generate text using the `google.generativeai` API style (or fallbacks).

    Returns the reply text on success or raises an informative exception.
    """
    # Preferred: direct GenerativeModel (google.generativeai)
    if hasattr(genai, "GenerativeModel"):
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        if hasattr(response, "text"):
            return response.text
        if hasattr(response, "candidates"):
            try:
                return getattr(
                    response.candidates[0], "content", str(response.candidates[0])
                )
            except Exception:
                return str(response)
        return str(response)

    # Fallback to module-level convenience APIs
    if hasattr(genai, "generate_text"):
        r = genai.generate_text(model=model_name, input=prompt)
        if hasattr(r, "text"):
            return r.text
        if isinstance(r, dict):
            return r.get("output") or r.get("text") or str(r)
        return str(r)

    # Final fallback: try ModelServiceClient from google.genai
    try:
        from google.genai import ModelServiceClient

        client = ModelServiceClient()
        if hasattr(client, "generate_text"):
            resp = client.generate_text(request={"model": model_name, "input": prompt})
            if hasattr(resp, "text"):
                return resp.text
            return str(resp)
    except Exception:
        pass

    raise AttributeError(
        "No compatible generation method found for the imported genai package"
    )


# Page config
st.set_page_config(page_title="Personal Chat Model", page_icon="🤖", layout="centered")

st.title("🤖 Personal Chat Model")
st.caption("Powered by Gemini 1.5 • Built in VS Code")

# Session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User input
prompt = st.chat_input("Ask me anything...")

if prompt:
    # User message
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Model selection (uses env var GEMINI_MODEL or a supported model from the API)
    MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    # List available models (names) and filter for generation-capable ones
    try:
        model_names = list_models_safe()

        def is_generation_model_name(name: str):
            lname = name.lower()
            if any(
                k in lname for k in ["embed", "embedding", "imagen", "image", "veo"]
            ):
                return False
            if any(
                k in lname
                for k in [
                    "generate",
                    "gen",
                    "gemini",
                    "gemma",
                    "aqa",
                    "deep-research",
                    "nano",
                ]
            ):
                return True
            # conservative default: include names that start with 'models/' and contain 'gemini' or 'gen'
            if lname.startswith("models/") and ("gemini" in lname or "gen" in lname):
                return True
            return False

        gen_models = [n for n in model_names if is_generation_model_name(n)]
    except Exception as e:
        # Fall back to a small set of recommended generation models to avoid noisy errors
        st.warning(
            "Could not list models from the API; using recommended default models instead."
        )
        gen_models = [
            "models/gemini-2.5-flash",
            "models/gemini-2.5-pro",
            "models/gemini-2.0-flash",
        ]
        _list_models_error = str(e)

    if not gen_models:
        gen_models = [MODEL_NAME]

    # choose a sensible default index: prefer GEMINI_MODEL if it's in the filtered list
    try:
        default_index = gen_models.index(MODEL_NAME) if MODEL_NAME in gen_models else 0
    except Exception:
        default_index = 0

    model_name = st.sidebar.selectbox(
        "Model",
        options=gen_models,
        index=default_index,
        help="Choose a text-generation model.",
    )

    reply = None
    # quick pre-check: prevent using embedding/image models for generate_content
    if any(
        k in model_name.lower()
        for k in ["embed", "embedding", "imagen", "image", "veo"]
    ):
        st.error(
            f"Selected model '{model_name}' appears to be an embedding/image model and may not support text generation. Please choose a different model."
        )
    else:
        try:
            reply = generate_with_model(model_name, prompt)

            # Assistant message
            with st.chat_message("assistant"):
                st.markdown(reply)

            st.session_state.messages.append({"role": "assistant", "content": reply})

        except Exception as e:
            # Try to handle model-not-found and help the user choose a supported one
            from google.api_core import exceptions as g_exc

            if isinstance(e, g_exc.NotFound):
                st.error(
                    "Model not found or not supported for this API version: " + str(e)
                )
                try:
                    available = list_models_safe()
                    # Attempt to extract names from returned object
                    model_names = []
                    if hasattr(available, "models"):
                        for m in available.models:
                            model_names.append(getattr(m, "name", str(m)))
                    else:
                        # fallback: try to iterate
                        for m in available:
                            model_names.append(getattr(m, "name", str(m)))

                    st.write("### Available models")
                    st.write(model_names)

                    # allow user to pick and retry once
                    selected = st.selectbox("Pick a model to try", options=model_names)
                    if st.button("Retry with selected model"):
                        try:
                            reply = generate_with_model(selected, prompt)

                            with st.chat_message("assistant"):
                                st.markdown(reply)

                            st.session_state.messages.append(
                                {"role": "assistant", "content": reply}
                            )
                        except Exception as e3:
                            st.error(f"Retry failed: {e3}")

                except Exception as e2:
                    st.error(f"Could not list or use models: {e2}")
            else:
                # Show enhanced debug panel for generation errors
                st.error(f"Error generating response: {e}")
                with st.expander("GenAI debug info", expanded=True):
                    st.write("Imported genai package:", genai_pkg)
                    try:
                        import importlib.metadata as _im

                        try:
                            ver = _im.version("google-genai")
                        except Exception:
                            try:
                                ver = _im.version("google-genai")
                            except Exception:
                                ver = "unknown"
                    except Exception:
                        ver = "unknown"
                    st.write("Installed google-genai version:", ver)

                    st.write("genai attributes preview:")
                    st.write(
                        sorted([a for a in dir(genai) if not a.startswith("_")])[:300]
                    )

                    # Show the exception details and try to present candidate signatures if present
                    st.write("Exception:")
                    st.exception(e)

                    info = str(e)
                    import re

                    m = re.search(r"candidate_signatures=(\{.*\})", info)
                    if m:
                        st.write("Candidate signatures:")
                        st.write(m.group(1))
                    else:
                        # also check for diagnostics in exception
                        m2 = re.search(r"diagnostics=(\{.*\})", info)
                        if m2:
                            st.write("Diagnostics:")
                            st.write(m2.group(1))

                    st.write("\nHelpful hints:")
                    st.write(
                        "- Make sure you have 'google-genai' installed and up to date."
                    )
                    st.write(
                        "- If you only have 'google.generativeai' installed, either install 'google-genai' or use the older package."
                    )
                    st.write(
                        "- If a function like 'generate_text' or a client like 'ModelServiceClient' exists, consider using it in the shim."
                    )
