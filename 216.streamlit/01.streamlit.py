import os
from dotenv import load_dotenv
import streamlit as st
from google import genai
from google.genai import types

# 환경 변수 및 기본 API 키 로드
load_dotenv()
DEFAULT_API_KEY = os.getenv("GOOGLE_API_KEY", "")

# 페이지 설정
st.set_page_config(page_title="Gemini Chat (Streamlit)", page_icon="💬")

# 사이드바 설정
st.sidebar.title("⚙️ 설정")
api_key = st.sidebar.text_input("GOOGLE_API_KEY", value=DEFAULT_API_KEY, type="password")
temperature = st.sidebar.slider("Temperature", 0.0, 1.0, 0.7, 0.05)
thinking_off = st.sidebar.checkbox("Disable Thinking (budget=0)", value=True)

# 대화 초기화 버튼
if st.sidebar.button("💥 Reset Conversation"):
    st.session_state.pop("history", None)
    st.session_state.pop("system_instruction", None)
    st.rerun()

# 시스템 지시어 설정
sys_default = (
    "너는 사용자를 도와주는 상담사야. 공감적으로 답하고, "
    "불명확하면 짧게 되물어봐. 필요하면 단계별로 안내해줘."
)
system_instruction = st.sidebar.text_area(
    "System Instruction",
    value=st.session_state.get("system_instruction", sys_default),
    height=120
)
st.session_state["system_instruction"] = system_instruction

# API 키 체크
if not api_key:
    st.warning("좌측 사이드바에 GOOGLE_API_KEY를 입력하세요.")
    st.stop()

# Gemini 클라이언트 생성
client = genai.Client(api_key=api_key)

# 대화 히스토리 초기화
if "history" not in st.session_state:
    st.session_state.history: list[types.Content] = []

# 이전 메시지 출력
st.title("💬 Gemini Chat (Streamlit)")
for msg in st.session_state.history:
    role = "assistant" if msg.role == "model" else "user"
    text = "".join(p.text for p in msg.parts if getattr(p, "text", None))
    with st.chat_message(role):
        st.markdown(text)

# 입력창
user_input = st.chat_input("메시지를 입력하세요… (exit / reset 지원)")
if user_input:
    cmd = user_input.strip().lower()

    # 명령 처리
    if cmd == "exit":
        st.info("세션을 종료하려면 페이지를 닫으세요.")
    elif cmd == "reset":
        st.session_state.history = []
        st.rerun()
    else:
        # 사용자 메시지 기록
        st.session_state.history.append(
            types.Content(role="user", parts=[types.Part(text=user_input)])
        )
        with st.chat_message("user"):
            st.markdown(user_input)

        # 모델 설정
        cfg = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
        )
        if thinking_off:
            cfg.thinking_config = types.ThinkingConfig(thinking_budget=0)

        # Gemini 응답 출력
        with st.chat_message("assistant"):
            with st.spinner("생각중…"):
                response = client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=st.session_state.history,
                    config=cfg,
                )
                assistant_text = response.text or "(빈 응답)"
                st.markdown(assistant_text)

        # 응답 기록
        st.session_state.history.append(
            types.Content(role="model", parts=[types.Part(text=assistant_text)])
        )