# Hugging Face의 GPU 관리 도구
import spaces
# import gradio as gr : 채팅 화면을 만들어 주는 도구
import gradio as gr

# @spaces.GPU : 바로 아래 함수에 "이건 GPU 함수야"라는 이름표를 붙인다.
# @~ : 데코레이터
@spaces.GPU
# def dummy(): pass : 아무것도 안 하는 함수. pass는 "할 일 없음" 이라는 뜻
def dummy():
    pass

# def respond(message, history) : 함수를 만든다. 사용자가 메시지를 보낼 때마다 이 함수가 실행됨.
# history : 지금까지의 대화 기록.
# message : 사용자가 방금 입력한 말

# === 질문 ===
#ASRS 질문 6개를 담은 리스트 (순서 있는 목록)
QUESTIONS = [
    "어려운 부분을 끝낸 뒤, 일의 마무리 세부 작업을 끝내지 못해 곤란했던 적이 얼마나 자주 있나요?", 
    "체계적으로 정리해야 하는 일을 할 때, 순서대로 정리하기 어려웠던 적이 얼마나 자주 있나요?",
    "약속이나 해야 할 일을 잊어버려 곤란했던 적이 얼마나 자주 있나요?",
    "깊이 생각해야 하는 일이 있을 때, 시작을 피하거나 미룬 적이 얼마나 자주 있나요?",
    "오래 앉아 있을 때, 손발을 꼼지락거리거나 몸을 비튼 적이 얼마나 자주 있나요?",
    "마치 모터가 달린 것처럼 지나치게 활동적이거나 무언가를 해야만 할 것 같았던 적이 얼마나 자주 있나요?",
]

# 답변 선택지 안내 문구
OPTIONS = "0: 전혀없음 / 1: 드물게 / 2: 가끔 / 3: 자주 / 4: 매우 자주\n숫자로 답해 주세요."

# Gradio 6에서 포장된 메시지 내용을 글자로 꺼내는 함수
def get_text(content):
    # 리스트로 포장돼 있으면 안의 "text"만 꺼내서 합친다.
    # isinstance(content, list) : "이게 리스트야?"라고 물어본다. 맞으면 True
    if isinstance(content, list):
        # c.get("text", "") : 포장 안에서 "text" 값을 꺼내. 없으면 빈 글자 ""를 줘서 에러를 막아.
        # "".join(...) : 꺼낸 글자들을 하나로 이어 붙인다.
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    # 이미 글자면 그대로 돌려준다.
    return content

VALID = ["0", "1", "2", "3", "4"]
THRESHOLDS = [2, 2, 2, 3, 3, 3]
CRISIS_WORDS = ["죽고 싶", "자살", "자해", "살기 싫", "사라지고 싶"]
CRISIS_MSG = (
    "많이 힘드신 것 같아요. 설문은 잠시 멈출게요.\n\n"
    "지금 바로 이야기 나눌 수 있는 곳이 있어요:\n"
    "📞 자살예방상담전화 109 (24시간)\n"
    "📞 정신건강위기상담 1577-0199\n"
    "위급하면 119 또는 112에 연락해 주세요."
)

# i번째 질문 문구를 만들어 주는 함수
def ask(i):
    return f"[{i + 1}/6] 최근 6개월 동안,\n{QUESTIONS[i]}\n\n{OPTIONS}"

def respond(message, history):
    msg = message.strip()

    # 1. 위기 표현이 있으면 설문보다 안전이 먼저
    if any(w in msg for w in CRISIS_WORDS):
        return CRISIS_MSG

    # 2. 첫 메시지면 인사 + 1번 질문
    if len(history) == 0:
        return "안녕하세요! 성인 ADHD 자가 선별검사(WHO ASRS v1.1)를 시작할게요.\n\n" + ask(0)


    # 3. 지금까지 받은 답 중 '올바른 숫자'만 모은다 (첫 메시지는 제외)
    past = [get_text(m["content"]).strip() for m in history if m["role"] == "user"][1:]
    answers = [int(a) for a in past if a in VALID]

    # 4. 이미 끝난 설문이면
    if len(answers) >= 6:
        return "설문이 이미 끝났어요. 다시 하려면 휴지통 버튼으로 대화를 지워 주세요."

    # 5. 이번 답이 이상하면 같은 질문을 다시 묻는다.
    if msg not in VALID:
        return "0~4 사이 숫자 하나로 답해 주세요.\n\n" + ask(len(answers))


    # 6. 올바른 답이면 추가하고 다음 질문
    answers.append(int(msg))
    if len(answers) < 6:
        return ask(len(answers))

    # 7. 6개 다 모이면 채점
    positive = sum(1 for a, t in zip(answers, THRESHOLDS) if a >= t)
    if positive >= 4:
        result = "성인 ADHD 증상과 일치하는 응답이 많습니다. 정신건강의학과 전문의 상담을 권장합니다."
    else:
        result = "현재 응답만으로는 ADHD 가능성이 높지 않습니다. 다만 불편함이 계속되면 전문의와 상담해보세요."

    return f"응답: {answers}\n해당 문항: {positive}/6\n\n{result}\n\n※이 결과는 진단이 아닌 선별검사입니다."
    
# gr.ChatInterface(...) : 함수를 넣어주면 채팅 화면을 자동으로 만든다.
demo = gr.ChatInterface(
    fn=respond,
    title="ADHD 자가 선별검사 챗봇",
    # 첫 화면에 안내문 넣는다.
    description="WHO 성인 ADHD 자가보고 척도(ASRS v1.1) 6문항 기반 선별검사입니다. 의학적 진단이 아니며, 입력 내용은 저장되지 않습니다. '시작'을 입력해 주세요."
)

# demo.launch() : 앱 실행!
demo.launch()

# 테스트