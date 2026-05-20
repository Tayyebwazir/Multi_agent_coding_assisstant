import sys
import io
import os

# ── Fix Windows cp1252 encoding — LangGraph logs use emoji that crash on Windows terminals
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
os.environ["PYTHONIOENCODING"] = "utf-8"

import streamlit as st
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Multi-Agent Coding Assistant",
    page_icon="⚡",
    layout="wide",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, .stApp { font-family: 'Inter', sans-serif; background-color: #0f1115; color: #e0e0e0; }

    .app-header {
        background: linear-gradient(135deg, #1a1c23 0%, #0f1115 100%);
        border: 1px solid #30363d; border-radius: 16px;
        padding: 2rem 2.5rem 1.5rem; margin-bottom: 1.5rem;
        position: relative; overflow: hidden;
    }
    .app-header::before {
        content: ''; position: absolute; top: -50px; right: -50px;
        width: 200px; height: 200px;
        background: radial-gradient(circle, rgba(99,102,241,0.15) 0%, transparent 70%);
        border-radius: 50%;
    }
    .app-title {
        font-size: 2.4rem; font-weight: 700; margin: 0;
        background: linear-gradient(90deg, #a855f7, #6366f1, #38bdf8);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .app-subtitle { color: #8b949e; margin-top: 0.4rem; font-size: 1rem; }

    [data-testid="stSidebar"] { background-color: #0d1017 !important; border-right: 1px solid #21262d; }
    [data-testid="stSidebar"] label { color: #c9d1d9 !important; }

    .stTextArea textarea {
        background-color: #161b22 !important; border: 1px solid #30363d !important;
        color: #ffffff !important; border-radius: 12px !important;
        font-family: 'Inter', sans-serif !important; font-size: 0.95rem !important;
    }
    .stTextArea textarea:focus { border-color: #6366f1 !important; box-shadow: 0 0 0 3px rgba(99,102,241,0.2) !important; }

    div.stButton > button {
        background: linear-gradient(90deg, #6366f1 0%, #a855f7 100%);
        color: white; border: none; padding: 0.65rem 2rem;
        border-radius: 10px; font-weight: 600; font-size: 0.95rem;
        transition: all 0.25s ease;
    }
    div.stButton > button:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(99,102,241,0.45); }

    .pipeline-wrap { display: flex; flex-direction: column; gap: 0.75rem; }
    .agent-card {
        background: #161b22; padding: 1rem 1.2rem; border-radius: 12px;
        border: 1px solid #30363d; display: flex; align-items: center; gap: 0.9rem;
        transition: border-color 0.2s ease;
    }
    .agent-card:hover { border-color: #6366f1; }
    .agent-icon { font-size: 1.6rem; min-width: 2rem; text-align: center; }
    .agent-info h4 { margin: 0; font-size: 0.9rem; color: #e0e0e0; font-weight: 600; }
    .agent-info p  { margin: 0; font-size: 0.75rem; color: #6b7280; }
    .arrow-down { text-align: center; color: #30363d; font-size: 1.1rem; margin: 0; }

    .stTabs [data-baseweb="tab-list"] { gap: 0.5rem; background: transparent; border-bottom: 1px solid #30363d; }
    .stTabs [data-baseweb="tab"] {
        background: transparent; color: #8b949e; border: none;
        border-radius: 8px 8px 0 0; padding: 0.5rem 1.2rem; font-weight: 500;
    }
    .stTabs [aria-selected="true"] { color: #e0e0e0 !important; background: #161b22 !important; }

    [data-testid="stStatus"] { background: #161b22; border: 1px solid #30363d; border-radius: 12px; }
    [data-testid="stExpander"] { background: #161b22; border: 1px solid #30363d; border-radius: 10px; }
    hr { border-color: #21262d !important; }

    [data-testid="stDownloadButton"] button {
        background: linear-gradient(90deg, #059669, #10b981) !important;
        color: white !important; border: none !important;
        border-radius: 8px !important; font-weight: 600 !important;
    }
    </style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
    <div class="app-title">⚡Multi-Agent Coding Assistant</div>
    <div class="app-subtitle">
        Describe any software project in plain English — four LangGraph nodes
        <strong>Plan</strong>, <strong>Architect</strong>, <strong>Code</strong> &amp; <strong>Write</strong> it for you automatically.
    </div>
</div>
""", unsafe_allow_html=True)

# ── Model map ─────────────────────────────────────────────────────────────────
# Model IDs are passed directly to ChatGroq (strip "groq/" prefix inside graph.py)
MODEL_OPTIONS = {
    # ── Best for Code ──────────────────────────────────────────────────────
    "⚡ Kimi K2 Instruct  [Best for Code]":      "groq/moonshotai/kimi-k2-instruct",

    # ── Fast / High Rate Limit (good when hitting TPM limits) ─────────────
    "🚀 Llama 3.1 8B Instant  [Fastest / High TPM]":   "groq/llama-3.1-8b-instant",
    "🪨 Gemma 2 9B  [Fast & Reliable]":                 "groq/gemma2-9b-it",
    "🌀 Mixtral 8x7B 32K  [Large Context, Fast]":       "groq/mixtral-8x7b-32768",

    # ── Powerful / Large Models ────────────────────────────────────────────
    "🦙 Llama 3.3 70B Versatile  [General Purpose]":   "groq/llama-3.3-70b-versatile",
    "🦙 Llama 3 70B  [Stable Fallback]":                "groq/llama3-70b-8192",
    "🦁 Llama 4 Scout 17B  [Preview / Multimodal]":    "groq/meta-llama/llama-4-scout-17b-16e-instruct",

    # ── Reasoning Models ──────────────────────────────────────────────────
    "🧠 Qwen3 32B  [Complex Reasoning]":               "groq/qwen/qwen3-32b",
    "🔬 DeepSeek R1 70B  [Deep Reasoning]":            "groq/deepseek-r1-distill-llama-70b",

    # ── OpenAI OSS Models on Groq ─────────────────────────────────────────
    "🤖 GPT-OSS 120B  [OpenAI Open Weight]":           "groq/openai/gpt-oss-120b",
}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    st.markdown("---")

    api_key = st.text_input(
        "🔑 Groq API Key",
        type="password",
        placeholder="gsk_...",
        help="Get a free key at console.groq.com",
    )
    if api_key:
        os.environ["GROQ_API_KEY"] = api_key

    model_choice = st.selectbox(
        "🤖 LLM Engine",
        list(MODEL_OPTIONS.keys()),
        index=0,
    )

    st.markdown("---")
    st.markdown("### 📖 About")
    st.markdown("""
    **DevForge AI** uses a 4-node **LangGraph** pipeline on **Groq Cloud** (free tier):

    1. 🗺️ **Planner** — Analyzes requirements & tech stack
    2. 🏛️ **Architect** — Designs file structure (JSON spec)
    3. 💻 **Coder** — Writes all source files
    4. 📦 **Writer** — Saves files & creates ZIP

    *Powered by LangGraph + Groq*
    """)

# ── Main Layout ───────────────────────────────────────────────────────────────
col_main, col_side = st.columns([3, 1], gap="large")

with col_main:
    user_prompt = st.text_area(
        "📋 Project Description",
        placeholder=(
            "Build a calculator web app with add, subtract, multiply and divide buttons.\n\n"
            "Or try: Create a REST API for a blog with CRUD endpoints using FastAPI\n"
            "Or try: Build a weather dashboard with HTML, CSS, JavaScript"
        ),
        height=180,
    )
    generate_btn = st.button("🚀 Generate Codebase", use_container_width=True)

with col_side:
    st.markdown("#### 🔄 Agent Pipeline")
    st.markdown("""
    <div class="pipeline-wrap">
        <div class="agent-card">
            <div class="agent-icon">🗺️</div>
            <div class="agent-info"><h4>Planner</h4><p>Requirements &amp; tech stack</p></div>
        </div>
        <div class="arrow-down">▼</div>
        <div class="agent-card">
            <div class="agent-icon">🏛️</div>
            <div class="agent-info"><h4>Architect</h4><p>File structure (JSON spec)</p></div>
        </div>
        <div class="arrow-down">▼</div>
        <div class="agent-card">
            <div class="agent-icon">💻</div>
            <div class="agent-info"><h4>Coder</h4><p>Full source implementation</p></div>
        </div>
        <div class="arrow-down">▼</div>
        <div class="agent-card">
            <div class="agent-icon">📦</div>
            <div class="agent-info"><h4>Output</h4><p>Downloadable ZIP project</p></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ── Generation Logic ──────────────────────────────────────────────────────────
if generate_btn:
    if not user_prompt.strip():
        st.error("⚠️ Please describe your project before generating.")
    elif not os.environ.get("GROQ_API_KEY") and not api_key:
        st.error("🔑 A Groq API Key is required. Add it in the sidebar or set GROQ_API_KEY in your .env file.")
    else:
        with st.status("🏗️ Building your project — this takes 1–3 minutes...", expanded=True) as status:
            try:
                st.write("🗺️ **Planner Node** — Analyzing requirements...")
                st.write("🏛️ **Architect Node** — Designing file structure...")
                st.write("💻 **Coder Node** — Writing source code...")
                st.write("📦 **Writer Node** — Saving files & creating ZIP...")

                from graph import run_coding_graph
                selected_model = MODEL_OPTIONS[model_choice]
                result = run_coding_graph(user_prompt=user_prompt, model=selected_model)
                st.session_state.result = result

                file_count = len(result.get("files", {}))
                st.write(f"✅ Done! Generated **{file_count}** file(s).")
                status.update(label=f"✅ Build complete — {file_count} files generated!", state="complete")

            except Exception as e:
                status.update(label="❌ Build failed", state="error")
                st.error(f"**Error:** {str(e)}")
                st.info("💡 Check your API key and model selection, then try again.")

# ── Results Section ───────────────────────────────────────────────────────────
if "result" in st.session_state and st.session_state.result:
    res = st.session_state.result
    st.divider()

    tab_files, tab_plan, tab_arch, tab_raw = st.tabs([
        "📁 Project Files",
        "🗺️ Project Plan",
        "🏛️ Architecture",
        "📄 Raw Output",
    ])

    with tab_files:
        files = res.get("files", {})
        if files:
            zip_path = res.get("zip_path")
            if zip_path and Path(zip_path).exists():
                with open(zip_path, "rb") as f:
                    st.download_button(
                        "⬇️ Download Full Project (ZIP)",
                        f.read(),
                        file_name="devforge_project.zip",
                        mime="application/zip",
                        use_container_width=True,
                    )
            st.markdown(f"**{len(files)} files generated:**")
            for filename, content in files.items():
                lang = filename.rsplit(".", 1)[-1] if "." in filename else "text"
                with st.expander(f"📄 `{filename}`"):
                    st.code(content, language=lang)
        else:
            st.info("No files were parsed. See the Raw Output tab for the coder's response.")

    with tab_plan:
        plan_text = res.get("plan", "")
        if plan_text:
            st.markdown(plan_text)
        else:
            st.info("No plan output captured.")

    with tab_arch:
        arch_text = res.get("architecture", "")
        if arch_text:
            st.code(arch_text, language="json")
        else:
            st.info("No architecture output captured.")

    with tab_raw:
        st.code(res.get("code", "No output captured."), language="markdown")