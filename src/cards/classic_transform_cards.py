"""Classic minions transforming or copying an existing minion."""
from ..domain.card import CardDefinition
from ..effects.effect import Effect,TransformMinionEffect
from ..effects.minion_copy import CopyMinionEffect
from .tokens import TOKEN_DEFINITIONS


CLASSIC_TRANSFORM_CARDS = [
    # VAN_EX1_083
    CardDefinition("tinkmaster_overspark","技工大師歐沃斯巴克",3,3,3,rarity="LEGENDARY",effect_id="tinkmaster_overspark",
                   description_zh="戰吼：將隨機另一個手下變成 5/5 魔暴龍或 1/1 松鼠。",
                   description_en="Battlecry: Transform another random minion into a 5/5 Devilsaur or 1/1 Squirrel."),
    # VAN_EX1_564
    CardDefinition("faceless_manipulator","無面操縱者",5,3,3,rarity="EPIC",effect_id="faceless_manipulator",
                   target_rule="any_minion",description_zh="戰吼：變成指定手下的複製品。",
                   description_en="Battlecry: Become a copy of a selected minion."),
]


class TinkmasterEffect(Effect):
    def __init__(self,source,rng):
        self.source,self.rng=source,rng

    def apply(self,state):
        candidates=[(p.player_id,m) for p in state.players for m in p.board if m.alive and m.instance_id!=self.source]
        if not candidates:
            return []
        owner,m=self.rng.choice(candidates)
        definition=TOKEN_DEFINITIONS[self.rng.choice(("devilsaur","squirrel"))]
        return TransformMinionEffect(owner,m.instance_id,definition).apply(state)


def register_classic_transform_cards(registry):
    registry.register("tinkmaster_overspark",lambda s,p,c,t,r:[TinkmasterEffect(c.instance_id,r)])
    # Faceless is handled by the play builder to emit the final copied summon
    # rather than a preliminary 3/3 summon plus a second notification.
    registry.register("faceless_manipulator",lambda s,p,c,t,r:[CopyMinionEffect(p,t.player_id,t.entity_id)])
