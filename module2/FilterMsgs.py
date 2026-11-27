# Advance ways to work with msgs in graph state
import os
from pprint import pprint
from langchain_core.messages import AIMessage, HumanMessage
from dotenv import load_dotenv
from langchain_groq import ChatGroq

from langgraph.graph import MessagesState, StateGraph, START, END

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=GROQ_API_KEY # type: ignore
)

# messages=[AIMessage(content="So you said you were researching ocean mamals?", name="Bot"), 
#     HumanMessage(content="Yes, I know about whales. But what others I should learn about?", name="Minal")]
# for m in messages:
#     m.pretty_print()

# llm.invoke(messages)

# Node
# def chat_model(state: MessagesState):
#     response = llm.invoke(state["messages"])
#     print("CONTENT:", response.content)
#     print("REASONING:", response.additional_kwargs.get("reasoning_content"))
#     return {"messages": [response]}

# # Build Graph
# builder = StateGraph(MessagesState)
# builder.add_node("chat_model",chat_model)
# builder.add_edge(START,"chat_model")
# builder.add_edge("chat_model", END)

# graph = builder.compile()

# output = graph.invoke({"messages": messages}) # type: ignore

# for m in output["messages"]:
#     m.pretty_print()

# A practical issue in working with messages is managing long running conversations. It can be very token intensive.
# Few ways to address this: One trick is to use "RemoveMessage"

from langchain_core.messages import RemoveMessage

# define a function "filter_messages" that takes in our state, and decides to delete all except 2 most recent messages
def filter_messages(state: MessagesState):
    # Delete all but 2 most recent messages
    delete_messages = [RemoveMessage(id=m.id) for m in state["messages"][:-2]] # type: ignore
    return {"messages": delete_messages}

# The add_messages reducer in MessageState, recognizes this RemoveMessage, and it will actually remove messages from state based on the ids specified here.
# So this is a very simple way to remove messages from the message queue. Simply applying this,RemoveMessage by id and then using prebuilt add_messages reducer

# if you don't want to modify the graph state, filter msgs you pass to the chat model
def chat_model_node(state: MessagesState):
    return {"messages": [llm.invoke(state["messages"][-1:])]} #passing a subset of messages

# Build Graph
builder = StateGraph(MessagesState)
builder.add_node("chat_model",chat_model_node)
builder.add_node("filter", filter_messages)
builder.add_edge(START,"filter")
builder.add_edge("filter","chat_model")
builder.add_edge("chat_model", END)


# Message List
messages = [AIMessage(content="Hi", name="Bot", id=1)]
messages.append(HumanMessage(content="Hi", name="Minal", id=2)) # type: ignore
messages.append(AIMessage(content="So you said you were researching ocean mamals?", name="Bot", id=3))
messages.append(HumanMessage(content="Yes, I know about whales. But what others I should learn about?", name="Minal", id=4)) # type: ignore

graph = builder.compile()
output = graph.invoke({"messages": messages}) # type: ignore
for m in output["messages"]:
    m.pretty_print()

# let's take our msg list and append the most recent LLM response to it + a follow up question.
messages.append(output["messages"][-1])
messages.append(HumanMessage(content="Tell me about Narwhals", name="Minal")) # type: ignore

for m in messages:
    m.pretty_print()

# Now we only want to invoke the llm with the last msg in the list, but our state will be unchained.
# Invoke using msg filtering. Wee see that the state still contains all the msgs and answers about Narwhals
# confirm using LangSmith to check that the whole message history is excluded, which is exactly what we want.

output = graph.invoke({"messages": messages}) # type: ignore
for m in output["messages"]:
    m.pretty_print()