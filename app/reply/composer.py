from app.agents.shared.models import AgentResult


class ReplyComposer:
    def compose(self, result: AgentResult) -> str:
        return result.reply_draft


reply_composer = ReplyComposer()
