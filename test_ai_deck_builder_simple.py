#!/usr/bin/env python3
"""간단한 AI Deck Builder 테스트 (임베딩 없이 규칙 기반만 사용)"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from models.database import Database
from services.ai_deck_builder import AIDeckBuilder
from config import DB_PATH

class DummyEmbedder:
    """임베딩 없이 규칙 기반만 사용하는 더미 임베더"""
    def cosine_similarity(self, card1_id: str, card2_id: str) -> float:
        return 0.5

def main():
    print("=" * 80)
    print("AI Deck Builder 테스트 (규칙 기반)")
    print("=" * 80)
    print()
    
    print("[1/4] 데이터베이스 연결 중...")
    db = Database(str(DB_PATH))
    
    all_cards = db.get_all_cards()
    collectible_cards = [card for card in all_cards if card.collectible]
    print(f"✓ 데이터베이스 연결 완료: {len(collectible_cards)}개의 수집 가능 카드")
    print()
    
    print("[2/4] AI 덱 빌더 초기화 중...")
    embedder = DummyEmbedder()
    builder = AIDeckBuilder(db, embedder)
    print("✓ AI 덱 빌더 준비 완료 (규칙 기반 모드)")
    print()
    
    print("[3/4] 샘플 카드 풀 생성 중...")
    mage_cards = [card for card in collectible_cards if card.card_class == "Mage"]
    neutral_cards = [card for card in collectible_cards if card.card_class == "Neutral"]
    
    sample_pool = []
    for card in mage_cards[:20]:
        sample_pool.append((card, 2))
    for card in neutral_cards[:30]:
        sample_pool.append((card, 2))
    
    print(f"✓ 샘플 풀: {len(sample_pool)}개 카드 (총 {sum(q for _, q in sample_pool)}장)")
    print()
    
    print("[4/4] AI 덱 생성 중...")
    print("=" * 80)
    result = builder.build_deck(sample_pool, "Mage")
    print("=" * 80)
    print()
    
    print("🎴 생성된 덱 정보")
    print("-" * 80)
    print(f"덱 이름: {result.deck.name}")
    print(f"클래스: {result.deck.class_name}")
    print(f"카드 수: {result.deck.card_count()}/30")
    print()
    
    print("📊 품질 평가")
    print("-" * 80)
    print(f"총점: {result.quality_score:.2f}/100 (등급: {result.quality_grade})")
    print(f"  • 마나 커브 점수: {result.curve_score:.2f}/30")
    print(f"  • 시너지 점수: {result.synergy_score:.2f}/40")
    print(f"  • 밸런스 점수: {result.balance_score:.2f}/30")
    print(f"덱 타입: {result.archetype}")
    print(f"승리 조건: {result.win_condition}")
    print(f"빌드 시간: {result.build_time_ms}ms")
    print()
    
    print("📈 마나 커브")
    print("-" * 80)
    for cost in sorted(result.mana_curve.keys()):
        count = result.mana_curve[cost]
        bar = "█" * count
        cost_label = f"{cost}+ 코스트" if cost == 7 else f"{cost} 코스트"
        print(f"{cost_label:12s}: {bar} ({count}장)")
    print()
    
    print("🔗 상위 시너지 조합 (Top 5)")
    print("-" * 80)
    for i, (card1, card2, score) in enumerate(result.top_synergies[:5], 1):
        print(f"{i}. {card1.name} + {card2.name}")
        print(f"   시너지 점수: {score:.3f}")
        print(f"   {card1.cost}코 {card1.card_type} + {card2.cost}코 {card2.card_type}")
    print()
    
    print("🃏 덱 리스트")
    print("-" * 80)
    cards_by_cost = {}
    for card, qty in result.deck.cards:
        if card.cost not in cards_by_cost:
            cards_by_cost[card.cost] = []
        cards_by_cost[card.cost].append((card, qty))
    
    for cost in sorted(cards_by_cost.keys()):
        cards = cards_by_cost[cost]
        for card, qty in sorted(cards, key=lambda x: x[0].name):
            rarity_icon = {
                "Common": "⚪",
                "Rare": "🔵",
                "Epic": "🟣",
                "Legendary": "🟠"
            }.get(card.rarity, "⚪")
            
            print(f"{qty}x {rarity_icon} [{card.cost}] {card.name} ({card.rarity})")
    print()
    
    print("=" * 80)
    print("테스트 완료!")
    print("=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
