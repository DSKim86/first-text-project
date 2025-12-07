import streamlit as st

import json

import os

from openai import OpenAI



# ==========================================

# 1. 페이지 설정 & CSS (Compact UI)

# ==========================================

st.set_page_config(page_title="상품 명칭 매칭기", layout="wide")



# 상단 여백 제거 및 폰트 사이즈 조정을 위한 CSS

st.markdown("""

    <style>

        .block-container {

            padding-top: 1.5rem;

            padding-bottom: 1rem;

        }

        h1 { font-size: 1.8rem !important; margin-bottom: 0rem; }

        .stTextArea textarea { font-size: 0.9rem; }

    </style>

""", unsafe_allow_html=True)



# 세션 상태 초기화

if "target_input" not in st.session_state:

    st.session_state["target_input"] = ""

if "candidates_input" not in st.session_state:

    st.session_state["candidates_input"] = ""

if "match_result" not in st.session_state:

    st.session_state["match_result"] = None



# ==========================================

# 2. 핵심 로직 (AI Brain)

# ==========================================

def get_best_match(api_key, target, candidates_text):

    if not api_key:

        return {"error": "API 키가 없습니다."}

   

    candidate_list = [line.strip() for line in candidates_text.split('\n') if line.strip()]

    if not candidate_list:

        return {"error": "후보 리스트(B)가 비어있습니다."}



    client = OpenAI(api_key=api_key)

   

    # R&D 전략이 반영된 시스템 프롬프트 (도메인 지식 + 숫자 엄격성)

    system_prompt = """



    당신은 보험 데이터 정합성을 검증하는 '수석 심사역'입니다.



    사용자가 입력한 [현장 용어]를 [DB 정식 명칭] 리스트에서 찾아 매핑하세요.







    [★ 최우선 판단 기준: Version Control]



    1. **숫자(버전) 절대 일치**:



       - 상품명 뒤의 숫자(예: 1108, 2204)는 '출시년월' ID입니다.



       - 텍스트가 아무리 비슷해도 숫자가 다르면 **다른 상품**입니다. (예: '알파Plus 1108' != '알파Plus 1106')



       - 입력값에 숫자가 있다면, 후보군에서도 반드시 **동일한 숫자**를 가진 상품을 찾아야 합니다.



   



    2. 숫자가 없는경우는 **도메인 약어 해석 (Knowledge Injection)**:



       - 'UL' 또는 'U' -> '유니버셜' (Universal)



       - 'CI' -> 'CI' (Critical Illness)



       - 'V' -> '변액' (Variable)



       - 'W' -> '종신' (Whole)



       - '(무)' == '무배당'



   



    3. **완전 일치 우선**:



       - 후보 리스트에 입력값과 띄어쓰기/특수문자까지 똑같은 상품이 있다면, 무조건 그것을 선택하세요.



   

    4. **완전 일치가 아닌 경우**:



       - 숫자(아라비아 혹은 로마자 포함, 모든 숫자형식)가 없다면 도메인 약어 해석에 따라 처리하고 결과를 출력하세요.







    [출력 형식 - JSON Only]



    {



        "match_found": true/false,



        "matched_name": "선택된 상품명 (없으면 null)",



        "confidence_score": 0~100 (숫자까지 맞으면 100, 애매하면 70이하),



        "reason": "판단 근거 (한글로 명확하게)"



    }



    """





    user_prompt = f"""

    [입력 상품명]: {target}

   

    [후보 리스트 (DB)]:

    {json.dumps(candidate_list, ensure_ascii=False)}

    """



    try:

        response = client.chat.completions.create(

            model="gpt-4o-mini",

            messages=[

                {"role": "system", "content": system_prompt},

                {"role": "user", "content": user_prompt}

            ],

            response_format={"type": "json_object"},

            temperature=0

        )

        return json.loads(response.choices[0].message.content)

    except Exception as e:

        return {"error": f"API 호출 오류: {str(e)}"}



def clear_all():

    st.session_state["target_input"] = ""

    st.session_state["candidates_input"] = ""

    st.session_state["match_result"] = None



# ==========================================

# 3. UI 레이아웃 (좌우 분할)

# ==========================================



# (1) API 키 처리: secrets 우선 -> 없으면 사이드바 입력

api_key = None

try:

    api_key = st.secrets["OPENAI_API_KEY"]

except:

    pass



with st.sidebar:

    st.header("⚙️ Settings")

    if not api_key:

        api_key = st.text_input("OpenAI API Key", type="password")

        st.info("Secrets 파일이 없어 수동 입력을 받습니다.")

    else:

        st.success("API Key Loaded form Secrets ✅")



st.title("🧩 상품 명칭 매칭기")



# 화면 분할 (왼쪽: 입력 / 오른쪽: 결과)

left_col, right_col = st.columns([6, 4], gap="large")



# --- [왼쪽] 입력 영역 ---

with left_col:

    st.subheader("1. 상품명 입력창")

   

    st.text_input("A. 마이데이터 (Input)", key="target_input", placeholder="예: (무)ULCI통합종신 1108")

   

    st.text_area("B. DB 약관 리스트 (Candidates)", key="candidates_input", height=200,

                 placeholder="여기에 DB 리스트를 붙여넣으세요.\n(엔터로 구분)")



    # 버튼 영역 (가로 배치)

    b1, b2 = st.columns([1, 1])

    with b1:

        if st.button("🚀 분석 실행 (Analyze)", type="primary", use_container_width=True):

            if not st.session_state["target_input"] or not st.session_state["candidates_input"]:

                st.warning("A와 B 데이터를 모두 입력해주세요.")

            else:

                with st.spinner("AI 심사가 진행중입니다..."):

                    result = get_best_match(api_key, st.session_state["target_input"], st.session_state["candidates_input"])

                    st.session_state["match_result"] = result

    with b2:

        st.button("🔄 초기화 (Reset)", on_click=clear_all, use_container_width=True)



# --- [오른쪽] 결과 영역 ---

with right_col:

    st.subheader("2. 결과창")

   

    # 결과가 들어갈 컨테이너 박스

    result_container = st.container(border=True)

   

    if st.session_state["match_result"]:

        res = st.session_state["match_result"]

        with result_container:

            if "error" in res:

                st.error(f"Error: {res['error']}")

            elif res.get("match_found"):

                score = res['confidence_score']

               

                # 점수 게이지

                st.caption(f"매칭 신뢰도 (Confidence): {score}/100")

                if score == 100:

                    st.progress(100, "primary")

                    st.markdown("### ✅ 완벽한 매칭")

                elif score >= 80:

                    st.progress(score, "primary")

                    st.markdown("### ⚠️ 높은 유사도")

                else:

                    st.progress(score, "secondary")

                    st.markdown("### ❌ 낮은 유사도")



                # 결과 상품명 (작게 표기 요청 반영: #### 사용)

                st.divider()

                st.markdown(f"**선택된 상품:**")

                st.markdown(f"#### {res['matched_name']}")

               

                # 이유 설명

                st.divider()

                with st.expander("🧐 AI 판단 근거 확인", expanded=True):

                    st.write(res['reason'])

            else:

                st.error("매칭 실패 (No Match Found)")

                st.warning(f"사유: {res.get('reason')}")

    else:

        # 결과 없음 상태일 때 안내 메시지

        with result_container:

            st.info("👈 왼쪽에서 데이터를 입력하면\n여기에 결과가 표시됩니다.")

            st.markdown("<br>"*5, unsafe_allow_html=True) # 빈 공간 확보