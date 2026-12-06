"""Combat Service - attack resolution formulas"""

import random
from typing import TYPE_CHECKING, Tuple

if TYPE_CHECKING:
    from domain.entities.character import Character
    from domain.entities.enemy import Enemy


class CombatService:
    """
    Все формулы боя сосредоточены здесь.
    Ни Character, ни Enemy не знают друг о друге через import —
    зависимость инвертирована через этот сервис.

    Использование:
        result = CombatService.resolve_attack(attacker, defender)
        if result.hit:
            print(f"Попадание! Урон: {result.damage}")
    """

    # Минимальный урон при попадании (не даём наносить 0)
    MIN_DAMAGE = 1

    # ------------------------------------------------------------------ #
    #  Публичный API                                                       #
    # ------------------------------------------------------------------ #

    @staticmethod
    def resolve_attack(
        attacker: "Character",
        defender: "Character",
    ) -> "AttackResult":
        """
        Провести одну атаку: проверить попадание, посчитать урон,
        применить урон и спец-эффекты.

        Returns:
            AttackResult с полями hit, damage, special_message.
        """
        from domain.entities.enemy import Enemy

        # Дать защитнику шанс принудительно промахнуться
        # (вампир, первый удар — см. Vampire.before_receive_hit)
        if isinstance(defender, Enemy):
            if not defender.before_receive_hit(attacker):
                return AttackResult(hit=False, damage=0, special_message="")

        # Шанс попадания: atk_dex / (atk_dex + def_dex)
        hit = CombatService._roll_hit(
            attacker.get_dexterity(),
            defender.get_dexterity(),
        )

        if not hit:
            return AttackResult(hit=False, damage=0, special_message="")

        # Урон: случайное число от MIN_DAMAGE до effective_strength
        damage = CombatService._roll_damage(attacker.get_effective_strength())
        defender.take_damage(damage)

        # Спец-эффект атакующего (если враг бьёт игрока)
        special_message = ""
        if isinstance(attacker, Enemy):
            special_message = attacker.on_hit_player(defender)

        return AttackResult(hit=True, damage=damage, special_message=special_message)

    @staticmethod
    def calc_treasure_drop(enemy: "Enemy") -> int:
        """
        Финальная награда в золоте при убийстве врага.
        Добавляет случайный разброс ±30% к базовому значению врага.
        """
        base    = enemy.treasure_reward
        low     = max(1, int(base * 0.7))
        high    = max(low, int(base * 1.3))
        return random.randint(low, high)

    # ------------------------------------------------------------------ #
    #  Внутренние формулы                                                  #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _roll_hit(atk_dex: int, def_dex: int) -> bool:
        """
        hit_chance = atk_dex / (atk_dex + def_dex)

        Если оба равны нулю (теоретически) — считаем 50/50.
        """
        total = atk_dex + def_dex
        if total == 0:
            return random.random() < 0.5
        chance = atk_dex / total
        return random.random() < chance

    @staticmethod
    def _roll_damage(effective_strength: int) -> int:
        """
        damage = random(MIN_DAMAGE, effective_strength)

        Если сила равна 0 — наносим минимальный урон.
        """
        high = max(CombatService.MIN_DAMAGE, effective_strength)
        return random.randint(CombatService.MIN_DAMAGE, high)


# ---------------------------------------------------------------------------
# Результат одной атаки
# ---------------------------------------------------------------------------

class AttackResult:
    """
    Результат вызова CombatService.resolve_attack().

    Attributes:
        hit:             True если атака попала.
        damage:          Нанесённый урон (0 если промах).
        special_message: Сообщение о спец-эффекте (пустая строка — нет эффекта).
    """

    __slots__ = ("hit", "damage", "special_message")

    def __init__(self, hit: bool, damage: int, special_message: str) -> None:
        self.hit             = hit
        self.damage          = damage
        self.special_message = special_message

    def __repr__(self) -> str:
        if self.hit:
            return f"AttackResult(hit=True, damage={self.damage})"
        return "AttackResult(hit=False)"