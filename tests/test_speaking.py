import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from handlers.speaking import SpeakingHandler

@pytest.mark.asyncio
async def test_speaking_can_handle_when_advance_btn_present():
    handler = SpeakingHandler()
    mock_target = MagicMock()
    advance_loc = MagicMock()
    advance_loc.count = AsyncMock(return_value=1)
    
    mock_target.locator.return_value.first = advance_loc
    assert await handler.can_handle(mock_target) is False

@pytest.mark.asyncio
async def test_speaking_can_handle_when_recorder_present():
    handler = SpeakingHandler()
    mock_target = MagicMock()
    
    # 1. advance_btn count = 0
    # 2. clickable_options count = 0
    # 3. recorder_button count = 1
    def locator_side_effect(selector):
        loc = MagicMock()
        if "next-task-button" in selector or "main-next" in selector:
            loc.first.count = AsyncMock(return_value=0)
        elif "option-button" in selector or "radio" in selector:
            loc.count = AsyncMock(return_value=0)
        elif "audio-record-or-play" in selector or "audio-recorder-btn" in selector:
            loc.first.count = AsyncMock(return_value=1)
        else:
            loc.count = AsyncMock(return_value=0)
            loc.first.count = AsyncMock(return_value=0)
        return loc

    mock_target.locator.side_effect = locator_side_effect
    assert await handler.can_handle(mock_target) is True

@pytest.mark.asyncio
async def test_speaking_skips_immediately_when_evaluated_incorrect():
    handler = SpeakingHandler()
    mock_target = MagicMock()
    
    # Evaluate returns empty dom_incorrect and empty task_sig
    mock_target.evaluate = AsyncMock(return_value="")
    mock_target.page = MagicMock()
    mock_target.page.context = None

    rec_btn = MagicMock()
    rec_btn.count = AsyncMock(return_value=1)
    rec_btn.get_attribute = AsyncMock(side_effect=lambda attr: "Not quite right, please try again!" if attr == "aria-label" else "audio-recorder-btn no-pointer")
    rec_btn.locator.return_value.count = AsyncMock(return_value=0)

    skip_btn = MagicMock()
    skip_btn.count = AsyncMock(return_value=1)
    skip_btn.click = AsyncMock()

    def locator_side_effect(selector):
        loc = MagicMock()
        if "audio-record-or-play" in selector or "audio-recorder-btn" in selector:
            return MagicMock(first=rec_btn)
        elif "skip" in selector or "SKIP" in selector:
            return MagicMock(first=skip_btn)
        elif "ef-multiple-choice-speech-task:visible" in selector:
            loc.count = AsyncMock(return_value=0)
            return loc
        elif "ef-svg-replay" in selector:
            loc.count = AsyncMock(return_value=1)
            return loc
        else:
            loc.count = AsyncMock(return_value=0)
            loc.first = MagicMock(count=AsyncMock(return_value=0))
            return loc

    mock_target.locator.side_effect = locator_side_effect

    with patch.object(handler, "sleep_delay", new=AsyncMock()):
        result = await handler.handle(mock_target)
        assert result is True
        skip_btn.click.assert_awaited_once()

@pytest.mark.asyncio
async def test_speaking_records_and_stops_on_ready_state():
    handler = SpeakingHandler()
    mock_target = MagicMock()
    mock_target.evaluate = AsyncMock(return_value="")
    mock_target.page = MagicMock()
    mock_target.page.context = None

    rec_btn = MagicMock()
    rec_btn.count = AsyncMock(return_value=1)
    rec_btn.get_attribute = AsyncMock(side_effect=lambda attr: "Click to record your answer" if attr == "aria-label" else "audio-recorder-btn")
    rec_btn.click = AsyncMock()
    rec_btn.locator.return_value.count = AsyncMock(return_value=0)

    skip_btn = MagicMock()
    skip_btn.count = AsyncMock(return_value=1)

    def locator_side_effect(selector):
        loc = MagicMock()
        if "audio-record-or-play" in selector or "audio-recorder-btn" in selector:
            return MagicMock(first=rec_btn)
        elif "skip" in selector or "SKIP" in selector:
            return MagicMock(first=skip_btn)
        elif "ef-multiple-choice-speech-task:visible" in selector:
            loc.count = AsyncMock(return_value=0)
            return loc
        elif "ef-svg-replay" in selector:
            loc.count = AsyncMock(return_value=0)
            return loc
        else:
            loc.count = AsyncMock(return_value=0)
            loc.first = MagicMock(count=AsyncMock(return_value=0))
            return loc

    mock_target.locator.side_effect = locator_side_effect

    with patch.object(handler, "_speak_phrase_aloud") as mock_speak, \
         patch.object(handler, "_wait_for_evaluation", new=AsyncMock()) as mock_wait:
        result = await handler.handle(mock_target)
        assert result is True
        rec_btn.click.assert_awaited()
        mock_speak.assert_called_once()
        mock_wait.assert_awaited_once()


def _make_speaking_target(task_sig: str):
    mock_target = MagicMock()
    mock_target.page = MagicMock()
    mock_target.page.context = None

    async def evaluate_side_effect(script):
        if "taskResponseAssessed" in script or "optionid" in script:
            return {}
        if "Task" in script and "innerText" in script and "matchHeader" not in script:
            return task_sig
        return ""

    mock_target.evaluate = AsyncMock(side_effect=evaluate_side_effect)

    rec_btn = MagicMock()
    rec_btn.count = AsyncMock(return_value=1)
    rec_btn.get_attribute = AsyncMock(return_value="Click to record your answer")
    rec_btn.click = AsyncMock()
    rec_btn.locator.return_value.count = AsyncMock(return_value=0)

    skip_btn = MagicMock()
    skip_btn.count = AsyncMock(return_value=1)
    skip_btn.click = AsyncMock()

    def locator_side_effect(selector):
        loc = MagicMock()
        if "audio-record-or-play" in selector or "audio-recorder-btn" in selector:
            return MagicMock(first=rec_btn)
        elif "skip" in selector or "SKIP" in selector:
            return MagicMock(first=skip_btn)
        else:
            loc.count = AsyncMock(return_value=0)
            loc.first = MagicMock(count=AsyncMock(return_value=0))
            return loc

    mock_target.locator.side_effect = locator_side_effect
    return mock_target, rec_btn, skip_btn


@pytest.mark.asyncio
@pytest.mark.parametrize("task_sig", ["Task3of3", "3/3"])
async def test_speaking_skips_last_task_when_not_alone(task_sig):
    handler = SpeakingHandler()
    mock_target, rec_btn, skip_btn = _make_speaking_target(task_sig)

    with patch.object(handler, "sleep_delay", new=AsyncMock()), \
         patch.object(handler, "_speak_phrase_aloud") as mock_speak:
        result = await handler.handle(mock_target)
        assert result is True
        skip_btn.click.assert_awaited_once()
        rec_btn.click.assert_not_awaited()
        mock_speak.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("task_sig", ["Task1of1", "1/1", "Task2of2", "2/2", "Task2of3", "2/3"])
async def test_speaking_does_not_skip_when_alone_or_not_last(task_sig):
    handler = SpeakingHandler()
    mock_target, rec_btn, skip_btn = _make_speaking_target(task_sig)

    with patch.object(handler, "_speak_phrase_aloud") as mock_speak, \
         patch.object(handler, "_wait_for_evaluation", new=AsyncMock()):
        result = await handler.handle(mock_target)
        assert result is True
        skip_btn.click.assert_not_awaited()
        rec_btn.click.assert_awaited()
        mock_speak.assert_called_once()


@pytest.mark.asyncio
async def test_mc_speech_listens_once_and_speaks_wrong_answer_4_times():
    handler = SpeakingHandler()
    mock_target, rec_btn, skip_btn = _make_speaking_target("Task1of3")

    media_loc = MagicMock()
    media_loc.count = AsyncMock(return_value=1)
    # First call: ended=False, second call (after play): ended=True
    media_loc.evaluate = AsyncMock(side_effect=[False, None, True])

    base_side_effect = mock_target.locator.side_effect

    def mc_locator_side_effect(selector):
        if selector == "ef-multiple-choice-speech-task:visible":
            loc = MagicMock()
            loc.count = AsyncMock(return_value=1)
            return loc
        if selector == "video, audio":
            return MagicMock(first=media_loc)
        return base_side_effect(selector)

    mock_target.locator.side_effect = mc_locator_side_effect

    with patch.object(handler, "_speak_phrase_aloud") as mock_speak, \
         patch.object(handler, "_wait_for_evaluation", new=AsyncMock()), \
         patch.object(handler, "sleep_delay", new=AsyncMock()):
        for _ in range(6):
            result = await handler.handle(mock_target)
            assert result is True
            skip_btn.click.assert_not_awaited()

        assert mock_speak.call_count == 6
        for call in mock_speak.call_args_list:
            assert call.args[0] == "wrong answer"
        # Media evaluated only during the first attempt (ended check, play, ended check)
        assert media_loc.evaluate.await_count == 3


def test_windows_generate_wav_uses_tempdir_and_powershell(tmp_path):
    handler = SpeakingHandler()
    wav_file = tmp_path / "efekta_speech_123.wav"

    def fake_run(cmd, check, timeout):
        wav_file.write_bytes(b"RIFFfake")

    with patch("handlers.speaking.sys.platform", "win32"), \
         patch("handlers.speaking.os.getpid", return_value=123), \
         patch("handlers.speaking.tempfile.gettempdir", return_value=str(tmp_path)), \
         patch("handlers.speaking.shutil.which", side_effect=lambda name: "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" if name == "powershell" else None), \
         patch("handlers.speaking.subprocess.run", side_effect=fake_run) as mock_run:
        b64 = handler._generate_wav("It's a test")
        assert b64 != ""
        cmd = mock_run.call_args.args[0]
        assert cmd[0].endswith("powershell.exe")
        assert "System.Speech.Synthesis.SpeechSynthesizer" in cmd[3]
        assert "It''s a test" in cmd[3]
        assert str(wav_file) in cmd[3]


def test_windows_speak_phrase_aloud_uses_powershell():
    handler = SpeakingHandler()
    mock_proc = MagicMock()

    with patch("handlers.speaking.sys.platform", "win32"), \
         patch("handlers.speaking.shutil.which", side_effect=lambda name: "powershell.exe" if name == "powershell" else None), \
         patch("handlers.speaking.subprocess.Popen", return_value=mock_proc) as mock_popen:
        handler._speak_phrase_aloud("wrong answer")
        mock_popen.assert_called_once()
        cmd = mock_popen.call_args.args[0]
        assert cmd[0] == "powershell.exe"
        assert "$s.Speak('wrong answer')" in cmd[3]
        mock_proc.wait.assert_called_once_with(timeout=6.0)
