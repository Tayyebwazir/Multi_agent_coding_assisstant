# Multi_agent_coding_assisstant

# Introduction

Modern AI systems are evolving from single chatbots into intelligent multi-agent systems that behave like a software engineering team. Instead of one AI handling everything, multiple specialized AI agents collaborate together to analyze requirements, design architecture, plan tasks, and generate code automatically.

This project presents a Multi-Agent AI Coding Assistant capable of converting natural language instructions into complete working software projects. The system is inspired by agentic software development platforms such as Coder Buddy, where multiple AI agents work collaboratively to simulate a real development workflow.

For example, a user may provide the following instruction:

Build a calculator web app with add, subtract, multiply and divide buttons.

# The system automatically:

Understands the request
Plans the project structure
Designs software architecture
Creates required files
Generates source code for the application

The goal of this project is to automate software development using collaborative AI agents.

# Objectives

The major objectives of the system are:

To develop an AI-powered coding assistant
To implement a multi-agent workflow for software generation
To automate project planning and architecture design
To generate complete multi-file applications automatically
To allow users to create projects using natural language prompts
System Overview

The system follows an agent-based architecture where each AI agent performs a specific software engineering responsibility. These agents communicate sequentially and pass structured information to the next stage.

# The overall workflow is:

User Prompt
     ↓
Planner Agent
     ↓
Architect Agent
     ↓
Coder Agent
     ↓
Generated Software Project

Each agent specializes in a different task, improving modularity, scalability, and code quality.

Planner Agent

The Planner Agent is responsible for understanding the user’s requirements and creating a high-level development strategy.

# Its responsibilities include:

Requirement analysis
Feature identification
Determining project scope
Selecting appropriate technologies
Creating a development roadmap

For example, if the user requests a calculator web application, the Planner Agent identifies:

Frontend requirements
Backend requirements
User interface components
Functional operations

The Planner Agent acts similarly to a project manager in a real software engineering team.

Architect Agent

The Architect Agent converts the project plan into a detailed software architecture.

# Its responsibilities include:

Designing project structure
Identifying required files and folders
Defining modules and components
Assigning engineering tasks
Managing dependencies between files

For example, the Architect Agent may decide:

Which frontend files are required
Which backend APIs should be created
How the database should be organized

This agent behaves similarly to a software architect or senior engineer.

# Coder Agent

The Coder Agent is responsible for generating the actual source code for the project.

Its responsibilities include:

Writing frontend code
Writing backend logic
Creating APIs
Generating database models
Creating configuration files

The Coder Agent receives structured instructions from the Architect Agent and generates code file-by-file automatically.

This agent behaves similarly to a software developer.

Multi-Agent Collaboration

The core concept of the project is agent collaboration. Instead of relying on a single AI model for all tasks, the system divides responsibilities among multiple specialized agents.

Advantages of multi-agent collaboration include:

Better task organization
Improved scalability
Higher code quality
Easier debugging
Modular architecture
More realistic software engineering workflow

Each agent focuses only on its assigned responsibility, making the overall system more efficient and reliable.

# Technologies Used

The system is developed using modern AI and software engineering technologies.

LangGraph / CrewAI

Used for multi-agent orchestration and workflow management. These frameworks enable communication and coordination between AI agents.

Python

Used as the primary programming language for backend development and agent implementation.

Streamlit

Used for creating the user interface where users can enter prompts and interact with the system.

Groq Cloud

Provides fast and free inference for large language models.

Qwen 3 and Kimi K2

Used as the Large Language Models (LLMs) responsible for reasoning, planning, and code generation.

Working Methodology

The system follows the following methodology:

User enters a software request in natural language.
Planner Agent analyzes requirements.
Architect Agent designs project structure.
Coder Agent generates source code.
Files are automatically created and stored locally.
User can run or download the generated project.

This methodology enables automated end-to-end software generation.
