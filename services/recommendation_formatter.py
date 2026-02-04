from typing import Any


class RecommendationFormatter:

    def format_recommendation(self, recommendation: dict[str, Any]) -> str:
        sections = []

        sections.append(self._format_header(recommendation))
        sections.append(self._format_recommendation_reason(recommendation))
        sections.append(self._format_deck_list(recommendation))
        sections.append(self._format_strategy(recommendation))
        sections.append(self._format_detected_cards(recommendation))

        return "\n---\n\n".join([s for s in sections if s])

    def _format_header(self, rec: dict) -> str:
        deck_name = rec.get("deck_name", "AI 추천 덱")
        class_name = rec.get("class", "")
        archetype = rec.get("archetype", "")
        
        header = f"# {deck_name}\n"
        if class_name or archetype:
            header += f"**{class_name}** | {archetype}\n"
        return header

    def _format_recommendation_reason(self, rec: dict) -> str:
        reason = rec.get("recommendation_reason", "")
        return f"## 추천 이유\n\n{reason}\n" if reason else ""

    def _format_analysis_summary(self, rec: dict) -> str:
        summary = rec.get("analysis_summary", "")
        return f"## 분석 요약\n\n{summary}\n" if summary else ""

    def _format_strategy(self, rec: dict) -> str:
        strategy = rec.get("strategy", "")
        return f"## 플레이 전략\n\n{strategy}\n" if strategy else ""

    def _format_deck_list(self, rec: dict) -> str:
        deck_list = rec.get("deck_list", [])
        if not deck_list:
            return ""
        
        owned_count = rec.get("deck_owned_count", 0)
        missing_count = rec.get("deck_missing_count", 0)
        total = rec.get("deck_total_cards", 30)
        
        result = f"## 30장 덱 구성 (보유 {owned_count}장 / 부족 {missing_count}장)\n\n"
        result += "| # | 카드명 | 코스트 | 수량 | 페이지 | 보유 |\n"
        result += "|---|--------|--------|------|--------|------|\n"
        
        sorted_deck = sorted(deck_list, key=lambda x: (x.get("cost", 0), x.get("name", "")))
        
        for i, card in enumerate(sorted_deck, 1):
            name = card.get("name", "???")
            cost = card.get("cost", "?")
            count = card.get("count", 1)
            page = card.get("page", 0)
            owned = card.get("owned", True)
            
            page_str = f"{page}p" if page > 0 else "-"
            owned_str = "O" if owned else "**X**"
            
            result += f"| {i} | {name} | {cost} | x{count} | {page_str} | {owned_str} |\n"
        
        card_total = sum(c.get("count", 1) for c in deck_list)
        result += f"\n**총 카드 수**: {card_total}장\n"
        
        return result

    def _format_core_cards(self, rec: dict) -> str:
        core_cards = rec.get("core_cards_with_reason", [])
        if not core_cards:
            core_cards = rec.get("core_cards", [])
            if core_cards and isinstance(core_cards[0], str):
                core_cards = [{"name": c, "reason": ""} for c in core_cards]
        
        if not core_cards:
            return ""
        
        result = "## 핵심 카드\n\n"
        for card in core_cards:
            if isinstance(card, dict):
                name = card.get("name", "")
                reason = card.get("reason", "")
                result += f"- **{name}**: {reason}\n" if reason else f"- **{name}**\n"
            else:
                result += f"- **{card}**\n"
        return result

    def _format_missing_cards(self, rec: dict) -> str:
        missing_cards = rec.get("missing_cards", [])
        if not missing_cards:
            return ""
        
        result = "## 부족한 카드\n\n"
        for card in missing_cards:
            if isinstance(card, dict):
                card_info = card.get("card", {})
                name = card_info.get("name", "") if isinstance(card_info, dict) else str(card_info)
                rarity = card.get("rarity", "")
                dust = card.get("dust_cost", 0)
                result += f"- {name} ({rarity}, {dust} 가루)\n" if dust > 0 else f"- {name}\n"
            else:
                result += f"- {card}\n"
        return result

    def _format_detected_cards(self, rec: dict) -> str:
        detected_cards = rec.get("detected_cards", [])
        if not detected_cards:
            return ""
        
        total = rec.get("total_unique_cards", len(detected_cards))
        result = f"## 감지된 카드 목록 ({total}종)\n\n"
        result += "| 카드명 | 코스트 | 능력 | 수량 | 직업 | 희귀도 |\n"
        result += "|--------|--------|------|------|------|--------|\n"
        
        sorted_cards = sorted(detected_cards, key=lambda x: (x.get("cost", 0), x.get("name", "")))
        
        for card in sorted_cards:
            name = card.get("name", "???")
            cost = card.get("cost", "?")
            effect = card.get("effect", "-")
            if len(effect) > 40:
                effect = effect[:37] + "..."
            count = card.get("count", 1)
            card_class = card.get("class", "-")
            rarity = card.get("rarity", "-")
            
            result += f"| {name} | {cost} | {effect} | x{count} | {card_class} | {rarity} |\n"
        
        return result

    def _format_statistics(self, rec: dict) -> str:
        detected_cards = rec.get("detected_cards", [])
        if not detected_cards:
            return ""
        
        class_counts = {}
        rarity_counts = {}
        total_cards = 0
        
        for card in detected_cards:
            count = card.get("count", 1)
            total_cards += count
            
            card_class = card.get("class", "기타")
            class_counts[card_class] = class_counts.get(card_class, 0) + count
            
            rarity = card.get("rarity", "기타")
            rarity_counts[rarity] = rarity_counts.get(rarity, 0) + count
        
        result = f"## 통계\n\n**총 카드 수**: {total_cards}장\n\n"
        
        result += "**직업별 분포**:\n"
        for cls, cnt in sorted(class_counts.items(), key=lambda x: -x[1]):
            result += f"- {cls}: {cnt}장\n"
        
        result += "\n**희귀도별 분포**:\n"
        for rarity, cnt in sorted(rarity_counts.items(), key=lambda x: -x[1]):
            result += f"- {rarity}: {cnt}장\n"
        
        return result

    def format_short(self, rec: dict[str, Any]) -> str:
        deck_name = rec.get("deck_name", "Unknown Deck")
        class_name = rec.get("class", "")
        strategy = rec.get("strategy", "")
        
        result = f"**{deck_name}** ({class_name})\n\n"
        
        if strategy:
            if len(strategy) > 200:
                strategy = strategy[:197] + "..."
            result += f"{strategy}\n"
        
        reason = rec.get("recommendation_reason", "")
        if reason:
            if len(reason) > 200:
                reason = reason[:197] + "..."
            result += f"\n**추천 이유**: {reason}"
        
        if len(result) > 500:
            result = result[:497] + "..."
        
        return result.strip()
