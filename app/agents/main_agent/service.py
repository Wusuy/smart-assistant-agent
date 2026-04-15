"""本文件用于实现主 Agent 的任务决策与结果收口逻辑。

本文件的作用是让 Main Agent 成为唯一任务中枢：
通过 LLM 进行结构化路由决策，并把领域结果统一交回主链。
"""

import json
from pathlib import Path

from pydantic import ValidationError

from app.agents.shared.models import AgentDecision, AgentRequest, AgentResult
from app.capabilities.llm import llm_client


class MainAgentService:
    """主 Agent 服务，负责全局决策与结果汇总。"""

    def _load_main_prompt(self) -> str:
        prompt_path = Path(__file__).resolve().parents[2] / "capabilities" / "llm" / "prompts" / "main_agent_prompt.md"
        return prompt_path.read_text(encoding="utf-8")

    @staticmethod
    def _build_user_prompt(request: AgentRequest) -> str:
        payload = {
            "session_id": request.session_id,
            "user_id": request.user_id,
            "user_message": request.user_message,
            "state": request.state,
            "history": request.history,
        }
        return (
            "请基于以下上下文输出路由决策 JSON，不要输出解释文字。\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )

    def decide(self, request: AgentRequest) -> AgentDecision:
        try:
            llm_output = llm_client.invoke_json(
                system_prompt=self._load_main_prompt(),
                user_prompt=self._build_user_prompt(request),
            )
            print(f"Main Agent LLM raw output: {llm_output}")
            return AgentDecision.model_validate(llm_output)
        except (ValidationError, ValueError, OSError) as exc:
            raise RuntimeError("ROUTE_DECISION_ERROR") from exc
        except Exception as exc:
            # 捕获其他所有异常，如 httpx 相关异常
            print(f"Main Agent decision failed: {repr(exc)}")
            raise RuntimeError("ROUTE_DECISION_ERROR") from exc

    def _load_self_handle_prompt(self) -> str:
        """加载 Main Agent 自处理的系统提示词。"""
        prompt_path = Path(__file__).resolve().parents[2] / "capabilities" / "llm" / "prompts" / "main_agent_self_handle_prompt.md"
        return prompt_path.read_text(encoding="utf-8")

    def handle(self, request: AgentRequest, decision: AgentDecision) -> AgentResult:
        """处理 Main Agent 自己处理的请求。"""
        try:
            # 加载自处理的系统提示词
            system_prompt = self._load_self_handle_prompt()
            # 为自处理场景构建用户提示词
            user_prompt = f"请基于以下用户消息生成合适的回复：\n\n{request.user_message}"
            
            # 调用 LLM 生成自然语言回答
            reply = llm_client.invoke(
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
        except (ValidationError, ValueError, OSError) as exc:
            # 处理验证错误、值错误和操作系统相关错误
            print("main self handle validation/os error:", repr(exc))
            reply = "抱歉，我在处理您的请求时遇到了一些问题，请稍后再试。"
        except Exception as exc:
            # 捕获其他所有异常，如 httpx 相关异常
            print("main self handle unexpected error:", repr(exc))
            reply = "我是旅游助手，有什么可以帮助你的吗？"
        
        return AgentResult(
            agent_name="main",
            task_type=decision.task_type,
            task_stage=decision.task_stage,
            reply_draft=reply,
            facts={}
        )

    def finalize(self, request: AgentRequest, result: AgentResult) -> AgentResult:
        """主链最终阶段直接回传结构化结果，交由 Reply Composer 统一装配。"""
        return result


main_agent_service = MainAgentService()