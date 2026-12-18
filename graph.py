from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agents import decision_agent, message_agent, sender_agent, url_agent
from tools import extract_urls


class State(TypedDict, total=False):
    text: str
    sender: str
    lang: str
    explain: bool
    message_result: dict
    url_result: dict
    sender_result: dict
    final: dict


def choose_agents(state):
    agents = ["message", "sender"]
    if len(extract_urls(state["text"])) > 0:
        agents.append("url")
    return agents


def build_graph():
    graph = StateGraph(State)
    graph.add_node("message", message_agent)
    graph.add_node("url", url_agent)
    graph.add_node("sender", sender_agent)
    graph.add_node("decision", decision_agent)

    graph.add_conditional_edges(START, choose_agents, ["message", "url", "sender"])
    graph.add_edge("message", "decision")
    graph.add_edge("url", "decision")
    graph.add_edge("sender", "decision")
    graph.add_edge("decision", END)
    return graph.compile()


GRAPH = build_graph()


def analyze(text, sender="", lang="ar", explain=True):
    return GRAPH.invoke({"text": text, "sender": sender, "lang": lang, "explain": explain})
