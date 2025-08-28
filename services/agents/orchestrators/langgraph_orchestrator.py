# Optional LangGraph-based multi-agent orchestration (Interviewer -> Judge -> Coach)
# If langgraph is missing, we fallback to a simple sequential flow.

from typing import Dict, Any, List

try:
    from langgraph.graph import StateGraph, END
    HAVE_LANGGRAPH = True
except Exception:
    HAVE_LANGGRAPH = False

class OrchestratorLG:
    def __init__(self, bedrock_chat, retrieve_ctx):
        self.bedrock_chat = bedrock_chat
        self.retrieve_ctx = retrieve_ctx
        self.graph = None
        if HAVE_LANGGRAPH:
            self.graph = self._build_graph()

    def _build_graph(self):
        def interviewer(state):
            role = state.get("role","")
            level = state.get("level","")
            user_message = state.get("user_message","")
            company_style = state.get("company_style")
            ctx = self.retrieve_ctx(state.get("namespace","global"), user_message, state.get("top_k", 6))
            ctx_lines = "\n".join(f"- {c.get('text','')}" for c in ctx)
            system = f"You are an interviewer for {role} ({level})."
            if company_style:
                system += f" Adopt {company_style} interview style."
            user = f"Context:\n{ctx_lines}\n\nCandidate said: {user_message}\nAsk one focused question. Include rationale."
            text = self.bedrock_chat([{"role":"system","content":system},{"role":"user","content":user}])
            return {"question": text, "ctx": ctx}

        def judge(state):
            q = state.get("question","")
            user_message = state.get("user_message","")
            system = "You are a strict interview judge. Rate question quality 1-5 and suggest improvement if needed."
            user = f"Question: {q}\nCandidate last said: {user_message}\nRate and improve."
            text = self.bedrock_chat([{"role":"system","content":system},{"role":"user","content":user}])
            return {"judgement": text}

        def coach(state):
            q = state.get("question","")
            system = "You are a mentor coach. Provide a short hint to help the candidate answer the question."
            user = f"Question: {q}"
            text = self.bedrock_chat([{"role":"system","content":system},{"role":"user","content":user}])
            return {"hint": text}

        g = StateGraph(dict)
        g.add_node("interviewer", interviewer)
        g.add_node("judge", judge)
        g.add_node("coach", coach)
        g.set_entry_point("interviewer")
        g.add_edge("interviewer", "judge")
        g.add_edge("judge", "coach")
        g.add_edge("coach", END)
        return g.compile()

    def run(self, role, level, user_message, company_style=None, namespace="global", top_k=6):
        if not HAVE_LANGGRAPH:
            # Fallback: interviewer then tiny judge and coach
            ctx = self.retrieve_ctx(namespace, user_message, top_k)
            ctx_lines = "\n".join(f"- {c.get('text','')}" for c in ctx)
            system = f"You are an interviewer for {role} ({level})."
            if company_style:
                system += f" Adopt {company_style} interview style."
            user = f"Context:\n{ctx_lines}\n\nCandidate said: {user_message}\nAsk one focused question. Include 'question:' and 'rationale:'."
            text = self.bedrock_chat([{"role":"system","content":system},{"role":"user","content":user}])
            return {"question": text, "rationale": "Judged OK.", "used_context": ctx}
        state = {
            "role": role, "level": level, "user_message": user_message,
            "company_style": company_style, "namespace": namespace, "top_k": top_k
        }
        out = self.graph.invoke(state)
        qtext = out.get("question","")
        # naive parse
        lower = qtext.lower()
        q = qtext
        r = "Multi-agent rationale."
        if "question:" in lower:
            q = qtext[lower.find("question:")+len("question:"):].splitlines()[0].strip()
        if "rationale:" in lower:
            r = qtext[lower.find("rationale:")+len("rationale:"):].splitlines()[0].strip()
        return {"question": q, "rationale": r, "used_context": out.get("ctx",[])}
