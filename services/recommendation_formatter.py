"""
Markdown recommendation formatter.

This module provides the RecommendationFormatter class that converts
recommendation dictionaries into concise markdown strings (≤500 chars).

The formatter generates markdown with:
- Deck overview with bold deck name and stats
- Synergies section with bold card names
- Crafting priority as numbered list
- Meta analysis section
"""

from typing import Any


class RecommendationFormatter:
    """Formats recommendation dictionaries as concise markdown strings."""

    def format_recommendation(self, recommendation: dict[str, Any]) -> str:
        """Format a recommendation dict as markdown string (≤500 chars).

        Args:
            recommendation: Dict with keys:
                - deck_name: str
                - class: str
                - win_rate: float (0.0-1.0)
                - coverage: float (0.0-1.0)
                - synergies: list[dict] with 'name' and 'cards'
                - crafting_priority: list[dict] with 'card', 'dust_cost', 'reason'
                - reasons: list[str]

        Returns:
            Markdown string ≤500 characters with sections:
            - Deck Overview
            - Synergies (if present)
            - Crafting Priority (if present)
            - Meta Position
        """
        sections = []

        # Deck Overview
        deck_name = recommendation.get("deck_name", "Unknown Deck")
        class_name = recommendation.get("class", "")
        win_rate = recommendation.get("win_rate", 0.0)
        coverage = recommendation.get("coverage", 0.0)

        # Format win rate and coverage as percentages
        win_pct = int(win_rate * 100)
        cov_pct = int(coverage * 100)

        overview = f"**{deck_name}** ({class_name})\nWR: {win_pct}% • Coverage: {cov_pct}%"
        sections.append(overview)

        # Synergies section
        synergies = recommendation.get("synergies", [])
        if synergies:
            # Take top 2 synergies to save space
            top_synergies = synergies[:2]
            synergy_lines = []
            for syn in top_synergies:
                syn_name = syn.get("name", "")
                cards = syn.get("cards", [])
                # Bold first 2 cards
                bold_cards = [f"**{card}**" for card in cards[:2]]
                if len(cards) > 2:
                    bold_cards.append(f"+{len(cards) - 2}")
                synergy_lines.append(f"- {syn_name}: {', '.join(bold_cards)}")
            
            if synergy_lines:
                sections.append("\n**Synergies:**\n" + "\n".join(synergy_lines))

        # Crafting Priority section
        crafting = recommendation.get("crafting_priority", [])
        if crafting:
            # Take top 3 crafting priorities
            top_crafting = crafting[:3]
            craft_lines = []
            for i, item in enumerate(top_crafting, 1):
                card = item.get("card", "")
                dust = item.get("dust_cost", 0)
                reason = item.get("reason", "")
                craft_lines.append(f"{i}. **{card}** ({dust}) - {reason}")
            
            if craft_lines:
                sections.append("\n**Crafting Priority:**\n" + "\n".join(craft_lines))

        # Meta Position section
        reasons = recommendation.get("reasons", [])
        if reasons:
            # Take first reason
            meta_text = reasons[0]
            sections.append(f"\n**Meta:** {meta_text}")

        # Join all sections
        result = "\n".join(sections)

        # Enforce 500 character limit
        if len(result) > 500:
            # Truncate intelligently - remove sections from bottom up
            # Try removing meta section first
            if reasons:
                sections = sections[:-1]
                result = "\n".join(sections)
            
            # If still too long, truncate crafting priority
            if len(result) > 500 and crafting:
                # Find crafting section and reduce to 2 items
                for i, section in enumerate(sections):
                    if "Crafting Priority" in section:
                        top_crafting = crafting[:2]
                        craft_lines = []
                        for j, item in enumerate(top_crafting, 1):
                            card = item.get("card", "")
                            dust = item.get("dust_cost", 0)
                            craft_lines.append(f"{j}. **{card}** ({dust})")
                        sections[i] = "\n**Crafting Priority:**\n" + "\n".join(craft_lines)
                        break
                result = "\n".join(sections)
            
            # If still too long, truncate synergies
            if len(result) > 500 and synergies:
                for i, section in enumerate(sections):
                    if "Synergies" in section:
                        # Take only 1 synergy
                        syn = synergies[0]
                        syn_name = syn.get("name", "")
                        cards = syn.get("cards", [])
                        bold_cards = [f"**{card}**" for card in cards[:2]]
                        sections[i] = f"\n**Synergies:**\n- {syn_name}: {', '.join(bold_cards)}"
                        break
                result = "\n".join(sections)
            
            # Final truncation if still too long
            if len(result) > 500:
                result = result[:497] + "..."

        return result.strip()
