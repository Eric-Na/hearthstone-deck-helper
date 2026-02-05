"""Gemini Vision API를 사용한 하스스톤 카드 분석 서비스."""

import logging
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-3-pro-preview"


class GeminiAnalyzer:
    """Gemini Vision API로 하스스톤 스크린샷 분석."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY 환경변수가 설정되지 않았습니다")
        
        self._client = None
        self._init_client()
    
    def _init_client(self):
        try:
            # Try importing the new SDK first
            try:
                from google import genai
                self._client = genai.Client(api_key=self.api_key)
                logger.info(f"Gemini 클라이언트 초기화 완료 (google-genai, model: {MODEL_NAME})")
            except ImportError:
                # Fallback or error
                logger.error("google-genai 패키지를 찾을 수 없습니다.")
                raise ImportError("google-genai 패키지를 설치하세요: pip install google-genai")
                
        except Exception as e:
            logger.exception(f"Gemini 클라이언트 초기화 중 오류 발생: {e}")
            raise
    
    def analyze_collection(self, image_path: str) -> dict:
        """컬렉션 스크린샷 분석 → 보유 카드 목록 + 덱 추천."""
        
        if not Path(image_path).exists():
            raise FileNotFoundError(f"이미지 파일 없음: {image_path}")
        
        from PIL import Image
        image = Image.open(image_path)
        
        prompt = """이 하스스톤 컬렉션 스크린샷을 분석해주세요.

## 분석 요청:
1. **보이는 카드 목록**: 카드 이름, 개수(황금 테두리=2장, 일반=1장)
2. **덱 추천**: 이 카드들로 만들 수 있는 최적의 덱 1개 추천
   - 덱 이름 (예: "어그로 드루이드")
   - 핵심 카드 조합
   - 플레이 전략
   - 부족한 카드 (있으면)

## 응답 형식 (JSON):
```json
{
  "detected_cards": [
    {"name": "카드명", "count": 2, "class": "드루이드"}
  ],
  "recommended_deck": {
    "name": "덱 이름",
    "class": "클래스",
    "strategy": "전략 설명",
    "core_cards": ["핵심카드1", "핵심카드2"],
    "missing_cards": ["부족한카드1"]
  },
  "analysis_summary": "전체 분석 요약"
}
```"""

        try:
            response = self._client.models.generate_content(
                model=MODEL_NAME,
                contents=[image, prompt]
            )
            
            result_text = response.text
            logger.info("Gemini 분석 완료")
            
            import json
            import re
            
            json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            return {"raw_response": result_text}
            
        except Exception as e:
            logger.exception("Gemini 분석 실패")
            raise RuntimeError(f"Gemini 분석 실패: {e}")
    
    def analyze_multiple_images(self, image_paths: list, user_prompt: str = "") -> dict:
        from PIL import Image
        images = []
        for path in image_paths:
            if Path(path).exists():
                images.append(Image.open(path))
        
        if not images:
            raise FileNotFoundError("분석할 이미지 없음")
        
        user_request_section = ""
        if user_prompt:
            user_request_section = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
## 🎯 사용자 요청 (최우선 반영)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
**"{user_prompt}"**

이 요청을 반드시 최우선으로 고려하세요:
- 특정 직업 요청 → 해당 직업 덱만 추천
- 특정 아키타입 요청 (어그로/컨트롤 등) → 해당 스타일 덱 추천
- 특정 카드 활용 요청 → 해당 카드를 핵심으로 하는 덱 추천
"""
        
        prompt = f"""당신은 하스스톤 전문가입니다. 컬렉션 스크린샷 {len(images)}장을 분석하여 최적의 덱을 추천해주세요.
이미지는 순서대로 1페이지, 2페이지... 입니다.
{user_request_section}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
## 🌐 웹 검색으로 현재 메타 확인 (필수!)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**반드시 Google 검색을 통해 다음을 확인하세요:**

1. **현재 하스스톤 메타 덱 검색**
   - "하스스톤 티어 덱 2025" 또는 "Hearthstone meta decks"
   - HSReplay, Vicious Syndicate, TempoStorm 등의 메타 리포트 참고

2. **검색 결과를 바탕으로:**
   - 현재 경쟁전에서 높은 승률을 기록하는 덱 아키타입 확인
   - 해당 아키타입의 핵심 카드 목록 확인
   - 사용자 보유 카드와 매칭하여 가장 완성도 높은 덱 추천

3. **덱 추천 시 출처 명시**
   - 어떤 메타 리포트/사이트를 참고했는지 명시
   - 해당 덱의 현재 티어/승률 정보 포함

**주의**: 오래된 정보나 추측이 아닌, 검색으로 확인된 최신 메타 정보를 기반으로 추천하세요.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
## 📋 STEP 1: 카드 보유량 정확히 파악하기 (가장 중요!)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

### 🔍 카드 수량 판별 방법 (반드시 숙지!)

하스스톤 컬렉션에서 카드 수량은 **카드 우하단의 숫자 뱃지**로 판별합니다:

| 화면에 보이는 것 | 보유 수량 | 설명 |
|----------------|----------|------|
| 카드 우하단에 "2" 또는 "x2" 뱃지 | **2장** | 최대 보유 (전설 제외) |
| 카드 우하단에 숫자 뱃지 없음 | **1장** | 1장만 보유 |
| 카드가 회색/어둡게 표시 | **0장** | 미보유 |
| 카드 우하단에 "1" 뱃지 | **1장** | 명시적 1장 표시 |

### ⚠️ 주의사항
- **황금 카드 테두리는 수량과 무관합니다!** (황금은 단순히 골든 버전)
- 전설 카드는 덱에 **최대 1장**만 넣을 수 있음
- 일반/희귀/영웅 카드는 덱에 **최대 2장**까지 가능

### 🚨 절대 규칙
- **1장만 보유한 카드를 덱에 2장 넣으면 안 됩니다!**
- 보유 수량을 초과하는 추천은 금지입니다
- 확실하지 않으면 1장으로 보수적으로 판단하세요

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
## 📋 STEP 2: 카드 정보 읽기
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

각 카드에서 읽어야 할 정보:
- **마나 코스트**: 카드 좌상단 파란 크리스탈 안의 숫자
- **카드 이름**: 카드 중앙 하단의 텍스트 (한글명)
- **카드 타입**: 하수인/주문/무기/영웅/장소
- **희귀도**: 카드 중앙의 보석 색상
  - 회색 = 일반(Common)
  - 파랑 = 희귀(Rare)  
  - 보라 = 영웅(Epic)
  - 주황 = 전설(Legendary)
- **능력 텍스트**: 카드 본문의 효과 설명
- **공격력/체력**: 하수인 카드의 좌하단/우하단 숫자

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
## 📋 STEP 3: 덱 추천 가이드라인
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

### 덱 구성 원칙
1. **보유 카드 최대 활용**: 가진 카드로 최대한 완성도 높은 덱
2. **시너지 우선**: 단순히 좋은 카드보다 서로 시너지 나는 카드 조합
3. **마나 커브 고려**: 1~7+ 마나까지 적절한 분포
4. **승리 조건 명확화**: 어떻게 이기는 덱인지 설명

### 아키타입별 특징
- **어그로**: 저코스트 위주, 빠른 게임 종료, 직접 피해 카드
- **미드레인지**: 균형잡힌 커브, 보드 컨트롤, 가치 교환
- **컨트롤**: 제거기 다수, 후반 피니셔, 자원 관리
- **콤보**: 특정 카드 조합으로 한 턴에 승부

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
## 📤 응답 형식 (JSON)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

```json
{{
  "detected_cards": [
    {{
      "name": "카드 한글명",
      "cost": 3,
      "type": "하수인/주문/무기",
      "attack": 3,
      "health": 4,
      "effect": "카드 능력 텍스트 전체",
      "count": 2,
      "class": "직업명 또는 중립",
      "rarity": "일반/희귀/영웅/전설",
      "page": 1
    }}
  ],
  "collection_summary": {{
    "total_unique_cards": 45,
    "total_card_count": 67,
    "by_rarity": {{"일반": 20, "희귀": 15, "영웅": 7, "전설": 3}},
    "by_class": {{"드루이드": 30, "중립": 15}}
  }},
  "recommended_deck": {{
    "name": "덱 이름 (예: 램프 드루이드)",
    "class": "드루이드",
    "archetype": "미드레인지",
    "win_condition": "마나 가속 후 대형 하수인으로 압도",
    "strategy": {{
      "early_game": "1-3턴: 마나 가속 카드 사용, 생존 우선",
      "mid_game": "4-6턴: 중형 하수인 전개, 보드 장악",
      "late_game": "7턴+: 대형 하수인으로 게임 종료"
    }},
    "key_synergies": [
      "야생 성장 + 자연의 군대: 빠른 마나로 대형 하수인 소환",
      "수호자 + 도발: 어그로 상대로 생존"
    ],
    "mulligan_guide": {{
      "always_keep": ["야생 성장", "가시덤불"],
      "vs_aggro": ["휘둘러치기", "도발 하수인"],
      "vs_control": ["마나 가속 카드", "가치 카드"]
    }},
    "deck_list": [
      {{
        "name": "야생 성장",
        "cost": 2,
        "count": 2,
        "owned_count": 2,
        "page": 1,
        "is_owned": true,
        "role": "마나 가속"
      }},
      {{
        "name": "최후의 칼날",
        "cost": 5,
        "count": 1,
        "owned_count": 1,
        "page": 2,
        "is_owned": true,
        "role": "제거기"
      }},
      {{
        "name": "미보유 카드 예시",
        "cost": 4,
        "count": 2,
        "owned_count": 0,
        "page": 0,
        "is_owned": false,
        "craft_cost": 800,
        "role": "핵심 시너지"
      }}
    ],
    "deck_stats": {{
      "total_cards": 30,
      "owned_cards": 26,
      "missing_cards": 4,
      "total_craft_cost": 2400,
      "mana_curve": {{
        "0-1": 4,
        "2": 6,
        "3": 5,
        "4": 4,
        "5": 3,
        "6": 3,
        "7+": 5
      }}
    }},
    "recommendation_reason": "보유 카드 중 드루이드 마나 가속 카드가 풍부하고, 대형 하수인도 여러 장 보유하고 있어 램프 드루이드가 가장 완성도 높게 구성 가능합니다. 부족한 카드 4장만 제작하면 경쟁력 있는 덱이 완성됩니다.",
    "meta_info": {{
      "source": "HSReplay / Vicious Syndicate 메타 리포트",
      "tier": "Tier 1",
      "current_winrate": "54.2%",
      "last_updated": "2025-02-05"
    }},
    "budget_alternatives": [
      {{
        "missing_card": "고급 카드명",
        "alternative": "대체 카드명",
        "reason": "비슷한 역할 수행 가능"
      }}
    ]
  }},
  "warnings": [
    "전설 카드 '카드명'은 1장만 보유하므로 1장만 덱에 포함했습니다",
    "'카드명'은 1장만 보유하여 2장 대신 1장만 포함했습니다"
  ],
  "analysis_summary": "총 45종 67장의 카드를 분석했습니다. 드루이드 카드가 가장 풍부하며, 마나 가속 패키지가 완비되어 있어 램프 드루이드를 추천합니다. 4장의 카드만 추가 제작하면 완성됩니다."
}}
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
## ⚠️ 최종 검증 체크리스트
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

응답 전 반드시 확인:
☐ deck_list의 모든 카드 count 합계 = 정확히 30장
☐ 각 카드의 count ≤ owned_count (보유량 초과 금지!)
☐ 전설 카드는 count = 1 (최대 1장)
☐ 일반/희귀/영웅 카드는 count ≤ 2 (최대 2장)
☐ is_owned=false인 카드는 craft_cost 포함
☐ warnings에 수량 조정 사항 명시"""

        try:
            from google.genai import types
            
            contents = images + [prompt]
            response = self._client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=types.GenerateContentConfig(
                    tools=[types.Tool(google_search=types.GoogleSearch())]
                )
            )
            
            result_text = response.text
            logger.info(f"Gemini 다중 이미지 분석 완료 ({len(images)}장)")
            
            import json
            import re
            
            json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            return {"raw_response": result_text}
            
        except Exception as e:
            logger.exception("Gemini 다중 이미지 분석 실패")
            raise RuntimeError(f"Gemini 다중 이미지 분석 실패: {e}")
    
    def analyze_deck_editor(self, image_path: str) -> dict:
        """덱 에디터 스크린샷 분석 → 덱 개선점 제안."""
        
        if not Path(image_path).exists():
            raise FileNotFoundError(f"이미지 파일 없음: {image_path}")
        
        from PIL import Image
        image = Image.open(image_path)
        
        prompt = """이 하스스톤 덱 에디터 스크린샷을 분석해주세요.

## 분석 요청:
1. **현재 덱 구성**: 보이는 카드 목록
2. **덱 평가**: 강점, 약점
3. **개선 제안**: 추가/제거할 카드

## 응답 형식 (JSON):
```json
{
  "deck_cards": [{"name": "카드명", "count": 2}],
  "deck_class": "클래스",
  "evaluation": {
    "strengths": ["강점1", "강점2"],
    "weaknesses": ["약점1", "약점2"],
    "archetype": "어그로/미드레인지/컨트롤"
  },
  "suggestions": {
    "add": ["추가할 카드"],
    "remove": ["제거할 카드"],
    "reason": "이유 설명"
  }
}
```"""

        try:
            response = self._client.models.generate_content(
                model=MODEL_NAME,
                contents=[image, prompt]
            )
            
            result_text = response.text
            logger.info("Gemini 덱 분석 완료")
            
            import json
            import re
            
            json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            return {"raw_response": result_text}
            
        except Exception as e:
            logger.exception("Gemini 덱 분석 실패")
            raise RuntimeError(f"Gemini 덱 분석 실패: {e}")
