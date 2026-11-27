from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from operator import add

# Default overwriting State
# class State(TypedDict):
#     foo: int

# def node_1(state: State)-> State:
#     print("__Node1 __")
#     return {"foo":state["foo"] + 1} #overwriting the value ofoo with "foo + 1"

# # Build Graph
# builder = StateGraph(State)
# builder.add_node("node_1",node_1)
# builder.add_edge(START,"node_1")
# builder.add_edge("node_1",END)

# graph = builder.compile()
# graph.invoke({"foo":1})

# Branching
# class State(TypedDict):
#     foo: int

# def node_1(state: State)-> State:
#     print("__Node1 __")
#     return {"foo":state["foo"] + 1}

# def node_2(state: State)-> State:
#     print("__Node1 __")
#     return {"foo":state["foo"] + 1}

# def node_3(state: State)-> State:
#     print("__Node1 __")
#     return {"foo":state["foo"] + 1}

# This graph will throw InvalidUpdateError: At key 'foo': Can receive only one value per step. Use an Annotated key to handle multiple values.
# B/c we are trying to make simultaneous updates to the same key in the same step (node_2 and node_3). Ambigious b/c which node overwrites the value?
# Build Graph
# builder = StateGraph(State)
# builder.add_node("node_1",node_1)
# builder.add_node("node_2",node_2)
# builder.add_node("node_3",node_3)

# builder.add_edge(START,"node_1")

# These 2 nodes: node_2 and node_3, run in parallel. So they are actually part of the same step.
# builder.add_edge("node_1","node_2")
# builder.add_edge("node_1","node_3")

# builder.add_edge("node_2",END)
# builder.add_edge("node_3",END)

# graph = builder.compile()
# graph.invoke({"foo":1})

# from langgraph.errors import InvalidUpdateError

# try:
#     graph.invoke({"foo":1})
# except InvalidUpdateError as e:
#     print("InvalidUpdateError Occurred", e)

class State(TypedDict):
    foo: Annotated[list[int],add]

# def node_1(state: State)-> State:
#     print("__Node1 __")
#     return {"foo": [state["foo"][-1] + 1]}

# def node_2(state: State)-> State:
#     print("__Node2 __")
#     return {"foo": [state["foo"][-1] + 1]}

# def node_3(state: State)-> State:
#     print("__Node3 __")
#     return {"foo": [state["foo"][-1] + 1]}

# Build Graph
# builder = StateGraph(State)
# builder.add_node("node_1",node_1)
# builder.add_node("node_2",node_2)
# builder.add_node("node_3",node_3)

# builder.add_edge(START,"node_1")

# builder.add_edge("node_1","node_2")
# builder.add_edge("node_1","node_3")

# builder.add_edge("node_2",END)
# builder.add_edge("node_3",END)

# graph = builder.compile()
# print(graph.invoke({"foo":[1]}))

# try:
#     print(graph.invoke({"foo":None})) # type: ignore
# except TypeError as e:
#     print(f"TypeError occured! {e}")

def reduce_list(left: list | None, right: list | None) -> list:
    """Safely combine 2 lists, handling cases where either or both inputs might be None.

    Args:
    left (list | None): the first list to combine, or None
    right (list | None): the second list to combine, or None

    Returns:
    list: a new list containing all elements from both input lists.
            If an input is None, it is treated as an empty list.
    """
    if not left:
        left = []
    if not right:
        right = []

    return left + right
    

class CustomReducerState(TypedDict):
    foo: Annotated[list[int],reduce_list] # using our custom reducer function

def node_1(state: CustomReducerState)-> CustomReducerState:
    print("__Node1 __")
    return {"foo": [2]}

# Build Graph
builder = StateGraph(CustomReducerState)
builder.add_node("node_1",node_1)

# Logic
builder.add_edge(START,"node_1")
builder.add_edge("node_1",END)

# Add
graph = builder.compile()

try:
    # graph wasn't allowed to handle edge case where we pass null input, so our reducer function is able to do that
    print(graph.invoke({"foo": None})) # type: ignore
except TypeError as e:
    print(f"TypeError occured! {e}")

# built-in add_messages reducer to append msgs
from langgraph.graph.message import add_messages
from langchain_core.messages import AIMessage, HumanMessage

# REWRITING

# Initial State
initial_messages = [AIMessage(content="Hello! How can I assist you?", name="Model", id=1), 
    HumanMessage(content="I am looking for information on marine biology", name="Minal", id=2) 
]
# New message to add
new_msg = HumanMessage(content="I'm looking for information on whales, specifically.",name="Minal", id=2)

# if you supply the "id" and pass it to add_message reducer, it'll simply overwrite the value of the existing message with the same id
print(add_messages(initial_messages, new_msg))

# REMOVING

# Message List
messages = [AIMessage(content="Hi", name="Bot", id=1)]
messages.append(HumanMessage(content="Hi", name="Minal", id=2)) # type: ignore
messages.append(AIMessage(content="So you said you were researching ocean mamals?", name="Bot", id=3))
messages.append(HumanMessage(content="Yes, I know about whales. But what others I should learn about?", name="Minal", id=4)) # type: ignore

# Now let's say I want to delelte some no. of msgs. I can actually delete msgs by id, using this built-in RemoveMessage thing
from langchain_core.messages import RemoveMessage

# Delete all but 2 most recent messages
delete_messages = [RemoveMessage(id=m.id) for m in messages[:-2]] # type: ignore
print(delete_messages)

# if I run this with add_messages reducer, the reducer deletes the two msgs per id, as specified in delete_messages
print("\n", add_messages(messages, delete_messages)) # type: ignore