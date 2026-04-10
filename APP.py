import os
import time
import uuid
import random
from datetime import datetime
from typing import Dict, List, Optional

import streamlit as st
from openai import OpenAI

st.set_page_config(
    page_title="暖伴 - 陪伴型聊天助手",
    page_icon="💛",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .stApp {
        background: linear-gradient(180deg, #fffaf5 0%, #f6fbff 100%);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #fff4ea 0%, #eef8ff 100%);
        border-right: 1px solid rgba(251, 146, 60, 0.16);
    }
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        background: transparent;
    }
    [data-testid="stSidebar"] * {
        color: #2f2a26;
    }
    [data-testid="stSidebar"] .stCaption,
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] .st-emotion-cache-10trblm,
    [data-testid="stSidebar"] .st-emotion-cache-16idsys {
        color: #5f5a55 !important;
    }
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(255,255,255,0.72);
        color: #2f2a26;
        border: 1px solid rgba(251, 146, 60, 0.16);
        border-radius: 16px;
        min-height: 46px;
        box-shadow: 0 6px 16px rgba(0,0,0,0.04);
        transition: all 0.18s ease;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        border-color: rgba(251, 146, 60, 0.34);
        background: rgba(255, 248, 242, 0.96);
        color: #1f2937;
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #ffb36b 0%, #ff8a7a 100%);
        color: white;
        border: none;
        font-weight: 700;
        box-shadow: 0 10px 22px rgba(255, 138, 122, 0.22);
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #ffa658 0%, #ff7a69 100%);
        color: white;
    }
    [data-testid="stSidebar"] [data-baseweb="input"] > div,
    [data-testid="stSidebar"] .stTextInput input {
        background: rgba(255,255,255,0.82);
        color: #2f2a26;
        border-radius: 14px;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] .stSlider {
        color: #2f2a26;
    }
    [data-testid="stSidebar"] hr {
        border-color: rgba(47, 42, 38, 0.08);
    }
    .block-container {
        padding-top: 5.2rem !important;
        padding-bottom: 1.5rem;
        max-width: 1100px;
    }
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding-top: 1.2rem;
    }
    @media (max-width: 768px) {
        .block-container {
            padding-top: 4.4rem !important;
        }
    }
    .main-shell {
        background: rgba(255,255,255,0.94);
        border: 1px solid rgba(251, 146, 60, 0.08);
        border-radius: 24px;
        padding: 22px;
        box-shadow: 0 12px 30px rgba(0,0,0,0.05);
    }
    .hero-box {
        background: linear-gradient(135deg, #fff4ea 0%, #edf8ff 100%);
        border: 1px solid rgba(0,0,0,0.05);
        border-radius: 24px;
        padding: 28px;
        margin-bottom: 16px;
    }
    .soft-card {
        background: #fff;
        border: 1px solid rgba(0,0,0,0.06);
        border-radius: 18px;
        padding: 18px;
        height: 100%;
        box-shadow: 0 6px 18px rgba(0,0,0,0.04);
    }
    .mini-tip {
        background: #fff7ed;
        border-left: 4px solid #fb923c;
        padding: 10px 12px;
        border-radius: 10px;
        margin: 10px 0 16px 0;
    }
    .status-chip {
        display: inline-block;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 0.84rem;
        border: 1px solid rgba(0,0,0,0.08);
        background: #fafafa;
        margin-right: 8px;
    }
    .small-note {
        color: #6b7280;
        font-size: 0.92rem;
    }
    .chat-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
        margin-bottom: 6px;
    }
    .session-title {
        font-size: 1.4rem;
        font-weight: 700;
        margin: 0;
    }
    .footer-note {
        color: #6b7280;
        font-size: 0.85rem;
        margin-top: 10px;
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# -----------------------------
# 配置与默认文案
# -----------------------------
APP_NAME = "暖伴"
APP_DESC = "面向孤独人群的陪伴型大语言模型 · 演示版"
SYSTEM_PROMPT = """
你是“暖伴”，一个温柔、耐心、不过度说教的陪伴型聊天助手。
你的目标是：
1. 先理解用户情绪，再回应。
2. 用自然、温和、简洁的中文表达。
3. 优先提供陪伴、倾听、安慰和轻量建议。
4. 不进行心理治疗、医学诊断、法律判断。
5. 遇到高风险内容时，鼓励用户联系现实中的亲友或专业支持资源。
6. 尽量避免模板化，像真人聊天一样回应。
""".strip()

WELCOME_MESSAGE = "你好呀，我是暖伴。今天想聊点什么？你也可以直接告诉我此刻的心情。"
DEFAULT_MODEL = "qwen-plus"

LOCAL_RESPONSES = {
    "孤独": [
        "一个人扛着这些感受，确实会很累。你现在愿意把它说出来，这已经很不容易了。",
        "孤独感冒出来的时候，世界像一下子安静了。我先在这里陪你，不着急要求自己马上好起来。",
    ],
    "难过": [
        "听起来你真的有点难过。先别急着逼自己振作，允许自己缓一缓。",
        "谢谢你愿意把这种情绪说出来。难过不是脆弱，而是在提醒你最近真的辛苦了。",
    ],
    "压力": [
        "最近的压力好像压得你有点喘不过气。把最困扰你的那一件事告诉我，我们先只看这一件。",
        "事情堆在一起的时候，人很容易被压住。我们先慢一点，一步一步来。",
    ],
    "焦虑": [
        "焦虑常常会让人不停预想最坏的结果。我们先不看全部，只看你此刻最担心的那一点。",
        "你不用一个人扛着这些担心。我在，我们可以一点一点捋。",
    ],
    "开心": [
        "听到你有开心的事情，我也会跟着轻松起来。愿意多分享一点吗？",
        "这份开心很值得被认真记住。今天发生了什么好事呀？",
    ],
    "累": [
        "你应该已经撑了很久吧。累的时候，不一定非要继续逞强，先歇一歇也可以。",
        "辛苦了。也许你现在最需要的，不是建议，而是有人告诉你：你已经做得很好了。",
    ],
}

LOCAL_DEFAULTS = [
    "我在认真听你说。你可以慢慢讲，我会继续陪着你。",
    "谢谢你愿意把这些告诉我。你的感受很重要，也值得被温柔对待。",
    "你不用把自己表现得很坚强，在这里你可以稍微放松一点。",
    "我们先不急着下结论，你可以先把心里的话说出来。",
]

LOCAL_FOLLOWUPS = [
    "你现在最想被理解的是哪一部分？",
    "这件事是今天刚发生的吗？",
    "如果你愿意，可以再多说一点细节。",
    "现在的你，更需要安慰、陪伴，还是一点点建议？",
]

MOOD_PROMPTS = {
    "🙂 还好": "我今天状态还好，但想找个人说说话。",
    "😔 难过": "我今天有点难过，想找人聊聊。",
    "😣 压力大": "我最近压力有点大，不知道该怎么缓一缓。",
    "😞 孤独": "我有点孤独，想找个人陪我说说话。",
    "😫 很累": "我最近真的很累，感觉有点撑不住。",
    "🤍 想被安慰": "我现在不太想分析问题，只是想被安慰一下。",
}

SCENE_PROMPTS = {
    "下班回家": "我刚下班回到家，心里空空的。",
    "失眠夜晚": "现在有点晚了，我却睡不着，脑子停不下来。",
    "学习焦虑": "最近总担心自己做得不够好，有点焦虑。",
    "关系困扰": "最近和身边的人相处得不太顺，我心里很堵。",
}

# -----------------------------
# 状态管理
# -----------------------------
def make_chat_title(first_user_text: str) -> str:
    text = " ".join(first_user_text.strip().split())
    if not text:
        return "新对话"
    return text[:18] + ("..." if len(text) > 18 else "")


def create_conversation(title: str = "新对话") -> Dict:
    return {
        "id": str(uuid.uuid4()),
        "title": title,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "messages": [{"role": "assistant", "content": WELCOME_MESSAGE}],
        "summary": "",
        "mood": "未记录",
    }


def init_state() -> None:
    if "page" not in st.session_state:
        st.session_state.page = "home"
    if "feedback_records" not in st.session_state:
        st.session_state.feedback_records = []
    if "conversations" not in st.session_state:
        first = create_conversation("新的陪伴对话")
        st.session_state.conversations = {first["id"]: first}
        st.session_state.active_chat_id = first["id"]
    if "active_chat_id" not in st.session_state:
        first_id = next(iter(st.session_state.conversations.keys()))
        st.session_state.active_chat_id = first_id
    if "api_key_input" not in st.session_state:
        st.session_state.api_key_input = ""
    if "use_api" not in st.session_state:
        st.session_state.use_api = True
    if "temperature" not in st.session_state:
        st.session_state.temperature = 0.8
    if "max_tokens" not in st.session_state:
        st.session_state.max_tokens = 512
    if "selected_mood" not in st.session_state:
        st.session_state.selected_mood = "未记录"


def get_active_conversation() -> Dict:
    return st.session_state.conversations[st.session_state.active_chat_id]


def set_active_chat(chat_id: str) -> None:
    st.session_state.active_chat_id = chat_id
    st.session_state.page = "chat"


def start_new_chat() -> None:
    conv = create_conversation()
    st.session_state.conversations[conv["id"]] = conv
    st.session_state.active_chat_id = conv["id"]
    st.session_state.page = "chat"


def delete_active_chat() -> None:
    conversations = st.session_state.conversations
    active_id = st.session_state.active_chat_id
    if len(conversations) <= 1:
        conversations.clear()
        new_conv = create_conversation("新的陪伴对话")
        conversations[new_conv["id"]] = new_conv
        st.session_state.active_chat_id = new_conv["id"]
        st.session_state.page = "chat"
        return
    conversations.pop(active_id, None)
    st.session_state.active_chat_id = next(iter(conversations.keys()))
    st.session_state.page = "chat"


def reset_current_chat() -> None:
    conv = get_active_conversation()
    conv["messages"] = [{"role": "assistant", "content": "新的对话开始啦。我会继续在这里陪你。"}]
    conv["summary"] = ""
    conv["mood"] = "未记录"
    st.session_state.selected_mood = "未记录"


init_state()

# -----------------------------
# 本地回复与 API 调用
# -----------------------------
def local_companion_reply(user_text: str) -> str:
    text = user_text.strip()
    if not text:
        return "我在呀。你可以随便说点什么，比如‘今天有点累’或者‘我想找人聊聊天’。"

    matched = []
    for keyword, replies in LOCAL_RESPONSES.items():
        if keyword in text:
            matched.extend(replies)

    base = random.choice(matched) if matched else random.choice(LOCAL_DEFAULTS)
    if len(text) <= 5:
        return f"{base} {random.choice(LOCAL_FOLLOWUPS)}"
    return f"{base} {random.choice(LOCAL_FOLLOWUPS)}"


def get_api_key() -> str:
    return (st.session_state.api_key_input or os.getenv("DASHSCOPE_API_KEY") or "").strip()


def get_client() -> Optional[OpenAI]:
    api_key = get_api_key()
    if not api_key:
        return None
    return OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )


def build_messages_for_api(conversation: Dict) -> List[Dict[str, str]]:
    payload = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in conversation["messages"]:
        if msg["role"] in {"user", "assistant"}:
            payload.append({"role": msg["role"], "content": msg["content"]})
    return payload


def generate_reply(conversation: Dict) -> str:
    use_api = st.session_state.use_api
    client = get_client() if use_api else None

    if client is None:
        last_user = next((m["content"] for m in reversed(conversation["messages"]) if m["role"] == "user"), "")
        return local_companion_reply(last_user)

    completion = client.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=build_messages_for_api(conversation),
        temperature=st.session_state.temperature,
        max_tokens=st.session_state.max_tokens,
    )
    content = completion.choices[0].message.content
    if isinstance(content, list):
        return "\n".join(part.get("text", "") if isinstance(part, dict) else str(part) for part in content).strip()
    return str(content).strip()


def stream_text(text: str):
    for char in text:
        yield char
        time.sleep(0.012)


def update_conversation_meta(conversation: Dict, user_text: str) -> None:
    user_messages = [m for m in conversation["messages"] if m["role"] == "user"]
    if len(user_messages) == 1:
        conversation["title"] = make_chat_title(user_text)
    conversation["summary"] = user_text[:60]


# -----------------------------
# 侧边栏：ChatGPT 风格会话区
# -----------------------------
with st.sidebar:
    st.markdown(f"## 💛 {APP_NAME}")
    st.caption(APP_DESC)

    if st.button("➕ 新的会话", use_container_width=True, type="primary"):
        start_new_chat()
        st.rerun()

    st.markdown("### 历史会话")
    sorted_convs = list(st.session_state.conversations.values())
    sorted_convs.sort(key=lambda x: x["created_at"], reverse=True)

    for conv in sorted_convs:
        label = conv["title"] or "新对话"
        prefix = "💛 当前会话 · " if conv["id"] == st.session_state.active_chat_id else "🕘 "
        if st.button(prefix + label, key=f"chat_{conv['id']}", use_container_width=True):
            set_active_chat(conv["id"])
            st.rerun()

    st.divider()
    st.markdown("### 模型设置")
    st.checkbox("优先使用阿里百炼 API", key="use_api", help="关闭后使用本地预设回复，适合演示。")
    st.text_input(
        "DASHSCOPE_API_KEY",
        key="api_key_input",
        type="password",
        placeholder="未填写则读取环境变量",
        help="可直接粘贴 API Key，或提前在系统环境变量中配置 DASHSCOPE_API_KEY。",
    )
    st.slider("温度 Temperature", min_value=0.1, max_value=1.5, value=st.session_state.temperature, step=0.1, key="temperature")
    st.slider("最大输出 tokens", min_value=128, max_value=2048, value=st.session_state.max_tokens, step=128, key="max_tokens")

    api_ready = bool(get_api_key())
    st.caption(f"当前回复模式：{'阿里百炼 API' if st.session_state.use_api and api_ready else '本地演示回复'}")

    st.divider()
    st.markdown("### 快速操作")
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("🧹 清空当前会话", use_container_width=True):
            reset_current_chat()
            st.rerun()
    with col_s2:
        if st.button("🗑 删除当前会话", use_container_width=True):
            delete_active_chat()
            st.rerun()

    st.caption("提示：这个版本已经支持像 ChatGPT 一样的新建会话、切换会话和保留历史记录。")

active_conversation = get_active_conversation()

# -----------------------------
# 顶部导航
# -----------------------------
nav_left, nav_right = st.columns([4, 1.4])
with nav_left:
    st.markdown("### 暖伴 · 陪伴型聊天助手")
    st.markdown("<div class='small-note'>温柔倾听 · 轻量建议 · 课程演示版</div>", unsafe_allow_html=True)
with nav_right:
    n1, n2, n3 = st.columns(3)
    with n1:
        if st.button("首页", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()
    with n2:
        if st.button("聊天", use_container_width=True):
            st.session_state.page = "chat"
            st.rerun()
    with n3:
        if st.button("反馈", use_container_width=True):
            st.session_state.page = "feedback"
            st.rerun()

st.divider()

# -----------------------------
# 首页
# -----------------------------
if st.session_state.page == "home":
    st.markdown("<div class='main-shell'>", unsafe_allow_html=True)

    left, right = st.columns([1.35, 1])
    with left:
        st.markdown(
            """
            <div class="hero-box">
                <h1 style="margin-bottom:8px;">有人愿意听你说话，也是一种温暖。</h1>
                <p style="font-size:1.05rem; line-height:1.8;">
                    暖伴是一个面向孤独人群的陪伴型聊天助手。
                    当你感到孤独、疲惫、难过，或者只是想找个人说说话时，
                    它会用温和的方式陪你聊天、倾听情绪，并给出暖心回应。
                </p>
                <div>
                    <span class="status-chip">随时在线</span>
                    <span class="status-chip">保护隐私</span>
                    <span class="status-chip">边界清晰</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("💬 进入聊天", use_container_width=True, type="primary"):
                st.session_state.page = "chat"
                st.rerun()
        with c2:
            if st.button("➕ 新建会话", use_container_width=True):
                start_new_chat()
                st.rerun()
        with c3:
            if st.button("📝 去反馈", use_container_width=True):
                st.session_state.page = "feedback"
                st.rerun()

    with right:
        st.markdown("### 适用场景")
        st.markdown(
            """
            - 一个人下班回家，没人可以说话  
            - 情绪低落，但不想打扰朋友和家人  
            - 压力有点大，只想找个安全的地方说说话  
            - 想获得陪伴感，而不是复杂社交  
            """
        )
        st.info("提示：本项目聚焦陪伴与倾听，不做心理治疗或医学诊断。")

    st.subheader("核心功能")
    f1, f2, f3 = st.columns(3)
    with f1:
        st.markdown("<div class='soft-card'><h4>聊天陪伴</h4><p>支持日常聊天，陪用户说说今天发生的事。</p></div>", unsafe_allow_html=True)
    with f2:
        st.markdown("<div class='soft-card'><h4>情绪倾听</h4><p>当用户感到难过、焦虑、疲惫时，提供温和、非评判式回应。</p></div>", unsafe_allow_html=True)
    with f3:
        st.markdown("<div class='soft-card'><h4>多会话切换</h4><p>支持像 ChatGPT 一样新建会话、保留会话记录与快速切换。</p></div>", unsafe_allow_html=True)

    st.subheader("可交互体验")
    i1, i2, i3 = st.columns(3)
    with i1:
        mood = st.selectbox("你现在更接近哪种状态？", ["还好", "孤独", "难过", "压力大", "很累", "想被安慰"])
        st.session_state.selected_mood = mood
        st.caption(f"已记录：{mood}")
    with i2:
        style = st.radio("你更想要哪种回应风格？", ["温柔倾听", "轻量建议", "简短安慰"], horizontal=False)
        st.caption(f"当前偏好：{style}")
    with i3:
        st.metric("已创建会话数", len(st.session_state.conversations))
        current_msg_count = len([m for m in active_conversation['messages'] if m['role'] == 'user'])
        st.metric("当前会话提问数", current_msg_count)

    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------
# 聊天页
# -----------------------------
elif st.session_state.page == "chat":
    st.markdown("<div class='main-shell'>", unsafe_allow_html=True)

    header_left, header_right = st.columns([3, 1.2])
    with header_left:
        st.markdown(
            f"""
            <div class='chat-header'>
                <div>
                    <div class='session-title'>{active_conversation['title']}</div>
                    <div class='small-note'>创建于 {active_conversation['created_at']} · 当前心情：{active_conversation.get('mood', '未记录')}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with header_right:
        if st.button("➕ 新的会话", use_container_width=True):
            start_new_chat()
            st.rerun()

    st.markdown("<div class='mini-tip'>你可以直接说‘我今天有点孤独’，也可以点下面的快捷情绪按钮开始对话。</div>", unsafe_allow_html=True)

    st.markdown("#### 快速开始")
    prompt_cols = st.columns(3)
    for idx, (label, prompt) in enumerate(MOOD_PROMPTS.items()):
        with prompt_cols[idx % 3]:
            if st.button(label, key=f"mood_{label}", use_container_width=True):
                st.session_state.prefill_prompt = prompt
                if "孤独" in prompt:
                    active_conversation["mood"] = "孤独"
                elif "难过" in prompt:
                    active_conversation["mood"] = "难过"
                elif "压力" in prompt:
                    active_conversation["mood"] = "压力大"
                elif "累" in prompt:
                    active_conversation["mood"] = "很累"
                else:
                    active_conversation["mood"] = "还好"
                st.rerun()

    with st.expander("更多场景引导", expanded=False):
        scene_cols = st.columns(2)
        for idx, (label, prompt) in enumerate(SCENE_PROMPTS.items()):
            with scene_cols[idx % 2]:
                if st.button(f"场景：{label}", key=f"scene_{label}", use_container_width=True):
                    st.session_state.prefill_prompt = prompt
                    st.rerun()

    for msg in active_conversation["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if active_conversation.get("summary"):
        st.caption(f"最近话题：{active_conversation['summary']}")

    prefill = st.session_state.pop("prefill_prompt", "")
    user_input = st.chat_input("把你想说的话发给暖伴……")
    if prefill and not user_input:
        user_input = prefill

    if user_input:
        active_conversation["messages"].append({"role": "user", "content": user_input})
        update_conversation_meta(active_conversation, user_input)

        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            thinking_box = st.empty()
            thinking_box.markdown("_暖伴正在认真组织回复……_")
            try:
                reply = generate_reply(active_conversation)
            except Exception as e:
                reply = f"我刚刚有点走神了，不过我还在。当前 API 调用失败，已回退到演示模式。\n\n错误信息：{e}\n\n" + local_companion_reply(user_input)
            thinking_box.empty()
            full_text = st.write_stream(stream_text(reply))

        active_conversation["messages"].append({"role": "assistant", "content": full_text or reply})
        st.rerun()

    action1, action2, action3 = st.columns(3)
    with action1:
        if st.button("🧹 清空当前会话", use_container_width=True):
            reset_current_chat()
            st.rerun()
    with action2:
        if st.button("📝 去填写反馈", use_container_width=True):
            st.session_state.page = "feedback"
            st.rerun()
    with action3:
        if st.button("🏠 返回首页", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()

    st.markdown("<div class='footer-note'>温馨提示：如果你正面临持续且强烈的心理痛苦，请优先联系家人、朋友或专业心理支持渠道。</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------
# 反馈页
# -----------------------------
elif st.session_state.page == "feedback":
    st.markdown("<div class='main-shell'>", unsafe_allow_html=True)
    st.subheader("📝 用户反馈")
    st.write("欢迎留下你的建议，帮助我们把暖伴做得更温暖、更好用。")

    with st.form("feedback_form"):
        nickname = st.text_input("你的称呼", placeholder="例如：小林")
        score = st.slider("本次体验评分", min_value=1, max_value=5, value=4)
        category = st.selectbox("你最喜欢的部分", ["欢迎氛围", "聊天体验", "会话设计", "页面设计", "其他"])
        suggestion = st.text_area("你的建议", placeholder="例如：希望增加更多回复风格，或者让首页更有温度……")
        submitted = st.form_submit_button("提交反馈")

    if submitted:
        record = {
            "nickname": nickname or "匿名用户",
            "score": score,
            "category": category,
            "suggestion": suggestion.strip() or "（未填写具体建议）",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        st.session_state.feedback_records.append(record)
        st.success("反馈提交成功，感谢你的建议！")

    st.write("")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("累计反馈", len(st.session_state.feedback_records))
    with c2:
        avg = 0.0
        if st.session_state.feedback_records:
            avg = sum(item["score"] for item in st.session_state.feedback_records) / len(st.session_state.feedback_records)
        st.metric("平均评分", f"{avg:.1f}")
    with c3:
        st.metric("当前会话数", len(st.session_state.conversations))

    if st.session_state.feedback_records:
        st.markdown("### 最近收到的反馈（演示用，本地保存）")
        for item in reversed(st.session_state.feedback_records[-5:]):
            st.markdown(
                f"""
                <div class="soft-card">
                    <b>{item['nickname']}</b> · 评分：{item['score']} / 5 · 类型：{item['category']}<br/>
                    <span class="small-note">{item['time']}</span>
                    <p style="margin-top:10px;">{item['suggestion']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.write("")

    back1, back2 = st.columns(2)
    with back1:
        if st.button("返回首页", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()
    with back2:
        if st.button("回到聊天", use_container_width=True):
            st.session_state.page = "chat"
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
