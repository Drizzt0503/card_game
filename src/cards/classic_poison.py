"""Damage-source effects shared by combat and forced damage."""
from ..domain.card import CardDefinition
from ..effects.effect import DamageEffect, Effect


CLASSIC_POISON_CARDS = [
    # VAN_EX1_170
    CardDefinition("emperor_cobra", "帝王眼鏡蛇", 3, 2, 3, tribe="BEAST", rarity="RARE",
                   trigger_ids=("poison_on_damage",), description_zh="摧毀被此手下傷害的手下。",
                   description_en="Destroy minions damaged by this minion."),
    # VAN_EX1_522
    CardDefinition("patient_assassin", "有耐心的刺客", 2, 1, 1, card_class="ROGUE", rarity="EPIC",
                   initial_statuses=("stealth",), trigger_ids=("poison_on_damage",),
                   description_zh="潛行。摧毀被此手下傷害的手下。",
                   description_en="Stealth. Destroy minions damaged by this minion."),
    # VAN_EX1_126
    CardDefinition("betrayal", "背叛", 2, 0, 0, card_class="ROGUE", rarity="COMMON", card_type="SPELL",
                   effect_id="betrayal", target_rule="enemy_minion", description_zh="使敵方手下對相鄰手下造成其攻擊力的傷害。",
                   description_en="Make an enemy minion deal its Attack as damage to its neighbors."),
]


class BetrayalEffect(Effect):
    def __init__(self, target):
        self.target = target

    def apply(self, state):
        t = self.target
        board = state.player(t.player_id).board
        index = next((i for i,m in enumerate(board) if m.alive and m.instance_id == t.entity_id), None)
        if index is None:
            return []
        source = board[index]
        amount = source.attack
        neighbors = [board[i] for i in (index-1,index+1) if 0 <= i < len(board) and board[i].alive]
        return [event for m in neighbors for event in DamageEffect(t.player_id, amount, target_kind="minion",
                target_id=m.instance_id, source_player_id=t.player_id, source_id=source.instance_id).apply(state)]


def register_classic_poison(registry):
    registry.register("betrayal", lambda s,p,c,t,r: [BetrayalEffect(t)])
