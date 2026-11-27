# typically, a single schema contains graph's input/output keys/channels
# Case 1: internal graph nodes might pass information that's not actually required in the input or output of the graph

# Showing the case of PrivateState <-- useful for anything that's needed as part of intermediate working logic of graph, but not relevant to the overall graph I/O

from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# class OverallState(TypedDict):
#     foo: int

# class PrivateState(TypedDict):
#     baz: int

# 1st nodes takes OverallState (specifies the schema of the node input)
# PrivateState <-- basically tells us the state we are writing out to.

# def node_1(state: OverallState)-> PrivateState:
#     print("_______Node1_______")
#     return {"baz": state["foo"]+1}

# 1st nodes takes PrivateState (specifies the schema of the node input)
# OverallState <-- basically tells us the state we are writing out to.

# def node_2(state: PrivateState)-> OverallState:
#     print("_______Node2_______")
#     return {"foo": state["baz"]+1}

# # Build Graph
# builder = StateGraph(OverallState)
# builder.add_node("node_1", node_1)
# builder.add_node("node_2", node_2)

# builder.add_edge(START,"node_1")
# builder.add_edge("node_1","node_2")
# builder.add_edge("node_2",END)

# graph = builder.compile()

# print(graph.invoke({"foo":1})) # {'foo': 3} b/c PrivateState is called internally b/w nodes

# By default, StateGraphs takes a single schema, and all nodes are expected to communicate with that schema
# Case 2: It is also possible to define explicit input/output schemas for a graph

class OverallState(TypedDict):
    question: str
    answer: str
    notes: str

# def thinking_node(state: OverallState):
#     return {"answer": "bye", "notes":"...his name is Lance"}

# def answer_node(state: OverallState):
#     return {"answer": "bye Lance"}

# Build Graph
# builder = StateGraph(OverallState)
# builder.add_node("answer_node", answer_node)
# builder.add_node("thinking_node", thinking_node)

# builder.add_edge(START,"thinking_node")
# builder.add_edge("thinking_node","answer_node")
# builder.add_edge("answer_node",END)

# graph = builder.compile()
# the output is OverallState, and it contains these intermediate values: question, answer, notes
# print(graph.invoke({"question":"hi"})) # type: ignore

# Now I can actually define input and output schemas of our graph. Think abot them as filters on OverallState 
# that specify what I want the input and what I want the output. SO user will pass in a question, and get back an answer.
# Everything else will be hidden from the user at answer time
class InputState(TypedDict):
    question: str

class OutputState(TypedDict):
    answer: str

def thinking_node(state: InputState):
    # this writes out to OverallState
    return {"answer": "bye", "notes":"...his name is Lance"}

def answer_node(state: OverallState)-> OutputState:
    return {"answer": "bye Lance"}

# Build Graph
builder = StateGraph(OverallState, input_schema=InputState, output_schema=OutputState) #applying the filters
builder.add_node("answer_node", answer_node)
builder.add_node("thinking_node", thinking_node)

builder.add_edge(START,"thinking_node")
builder.add_edge("thinking_node","answer_node")
builder.add_edge("answer_node",END)

graph = builder.compile()
# when graph finishes, it applies this output filetr to the state that is returned to user, so only "answer" is returned to the user
print(graph.invoke({"question":"hi"})) 