This repo a minimal open-source project that shows how the **Model Context Protocol (MCP)** can be used to connect LLM with real-world educational operations.   It simulates a small AI training course, powered by **LLaMA 3.2** running locally through **Ollama**, integrated via **LangChain** and **FastMCP**.

## Purpose
This demo provides a practical, reproducible example for developers learning how to:
- Expose tools using the Model Context Protocol  
- Interact with a local open-source LLM (LLaMA 3.2) through LangChain  
- Manage structured data (students, attendance, payments) via natural-language queries  

It is designed as a lightweight, educational showcase, not a production system.


## Capabilities

| Tool | Description |
|------|--------------|
| **Add student** | Registers a new learner in the course database |
| **Record attendance** | Tracks participation for specific classes |
| **Calculate total income** | Aggregates all student payments for a given month |

Each tool runs independently (non-sequential), following MCP’s modular design philosophy.


## How to run?
```bash
python server.py --server_type=sse
```
```bash
python langchain_client.py
```

###  Runtime Flow
1️. **Initialization Phase**
*   Server starts and registers tools
*   Client connects to the server
*   Client discovers available tools
*   Agent initializes with those tools

2️. **Interaction Phase**
*   User sends a natural-language request
*   Agent selects the right tool and forms an SQL query
*   MCP executes the query and returns results
*   Agent formats a clean, human-readable response


##  Tech Stack
- **Language:** Python 3.10+  
- **Frameworks:** FastMCP · LangChain · SQLite  
- **LLM Engine:** Ollama (LLaMA 3.2)  
- **Environment:** Localhost / Offline compatible  

---

This demo uses a **lightweight SQLite database** to store structured course information. SQLite was chosen for simplicity [easy to inspect, reset, and extend]. For larger deployments, any SQL-based system (PostgreSQL, MySQL) can replace it without changing the MCP interface.
