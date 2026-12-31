"""Classic era random Demon and Power Chord pools."""
from ..domain.card import CardDefinition
from ..effects.composite import CompositeEffect
from ..effects.effect import DamageEffect,DrawEffect,Effect,RandomChoiceEffect,SummonTokenEffect
from ..effects.random_generation import GenerateRandomTokenEffect,SummonFromPoolEffect


CLASSIC_PROMO_SPELLS = [
    # VAN_EX1_320
    CardDefinition("bane_of_doom","末日災厄",5,0,0,card_class="WARLOCK",rarity="EPIC",card_type="SPELL",
                   effect_id="bane_of_doom",target_rule="any_character", description_zh="造成 2 傷害，若擊殺目標則召喚隨機惡魔。",
                   description_en="Deal 2 damage to a character; summon a random Demon if it dies."),
    # VAN_PRO_001
    CardDefinition("elite_tauren_chieftain","精英牛頭大佬",5,5,5,rarity="LEGENDARY",effect_id="elite_tauren_chieftain",
                   description_zh="戰吼：雙方各獲得一張隨機重金屬法術。",
                   description_en="Battlecry: Both players receive a random Power Chord."),
]

# June 2014 pool predates the 2015 expansion to all collectible Demons.
# The reference build names Succubus as Felstalker.
BANE_DEMONS=("blood_imp","voidwalker","flame_imp","dread_infernal","felstalker","felguard")
HORDE_WARRIORS=("frostwolf_grunt","senjin_shieldmasta","cairne_bloodhoof","tauren_warrior","thrallmar_farseer","silvermoon_guardian")
POWER_CHORDS=("i_am_murloc","rogues_do_it","power_of_the_horde")


class BaneDamageEffect(Effect):
    def __init__(self,owner,source,target):
        self.owner,self.source,self.target=owner,source,target
        self.killed=False

    def apply(self,state):
        t=self.target
        p=state.player(t.player_id)
        m=p.hero if t.kind.value=="hero" else next((m for m in p.board if m.instance_id==t.entity_id),None)
        if m is None or not m.alive:
            return []
        events=DamageEffect(t.player_id,2,target_kind=t.kind.value,target_id=t.entity_id,
                            source_player_id=self.owner,source_id=self.source,spell_damage=True).apply(state)
        self.killed=not m.alive
        return events


class BaneSummonEffect(Effect):
    def __init__(self,damage,rng):
        self.damage,self.rng=damage,rng

    def apply(self,state):
        if not self.damage.killed:
            return []
        return SummonFromPoolEffect(self.damage.owner,BANE_DEMONS,self.rng).apply(state)


def register_classic_promo_spells(registry):
    def bane(s,p,c,t,r):
        damage=BaneDamageEffect(p,c.instance_id,t)
        return [damage,BaneSummonEffect(damage,r)]

    def murloc(s,p,c,t,r):
        if len(s.player(p).board)>=7:
            raise ValueError("Requires room to summon Murlocs")
        return [RandomChoiceEffect([CompositeEffect([SummonTokenEffect(p,"power_chord_murloc") for _ in range(n)])
                                  for n in (3,4,5)],r)]

    def horde(s,p,c,t,r):
        if len(s.player(p).board)>=7:
            raise ValueError("Requires room to summon a minion")
        return [SummonFromPoolEffect(p,HORDE_WARRIORS,r)]

    registry.register("bane_of_doom",bane)
    registry.register("elite_tauren_chieftain",lambda s,p,c,t,r:[GenerateRandomTokenEffect(owner,POWER_CHORDS,r) for owner in (p,1-p)])
    registry.register("i_am_murloc",murloc)
    registry.register("power_of_the_horde",horde)
    registry.register("rogues_do_it",lambda s,p,c,t,r:[
        DamageEffect(t.player_id,4,target_kind=t.kind.value,target_id=t.entity_id,source_player_id=p,source_id=c.instance_id,spell_damage=True),
        DrawEffect(p)])
