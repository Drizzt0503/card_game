"""Classic one-shot and turn-bounded Mana cost effects."""
from ..domain.card import CardDefinition
from ..effects.effect import Effect
from ..events.event import Event


CLASSIC_TIMED_COSTS = [
    # VAN_EX1_145
    CardDefinition("preparation", "準備", 0, 0, 0, card_class="ROGUE", rarity="EPIC",
                   card_type="SPELL", effect_id="preparation",
                   description_zh="本回合下一張法術減少 3 費。",
                   description_en="Your next spell this turn costs 3 less."),
    # VAN_EX1_612
    CardDefinition("kirin_tor_mage", "祈倫托法師", 3, 4, 3, card_class="MAGE", rarity="RARE",
                   effect_id="kirin_tor_mage", description_zh="戰吼：本回合下一張秘密費用為 0。",
                   description_en="Battlecry: Your next Secret this turn costs 0."),
    # VAN_NEW1_029
    CardDefinition("millhouse_manastorm", "米歐浩斯‧曼納斯頓", 2, 4, 4, rarity="LEGENDARY",
                   effect_id="millhouse_manastorm", description_zh="戰吼：敵方下回合法術費用為 0。",
                   description_en="Battlecry: Enemy spells cost 0 next turn."),
]


class SetTimedCostEffect(Effect):
    def __init__(self, player_id, mode):
        self.player_id, self.mode = player_id, mode

    def apply(self, state):
        player = state.player(self.player_id)
        if self.mode == "next_spell_discount":
            player.next_spell_discount = 3
        elif self.mode == "next_secret_free":
            player.next_secret_free = True
        else:
            player.spells_free_turn = state.turn_number + 1
        return [Event("cost_modifier_set", target_player_id=self.player_id, data={"cost_modifier": self.mode})]


def register_classic_timed_costs(registry):
    registry.register("preparation", lambda s, p, c, t, r: [SetTimedCostEffect(p, "next_spell_discount")])
    registry.register("kirin_tor_mage", lambda s, p, c, t, r: [SetTimedCostEffect(p, "next_secret_free")])
    registry.register("millhouse_manastorm", lambda s, p, c, t, r: [SetTimedCostEffect(1-p, "spells_free_turn")])
