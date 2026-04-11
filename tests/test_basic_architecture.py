"""本文件用于提供项目最基础的架构测试。

本文件的作用是验证新项目最关键的目录、核心文件和主链骨架是否存在，
用于在项目初期快速发现结构缺失问题，为后续功能开发提供最小回归保障。
"""

from pathlib import Path


# 计算项目根目录，供所有测试统一复用。
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_project_governance_files_exist():
    """验证项目治理目录下的关键文件是否已经建立。"""
    required_files = [
        PROJECT_ROOT / "docs" / "project_governance" / "overall_management" / "project_charter.md",
        PROJECT_ROOT / "docs" / "project_governance" / "overall_management" / "target_architecture_blueprint.md",
        PROJECT_ROOT / "docs" / "project_governance" / "phase_documents" / "migration_roadmap.md",
        PROJECT_ROOT / "project_ops" / "assistant_rules" / "00_mandatory_rules.md",
    ]

    for path in required_files:
        assert path.exists(), f"缺少关键治理文件: {path}"


def test_core_application_files_exist():
    """验证应用主链中的关键入口文件是否存在。"""
    required_files = [
        PROJECT_ROOT / "app" / "main.py",
        PROJECT_ROOT / "app" / "api" / "routes" / "chat.py",
        PROJECT_ROOT / "app" / "orchestration" / "runtime" / "chat_runtime.py",
        PROJECT_ROOT / "app" / "orchestration" / "graph" / "runner.py",
        PROJECT_ROOT / "app" / "reply" / "composer.py",
    ]

    for path in required_files:
        assert path.exists(), f"缺少应用主链文件: {path}"


def test_agent_directories_exist():
    """验证主 Agent 和基础 SubAgent 目录是否已经建立。"""
    required_dirs = [
        PROJECT_ROOT / "app" / "agents" / "main_agent",
        PROJECT_ROOT / "app" / "agents" / "knowledge_agent",
        PROJECT_ROOT / "app" / "agents" / "query_agent",
        PROJECT_ROOT / "app" / "agents" / "booking_agent",
        PROJECT_ROOT / "app" / "agents" / "planning_agent",
    ]

    for path in required_dirs:
        assert path.exists(), f"缺少 Agent 目录: {path}"


def test_project_ops_directories_exist():
    """验证 AI 协作治理目录是否完整存在。"""
    required_dirs = [
        PROJECT_ROOT / "project_ops" / "assistant_rules",
        PROJECT_ROOT / "project_ops" / "ai_worklogs",
        PROJECT_ROOT / "project_ops" / "test_reports",
        PROJECT_ROOT / "tests",
    ]

    for path in required_dirs:
        assert path.exists(), f"缺少协作治理目录: {path}"
