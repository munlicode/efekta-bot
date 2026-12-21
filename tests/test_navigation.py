import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from handlers.navigation import NavigationHandler


@pytest.mark.asyncio
async def test_navigation_prefers_next_or_overview_over_finish_skipped():
    handler = NavigationHandler()
    buttons = {
        "finish_skipped": MagicMock(count=AsyncMock(return_value=1), inner_text=AsyncMock(return_value="Finish skipped tasks"), click=AsyncMock()),
        "next": MagicMock(count=AsyncMock(return_value=1), inner_text=AsyncMock(return_value="Back to lesson overview"), click=AsyncMock()),
    }

    def locator_side_effect(selector):
        if "Finish skipped" in selector:
            btn = buttons["finish_skipped"]
        elif "end-of-activity-next-button" in selector or "Back to lesson overview" in selector:
            btn = buttons["next"]
        else:
            btn = MagicMock(count=AsyncMock(return_value=0))
        return MagicMock(first=btn, count=btn.count)

    mock_target = MagicMock()
    mock_target.url = "https://learn.better.efekta.com/lesson-player"
    mock_target.evaluate = AsyncMock(return_value=None)
    mock_target.locator.side_effect = locator_side_effect

    with patch.object(handler, "sleep_delay", new=AsyncMock()):
        assert await handler.can_handle(mock_target) is True
        result = await handler.handle(mock_target)
        assert result is True
        buttons["next"].click.assert_awaited_once()
        buttons["finish_skipped"].click.assert_not_awaited()


@pytest.mark.asyncio
async def test_navigation_closes_to_overview_instead_of_finish_skipped():
    handler = NavigationHandler()
    buttons = {}

    def locator_side_effect(selector):
        if "Finish skipped" in selector:
            btn = buttons.setdefault("finish_skipped", MagicMock(count=AsyncMock(return_value=1), inner_text=AsyncMock(return_value="Finish skipped tasks"), click=AsyncMock()))
        elif "Close lesson" in selector:
            btn = buttons.setdefault("close", MagicMock(count=AsyncMock(return_value=1), inner_text=AsyncMock(return_value="Close lesson"), click=AsyncMock()))
        else:
            btn = MagicMock(count=AsyncMock(return_value=0))
        return MagicMock(first=btn, count=btn.count)

    mock_target = MagicMock()
    mock_target.url = "https://learn.better.efekta.com/lesson-player"
    mock_target.evaluate = AsyncMock(return_value=None)
    mock_target.locator.side_effect = locator_side_effect

    with patch.object(handler, "sleep_delay", new=AsyncMock()):
        assert await handler.can_handle(mock_target) is True
        result = await handler.handle(mock_target)
        assert result is True
        buttons["close"].click.assert_awaited_once()
        buttons["finish_skipped"].click.assert_not_awaited()
