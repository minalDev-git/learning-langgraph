# Chatbot with Summarizing Messages and Memory (External and in-chat memory)
# Chatbot will equip memory, supporting long-running conversations without incurring high token cost/latency

import os
import sqlite3
from langchain_core.messages import SystemMessage, HumanMessage, RemoveMessage
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import MessagesState, StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=GROQ_API_KEY # type: ignore
)

class State(MessagesState):
    # built-in messages key in MessagesState
    summary: str #contains running summary of the conversation

# define a node that calls our LLM that incorporates, if it exists, into the prompt
def call_model(state: State):

    # Get a summary if it exists
    summary = state.get("summary","")

    # if there is summary, then we add it
    if summary:

        # add summary to System Message
        system_message = f"Summmary of conversation earlier: {summary}"

        # Append summary to any newer messages
        messages = [SystemMessage(content=system_message)] + state["messages"]
    else:
        messages = state["messages"]

    response = llm.invoke(messages)
    return {"messages": response}

# Node to produce a summary
def summarize_conversation(state: State):

    # First, we'll get any existing summary
    summary = state.get("summary","")

    # Create our summarization prompt
    if summary:

        # A summary already exists
        summary_message = (
            f"This is a summary of a conversation to date: {summary}\n\n"
            "Extend the message summary by taking into account the new mesages above:"
        )
    else:
        summary_message = "Create a summary of the conversation above:"

    # Add prompt to our history
    messages = state["messages"] + [HumanMessage(content=summary_message)]
    response = llm.invoke(messages)

    # we use the RemoveMessage trick, to delete all the messages except the 2 most recent
    delete_messages = [RemoveMessage(id=m.id) for m in state["messages"][:-2]] # type: ignore
    return {"summary": response.content, "messages": delete_messages}

# Conditional edge to determine whether to produce a summary based on conversational length
def should_continue(state: State):
    # Determine whether to end or summarize the conversation
    """Return the next node to execute"""

    message = state["messages"]

    # if there are > 6 messages, then we summarize the conversation
    if len(message) > 6:
        return "summarize_conversation"

    # Otherwise we just end
    return END

#  Define a new graph
workflow = StateGraph(State)
workflow.add_node("conversation", call_model)
workflow.add_node("summarize_conversation", summarize_conversation)

# Set the entrypoint as conversation
workflow.add_edge(START,"conversation")
workflow.add_conditional_edges(
    "conversation",
    should_continue,
    {
        "summarize_conversation": "summarize_conversation",
        END: END
    }
)
workflow.add_edge("summarize_conversation", END)

def build_graph():
    """Create a graph using SQLite for durable, local checkpoint storage."""
    db_path = os.path.join(os.path.dirname(__file__), "state_db", "example.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    # Keep the connection open for as long as the compiled graph is in use.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    return workflow.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    from langchain_core.runnables import RunnableConfig

    graph = build_graph()
    config: RunnableConfig = {"configurable": {"thread_id": "1"}}

    while True:
        user_text = input("You: ").strip()
        if user_text.lower() in {"quit", "exit"}:
            break
        result = graph.invoke({"messages": [HumanMessage(content=user_text)]}, config) # type: ignore
        result["messages"][-1].pretty_print()
