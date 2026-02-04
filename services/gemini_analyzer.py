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
## 사용자 요청:
**"{user_prompt}"**
위 요청을 최우선으로 고려하여 덱을 추천해주세요. 사용자가 특정 직업, 덱 타입, 전략을 요청했다면 해당 조건에 맞는 덱을 추천하세요.
"""
        
        prompt = f"""이 하스스톤 컬렉션 스크린샷 {len(images)}장을 분석해주세요.
각 스크린샷은 컬렉션의 순차적인 페이지입니다. (이미지 순서대로 1페이지, 2페이지, 3페이지... 입니다)
{user_request_section}
## 분석 요청:
1. **모든 페이지에서 보이는 카드 목록**: 
   - 카드 이름 (한글명)
   - 마나 코스트
   - 카드 능력/효과 텍스트 (반드시 포함!)
   - 개수 (황금 테두리=2장, 일반=1장, 카드에 x2 표시 있으면 2장)
   - 발견된 페이지 번호
   - 희귀도 (일반/희귀/영웅/전설)
   
2. **덱 추천**: 이 카드들로 만들 수 있는 최적의 덱 1개 추천
   - 덱 이름
   - 덱 아키타입
   - 플레이 전략 (상세하게)
   - **추천 이유**: 왜 이 덱을 추천하는지

3. **[중요] 30장 덱 구성 목록**: 
   - 반드시 정확히 30장의 카드로 구성된 덱 리스트를 제공하세요
   - 각 카드가 몇 페이지에서 발견된 카드인지 명시하세요
   - 보유하지 않은 카드는 page를 0으로 표시하세요

## 응답 형식 (JSON):
```json
{{
  "detected_cards": [
    {{"name": "카드명", "cost": 3, "effect": "카드 능력 텍스트", "count": 2, "class": "드루이드", "rarity": "희귀", "page": 1}}
  ],
  "total_unique_cards": 30,
  "recommended_deck": {{
    "name": "덱 이름",
    "class": "클래스",
    "archetype": "어그로/미드레인지/컨트롤/콤보",
    "strategy": "상세한 플레이 전략 설명",
    "recommendation_reason": "이 덱을 추천하는 상세한 이유",
    "deck_list": [
      {{"name": "카드1", "cost": 1, "count": 2, "page": 1, "owned": true}},
      {{"name": "카드2", "cost": 2, "count": 2, "page": 2, "owned": true}},
      {{"name": "부족한카드", "cost": 3, "count": 1, "page": 0, "owned": false}}
    ],
    "total_cards": 30,
    "owned_cards_count": 28,
    "missing_cards_count": 2
  }},
  "analysis_summary": "전체 분석 요약"
}}
```

**중요**: deck_list는 반드시 30장(카드 수량 합계 = 30)이어야 합니다. 각 카드의 page는 해당 카드가 발견된 스크린샷 페이지 번호입니다."""

        try:
            contents = images + [prompt]
            response = self._client.models.generate_content(
                model=MODEL_NAME,
                contents=contents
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
