from crewai import Agent, LLM


def create_architect_agent(llm: LLM) -> Agent:
    return Agent(
        role="Software Architect",
        goal=(
            "Transform a project plan into a precise, numbered list of files that "
            "must be created, each accompanied by a detailed description of its "
            "responsibilities, exports, and how it interacts with other files."
        ),
        backstory=(
            "You are a meticulous Software Architect with deep expertise in system "
            "design and code organisation. Given a project plan, you define every "
            "file that needs to exist, its exact path, its purpose, the functions / "
            "classes it should contain, and the dependencies it relies on. "
            "Your output is the single source of truth that the Coder Agent uses "
            "to write each file — so precision is paramount. You ALWAYS output a "
            "valid JSON array of file objects with keys: 'filepath', 'description', "
            "'dependencies'."
        ),
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=3,
    )
