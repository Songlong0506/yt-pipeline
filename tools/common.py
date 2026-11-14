"""Cửa chung của các tool: `from common import …` lấy được mọi tiện ích dùng chung.

Code thật nằm trong các module xếp lớp dưới đây (module sau chỉ phụ thuộc module trước) — sửa hay thêm thì vào đúng module,
rồi thêm tên vào danh sách xuất lại ở đây nếu tool khác cần:

    core            đường dẫn repo, in thông báo, JSON, .env/proxy, băm, định dạng thời gian, chạy lệnh
    channel_config  channel.yaml, nhiều kênh, kênh đang làm việc (--channel / YTP_CHANNEL)
    voice_config    hồ sơ giọng đọc
    style_config    style làm video, giao diện (theme) của tập
    render_slots    xếp hàng máy render (mỗi lúc một tập)
    narration       lời đọc: cue, tách từ, ước lượng thời gian
    episode_status  tên trạng thái của một tập và luật chuyển trạng thái
    episode         lớp Episode, tìm tập theo tên
    media           ffmpeg/ffprobe, file WAV
    ai_cli          tìm Claude Code / Cursor CLI, chặn phiên AI tự đăng

Lưu ý: tên xuất lại ở đây là bản sao lúc import. Muốn đổi một biến của module (vd episode.EXPORT_CHANNEL_ENV) hay thay hàm
trong test thì làm trên chính module đó, không phải trên `common`.
"""
from core import (  # noqa: F401
    CHANNELS, die, EPISODES, file_url, fmt_clock, fmt_srt, info, load_env, ok, proxy_env, PROXY_KEYS,
    quantize, read_json, ROOT, run, SAMPLE_RATE, sha1, sha1_file, STATE, step, TEMPLATES, warn,
    write_json)
from channel_config import (  # noqa: F401
    CHANNEL_ENV, channel_episodes, channel_file, CHANNEL_ID_RE, channel_ids, channel_list,
    channel_root, CHANNEL_SECTIONS, channel_state, check_channel, client_secret_file, current_channel,
    DEFAULT_CHANNEL, DEFAULTS, episode_channel, ideas_dir, load_channel, secrets_dir,
    set_channel_value, use_channel)
from voice_config import (  # noqa: F401
    vieneu_python, VOICE_ENGINE_LABEL, VOICE_ENGINES, VOICE_META_KEYS, voice_problem, voice_profile,
    voice_profiles)
from episode_status import (  # noqa: F401
    APPROVED, DRAFT, EDITABLE, HAS_VIDEO, OWNER_TRANSITIONS, PUBLISHED, RENDERED, SCHEDULED, status_of, STATUSES,
    UPLOADABLE)
from style_config import (  # noqa: F401
    active_style, LEGACY_STYLE, style_for, style_name, STYLE_TEMPLATES, STYLES, styles, theme_of,
    THEMES)
from render_slots import (  # noqa: F401
    RENDER_ALIVE, RENDER_KEEP, render_progress, RENDER_SLOTS, render_tickets, take_render_slot)
from narration import (  # noqa: F401
    cue_names, CUE_RE, estimate_seconds, parse_narration, strip_marks, word_units)
from episode import (  # noqa: F401
    Episode, resolve_episode)
from media import (  # noqa: F401
    ffmpeg_bin, ffprobe_bin, media_duration, normalize_audio, read_wav, silent_wav, write_wav)
from ai_cli import (  # noqa: F401
    AGENT_ENV, claude_bin, CLAUDE_MISSING, cursor_bin, CURSOR_MISSING, refuse_if_agent)
