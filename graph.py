"""
graph.py  –  LangGraph-powered replacement for crew.py

Three-agent pipeline: Planner → Architect → Coder
Each agent is a LangGraph node; edges are sequential.
The graph is compiled once and reused across runs.
"""

import os
import re
import uuid
import json
import zipfile
from pathlib import Path
from typing import TypedDict, Optional, Callable

from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END


# ── Output directory ──────────────────────────────────────────────────────────
OUTPUT_BASE = Path(__file__).parent / "output_projects"
OUTPUT_BASE.mkdir(exist_ok=True)


# ─────────────────────────────────────────────────────────────────────────────
# 1.  Graph State  (shared dict that flows between nodes)
# ─────────────────────────────────────────────────────────────────────────────
class CodingState(TypedDict):
    user_prompt: str          # original request
    model: str                # groq model id (without "groq/" prefix)
    plan: str                 # Planner output
    architecture: str         # Architect output (JSON string)
    code: str                 # Coder raw output
    files: dict               # {filepath: content}
    zip_path: str             # absolute path to zip
    project_dir: str          # absolute path to project folder
    error: Optional[str]      # any error message


# ─────────────────────────────────────────────────────────────────────────────
# 2.  Helper – build the LLM
# ─────────────────────────────────────────────────────────────────────────────
def _get_llm(model: str, temperature: float = 0.3) -> ChatGroq:
    """Return a ChatGroq instance for the given model string."""
    # Strip leading "groq/" if the caller includes it
    clean_model = model.removeprefix("groq/")
    return ChatGroq(
        model=clean_model,
        temperature=temperature,
        groq_api_key=os.environ.get("GROQ_API_KEY", ""),
    )


# ─────────────────────────────────────────────────────────────────────────────
# 3.  Node functions
# ─────────────────────────────────────────────────────────────────────────────

def planner_node(state: CodingState) -> CodingState:
    """Analyze the user prompt and produce a structured project plan."""
    llm = _get_llm(state["model"])

    system = (
        "You are a seasoned Principal Engineer with 15+ years of experience "
        "planning and shipping software. You decompose vague ideas into concrete, "
        "actionable plans. Always choose the simplest stack that satisfies requirements. "
        "Be structured and unambiguous so downstream agents can work without confusion."
    )

    user = (
        f"The user wants to build the following project:\n\n"
        f'"""\n{state["user_prompt"]}\n"""\n\n'
        "Produce a detailed project plan that covers:\n"
        "1. Project name and one-line summary\n"
        "2. Technology stack (languages, frameworks, libraries)\n"
        "3. Key features and what each feature does\n"
        "4. High-level folder/module structure\n"
        "5. Any important constraints, assumptions, or design decisions\n\n"
        "Be specific and thorough. This plan is handed to an Architect next."
    )

    response = llm.invoke([
        {"role": "system", "content": system},
        {"role": "user",   "content": user},
    ])
    return {**state, "plan": response.content}


def architect_node(state: CodingState) -> CodingState:
    """Turn the plan into a JSON file-spec array."""
    llm = _get_llm(state["model"])

    system = (
        "You are a meticulous Software Architect. Given a project plan, you define "
        "every file that needs to exist, its exact path, its purpose, the functions / "
        "classes it should contain, and its dependencies. "
        "You ALWAYS output a valid JSON array of objects with keys: "
        "'filepath', 'description', 'dependencies'. No markdown fences. No commentary."
    )

    user = (
        f"Project plan:\n\n{state['plan']}\n\n"
        "Using the project plan above, produce an exhaustive JSON array where each "
        "element describes one file to create. Keys per object:\n"
        "  - filepath   : relative path from project root\n"
        "  - description: detailed description of what this file does\n"
        "  - dependencies: list of other files or packages this file imports\n\n"
        "Output ONLY the JSON array. No markdown fences. No commentary."
    )

    response = llm.invoke([
        {"role": "system", "content": system},
        {"role": "user",   "content": user},
    ])
    return {**state, "architecture": response.content}


def coder_node(state: CodingState) -> CodingState:
    """Write complete source code for every file in the architect's spec."""
    llm = _get_llm(state["model"], temperature=0.2)

    system = (
        "You are an elite Full-Stack Engineer who writes clean, idiomatic, "
        "well-structured code. You never use placeholder comments — you always "
        "implement the real, working logic. For EACH file output exactly:\n\n"
        "===FILE: <filepath>===\n"
        "<full file contents>\n"
        "===END FILE===\n\n"
        "Do NOT omit any file. Do NOT truncate any file content."
    )

    user = (
        f"Project plan:\n{state['plan']}\n\n"
        f"File specifications:\n{state['architecture']}\n\n"
        "Write complete, production-quality code for EVERY file listed above.\n"
        "Rules:\n"
        "• No placeholder comments (e.g. '# TODO', '# implement here')\n"
        "• Every function and class must be fully implemented\n"
        "• Include clear docstrings and inline comments\n"
        "• Follow language/framework best practices\n"
        "• Include a requirements.txt or package.json if needed\n\n"
        "Output format — repeat this block for EACH file:\n\n"
        "===FILE: <relative/filepath>===\n"
        "<complete file contents>\n"
        "===END FILE==="
    )

    response = llm.invoke([
        {"role": "system", "content": system},
        {"role": "user",   "content": user},
    ])
    return {**state, "code": response.content}


def writer_node(state: CodingState) -> CodingState:
    """Parse coder output and write files + zip to disk."""
    files = _parse_coder_output(state["code"])
    if not files:
        files = {"generated_output.txt": state["code"]}

    project_id   = uuid.uuid4().hex[:8]
    project_name = _slugify(state["user_prompt"])[:40] + f"_{project_id}"
    project_dir  = str(OUTPUT_BASE / project_name)

    _write_project_files(files, project_dir)
    zip_path = _zip_project(project_dir, project_name)

    return {**state, "files": files, "project_dir": project_dir, "zip_path": zip_path}


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Build & compile the graph
# ─────────────────────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    """Construct the LangGraph StateGraph and return the compiled app."""
    builder = StateGraph(CodingState)

    # Register nodes
    builder.add_node("planner",   planner_node)
    builder.add_node("architect", architect_node)
    builder.add_node("coder",     coder_node)
    builder.add_node("writer",    writer_node)

    # Sequential edges
    builder.add_edge(START,       "planner")
    builder.add_edge("planner",   "architect")
    builder.add_edge("architect", "coder")
    builder.add_edge("coder",     "writer")
    builder.add_edge("writer",    END)

    return builder.compile()


# Compile once at import time
coding_graph = build_graph()


# ─────────────────────────────────────────────────────────────────────────────
# 5.  Public API  (mirrors old run_coding_crew signature)
# ─────────────────────────────────────────────────────────────────────────────

def run_coding_graph(
    user_prompt: str,
    model: str,
    on_step: Optional[Callable[[str, str], None]] = None,
) -> dict:
    """
    Run the LangGraph coding pipeline.

    Parameters
    ----------
    user_prompt : str  — Natural-language project description.
    model       : str  — Groq model identifier (with or without 'groq/' prefix).
    on_step     : callable(agent_name, output_text) — optional progress hook.

    Returns
    -------
    dict with keys: plan, architecture, code, files, zip_path, project_dir
    """
    initial_state: CodingState = {
        "user_prompt": user_prompt,
        "model": model,
        "plan": "",
        "architecture": "",
        "code": "",
        "files": {},
        "zip_path": "",
        "project_dir": "",
        "error": None,
    }

    # Stream node-by-node so we can fire on_step callbacks
    final_state = initial_state.copy()
    for step_output in coding_graph.stream(initial_state):
        node_name, node_state = next(iter(step_output.items()))
        final_state.update(node_state)

        if on_step:
            label_map = {
                "planner":   ("Planner",   final_state.get("plan", "")),
                "architect": ("Architect", final_state.get("architecture", "")),
                "coder":     ("Coder",     final_state.get("code", "")),
                "writer":    ("Writer",    f"Wrote {len(final_state.get('files', {}))} file(s)"),
            }
            if node_name in label_map:
                agent, output = label_map[node_name]
                on_step(agent, output)

    return {
        "plan":         final_state.get("plan", ""),
        "architecture": final_state.get("architecture", ""),
        "code":         final_state.get("code", ""),
        "files":        final_state.get("files", {}),
        "zip_path":     final_state.get("zip_path", ""),
        "project_dir":  final_state.get("project_dir", ""),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6.  File utilities
# ─────────────────────────────────────────────────────────────────────────────

def _parse_coder_output(raw: str) -> dict:
    """Extract ===FILE: path=== … ===END FILE=== blocks into {path: content}."""
    pattern = r"===FILE:\s*(.+?)===\n(.*?)===END FILE==="
    matches = re.findall(pattern, raw, re.DOTALL)
    return {path.strip(): content.strip() for path, content in matches}


def _write_project_files(files: dict, project_dir: str) -> None:
    base = Path(project_dir)
    base.mkdir(parents=True, exist_ok=True)
    for rel_path, content in files.items():
        dest = base / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")


def _zip_project(project_dir: str, project_name: str) -> str:
    base    = Path(project_dir)
    zip_out = base.parent / f"{project_name}.zip"
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in base.rglob("*"):
            if file.is_file():
                zf.write(file, file.relative_to(base.parent))
    return str(zip_out)


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "_", text)
    return text