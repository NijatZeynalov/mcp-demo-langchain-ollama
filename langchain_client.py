import asyncio
import nest_asyncio
from langchain_ollama import ChatOllama
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import MCPTool
from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, HumanMessagePromptTemplate
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain.tools import Tool
import httpx


# Enable nested asyncio (for notebooks or multiple event loops)
nest_asyncio.apply()


# ----------------------------------------------------------------
#  Prompt template (updated for course management context)
# ----------------------------------------------------------------
REACT_TEMPLATE = """You are an intelligent teaching assistant that helps manage a course database.
You can perform three main actions:
1. Add new students
2. Record attendance
3. Calculate total income for the group

You have access to the following tools:

{tools}

Use this reasoning format:
Question: the user question
Thought: reason about what tool to use
Action: one of [{tool_names}]
Action Input: the SQL query to execute
Observation: result of the action
Thought: reflect on what happened
Final Answer: give the user a clear, concise answer

Examples:

Question: Add Aysel Aliyeva with phone +994505551122 and email aysel@academy.az
Thought: I need to add a new student
Action: add_student
Action Input: INSERT INTO students (name, phone, email) VALUES ('Aysel Aliyeva', '+994505551122', 'aysel@academy.az')
Observation: Data added successfully
Final Answer: Successfully added student Aysel Aliyeva to the database.

Question: Mark Rauf Hasanov as present for November 6
Thought: I need to record attendance
Action: record_attendance
Action Input: INSERT INTO attendance (student_id, date, status) VALUES (1, '2025-11-06', 'Present')
Observation: Attendance recorded
Final Answer: Marked Rauf Hasanov as present for November 6.

Question: Calculate total income for November
Thought: I need to query all payments for the month
Action: calculate_total_income
Action Input: SELECT SUM(amount) FROM payments WHERE date LIKE '2025-11-%'
Observation: [(2450.0,)]
Final Answer: The total income for November is 2450 AZN.

Begin!

Question: {input}
{agent_scratchpad}
"""


# ----------------------------------------------------------------
#  LangChain MCP Client
# ----------------------------------------------------------------
class LangchainMCPClient:
    def __init__(self, mcp_server_url="http://127.0.0.1:8000"):
        print("Initializing LangChain MCP Client...")

        # LLM configuration — open-source LLaMA 3.2 via Ollama
        self.llm = ChatOllama(
            model="llama3.2",
            temperature=0.6,
            streaming=False
        )

        # MCP server configuration
        server_config = {
            "default": {
                "url": f"{mcp_server_url}/sse",
                "transport": "sse",
            }
        }
        print(f"Connecting to MCP server at {mcp_server_url}...")
        self.mcp_client = MultiServerMCPClient(server_config)
        self.chat_history = []

        # System role prompt for this agent
        self.SYSTEM_PROMPT = """You are an AI assistant that helps manage an AI course system.
You can add students, record attendance, and calculate financial summaries.
Always:
1. Format SQL queries correctly.
2. Use single quotes around text.
3. Return clear, simple responses to the user."""

    # ------------------------------------------------------------
    async def check_server_connection(self):
        """Verify MCP server connectivity (supports persistent SSE stream)."""
        base_url = self.mcp_client.connections["default"]["url"].replace("/sse", "")
        sse_url = f"{base_url}/sse"
        print(f" Testing MCP connection at {sse_url}...")

        try:
            # Try connecting to the SSE endpoint
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(sse_url, timeout=5.0)

                # A 200 response means the endpoint accepted the connection
                if response.status_code == 200:
                    print(" MCP server reachable — SSE connection established.")
                    return True

                print(f" Unexpected status code: {response.status_code}")
                return False

        # ---- Normal and expected case for SSE ----
        except httpx.ReadTimeout:
            # SSE endpoints keep the stream open forever,
            # so a timeout here means the server is actually reachable.
            print(" SSE connection open (stream timeout is normal). Proceeding...")
            return True

        # ---- Other network errors ----
        except httpx.ConnectError:
            print(f" Could not connect to MCP server at {base_url}. Is it running?")
            return False

        except Exception as e:
            print(f" Unexpected connection error: {type(e).__name__} - {e}")
            return False

    # ------------------------------------------------------------
    async def initialize_agent(self):
        """Initialize the LangChain agent with MCP tools"""
        print("\nInitializing agent...")
        if not await self.check_server_connection():
            raise ConnectionError("Cannot connect to MCP server. Is it running?")

        # Retrieve tools from the MCP server
        mcp_tools = await self.mcp_client.get_tools()

        # Expecting exactly 3 tools
        if len(mcp_tools) < 3:
            raise ValueError(f"Expected 3 tools, got {len(mcp_tools)}")

        # Define async wrappers for each MCP tool
        async def add_student_wrapper(query: str):
            tool = mcp_tools[0]
            result = await tool.ainvoke({"query": query})
            return " Student added successfully" if result else " Failed to add student."

        async def record_attendance_wrapper(query: str):
            tool = mcp_tools[1]
            result = await tool.ainvoke({"query": query})
            return " Attendance recorded" if result else " Failed to record attendance."

        async def calculate_total_income_wrapper(query: str = "SELECT SUM(amount) FROM payments"):
            tool = mcp_tools[2]
            result = await tool.ainvoke({"query": query})
            if result and isinstance(result, list) and result[0][0]:
                return f" Total income: {result[0][0]} AZN"
            return "No income records found."

        # Register LangChain tool wrappers
        self.tools = [
            Tool(
                name="add_student",
                description="Add a student to the course database.",
                func=lambda x: "Use async version",
                coroutine=add_student_wrapper
            ),
            Tool(
                name="record_attendance",
                description="Record a student's attendance in the course database.",
                func=lambda x: "Use async version",
                coroutine=record_attendance_wrapper
            ),
            Tool(
                name="calculate_total_income",
                description="Calculate the total course income.",
                func=lambda x: "Use async version",
                coroutine=calculate_total_income_wrapper
            )
        ]

        # Create REACT-style agent prompt
        system_message = SystemMessage(content=self.SYSTEM_PROMPT)
        human_message = HumanMessagePromptTemplate.from_template(REACT_TEMPLATE)
        prompt = ChatPromptTemplate.from_messages([system_message, human_message]) \
            .partial(tool_names="add_student, record_attendance, calculate_total_income")

        # Build the agent
        self.agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        # Create the agent executor
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=1,
            early_stopping_method="force",
            return_intermediate_steps=True
        )

        print("\n Agent initialized with 3 tools:")
        for tool in self.tools:
            print(f" - {tool.name}: {tool.description}")

    # ------------------------------------------------------------
    async def process_message(self, user_input: str) -> str:
        """Handle a user message and return agent output"""
        try:
            print(f"\n User: {user_input}")
            response = await self.agent_executor.ainvoke({
                "input": user_input,
                "chat_history": self.chat_history
            })

            # Extract last observation or output
            if isinstance(response, dict) and "intermediate_steps" in response:
                steps = response["intermediate_steps"]
                if steps and isinstance(steps[-1], tuple):
                    _, observation = steps[-1]
                    result = str(observation)
                    self.chat_history.extend([
                        HumanMessage(content=user_input),
                        AIMessage(content=result)
                    ])
                    print(f" Agent: {result}")
                    return result
            return " Could not process your request."
        except Exception as e:
            return f" Error: {e}"

    # ------------------------------------------------------------
    async def interactive_chat(self):
        """Start an interactive chat session"""
        print("\n Chat started (type 'exit' to quit)")
        while True:
            user_input = input("\nYou: ")
            if user_input.lower() == "exit":
                print(" Goodbye!")
                break
            result = await self.process_message(user_input)
            print("\nAgent:", result)


# ------------------------------------------------------------
#  Entry point
# ------------------------------------------------------------
async def main():
    try:
        print(" Starting LangChain MCP Client (Course Demo)...")
        client = LangchainMCPClient()
        await client.initialize_agent()
        await client.interactive_chat()
    except ConnectionError as e:
        print(f" Connection Error: {e}")
    except Exception as e:
        print(f" Unexpected Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
