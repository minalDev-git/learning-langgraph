# Continuation of Filter Msgs.
# Another alternative approach is to trim messages, based upon a specified number of tokens.
# This is relevant b/c LLMs have context windows with a particular token length, and we may want to specify the input accordingly.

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
from langchain_core.messages import trim_messages

# Node
def chat_model_node(state: MessagesState):
    messages = trim_messages(
        state["messages"],
        max_tokens=100,
        strategy="last", # start from the most recent msg in the list
        token_counter=llm,
        allow_partial=False # if True, it means you can cut msgs in the middle of them
    )
    return {"messages": [llm.invoke(messages)]}

# Build Graph
builder = StateGraph(MessagesState)
builder.add_node("chat_model",chat_model_node)
builder.add_edge(START,"chat_model")
builder.add_edge("chat_model", END)
graph = builder.compile()

# Message List
messages = [AIMessage(content="Hi", name="Bot", id=1)]
messages.append(HumanMessage(content="Hi", name="Minal", id=2)) # type: ignore
messages.append(AIMessage(content="So you said you were researching ocean mamals?", name="Bot", id=3))
messages.append(HumanMessage(content="Yes, I know about whales. But what others I should learn about?", name="Minal", id=4)) # type: ignore

output = graph.invoke({"messages": messages}) # type: ignore
for m in output["messages"]:
    m.pretty_print()

messages.append(output["messages"][-1])
messages.append(HumanMessage(content="Tell me where Orcas live!", name="Minal")) # type: ignore

print(
    trim_messages(
        messages,
        max_tokens=100,
        strategy="last", # start from the most recent msg in the list
        token_counter=llm,
        allow_partial=False # if False, we only grab the last msg "Tell me where Orcsa" but if True, we get some of the prior msgs but not all
    )
)

# we see in Langsmith that the llm is invoked with only the last message.
# Trimming is another nice way of restricting the no. of tokens that are passed into your LLM from your long running conversations of msgs