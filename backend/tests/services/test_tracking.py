from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestTrackAgentExecution:
    @pytest.mark.asyncio
    async def test_successful_execution(self):
        mock_agent = AsyncMock()
        mock_agent.execute = AsyncMock(
            return_value=MagicMock(
                success=True,
                data={"text": "hello"},
                text=None,
                confidence=0.95,
                model="test-model",
                provider="test",
                tokens_input=100,
                tokens_output=50,
                latency_ms=200,
                finish_reason="stop",
            )
        )

        mock_uow = MagicMock()

        with patch("app.ai.utils.tracking.AgentRegistry.get", return_value=mock_agent):
            from app.ai.utils.tracking import track_agent_execution

            result = await track_agent_execution(
                uow=mock_uow,
                agent_name="test_agent",
                user_id="user-1",
                extra_param="value",
            )

        assert result["success"] is True
        assert result["data"] == {"text": "hello"}
        assert result["provider"] == "test"
        assert result["latency_ms"] == 200
        mock_agent.execute.assert_called_once_with(user_id="user-1", extra_param="value")

    @pytest.mark.asyncio
    async def test_agent_not_found(self):
        mock_uow = MagicMock()

        with patch("app.ai.utils.tracking.AgentRegistry.get", return_value=None):
            from app.ai.utils.tracking import track_agent_execution

            with pytest.raises(ValueError, match="Agent 'nonexistent' not found"):
                await track_agent_execution(
                    uow=mock_uow,
                    agent_name="nonexistent",
                    user_id="user-1",
                )

    @pytest.mark.asyncio
    async def test_failed_execution(self):
        mock_agent = AsyncMock()
        mock_agent.execute = AsyncMock(
            return_value=MagicMock(
                success=False,
                data=None,
                text="Error occurred",
                confidence=0.0,
                model="test-model",
                provider="test",
                tokens_input=50,
                tokens_output=10,
                latency_ms=100,
                finish_reason="error",
            )
        )

        mock_uow = MagicMock()

        with patch("app.ai.utils.tracking.AgentRegistry.get", return_value=mock_agent):
            from app.ai.utils.tracking import track_agent_execution

            result = await track_agent_execution(
                uow=mock_uow,
                agent_name="test_agent",
                user_id="user-1",
            )

        assert result["success"] is False
        assert result["data"] == {"text": "Error occurred"}
        assert result["finish_reason"] == "error"
