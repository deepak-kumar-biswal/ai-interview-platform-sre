# Placeholder orchestrator to illustrate structure
from dataclasses import dataclass

@dataclass
class AgentMessage:
    role: str
    content: str

class Orchestrator:
    def __init__(self):
        pass

    def next_question(self, role: str, level: str) -> AgentMessage:
        return AgentMessage(role="interviewer", content=f"[{role}/{level}] Describe how you would design a scalable log pipeline.")

if __name__ == "__main__":
    print(Orchestrator().next_question("SRE", "mid"))
