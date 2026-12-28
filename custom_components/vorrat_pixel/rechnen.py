"""Rechnen ohne Home Assistant: Vorräte und Pflege nach Durchgängen."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from math import ceil, floor

MERKEN = 40


@dataclass
class Vorrat:
    """Wird bei jedem Durchgang weniger."""

    menge: float
    packung: float
    knapp_ab: int
    bestand: float = 0.0
    tage: list[str] = field(default_factory=list)  # Tage der letzten Entnahmen
    bestellt: bool = False
    gemeldet: int = 0  # 1 knapp, 2 leer

    def nehmen(self, heute: date) -> None:
        """Einmal verbraucht."""
        self.bestand = round(max(0.0, self.bestand - self.menge), 3)
        self.tage = [*self.tage, heute.isoformat()][-MERKEN:]

    def reicht(self) -> int:
        """So oft noch."""
        return floor(self.bestand / self.menge + 1e-9)

    def leer_am(self, heute: date) -> date | None:
        """Geschätzt, sobald es drei Entnahmen über mindestens eine Woche gibt."""
        if len(self.tage) < 3 or (tage := (heute - date.fromisoformat(self.tage[0])).days) < 7:
            return None
        return heute + timedelta(days=min(3650, ceil(self.reicht() * tage / len(self.tage))))

    @property
    def stufe(self) -> int:
        """0 gut, 1 knapp, 2 leer."""
        r = self.reicht()
        return 2 if r < 1 else 1 if r <= self.knapp_ab else 0

    def melden(self) -> str | None:
        """Jede Stufe einmal."""
        s, alt = self.stufe, self.gemeldet
        self.gemeldet = s
        return {1: "knapp", 2: "leer"}[s] if s > alt else None


@dataclass
class Pflege:
    """Steht nach so vielen Durchgängen an."""

    nach: int
    gezaehlt: int = 0
    zuletzt: str | None = None
    gemeldet: str | None = None

    def nehmen(self, heute: date) -> None:
        """Ein Durchgang mehr."""
        self.gezaehlt += 1

    def noch(self) -> int:
        """Bis dahin."""
        return max(0, self.nach - self.gezaehlt)

    def erledigt(self, heute: date) -> None:
        """Von vorn zählen."""
        self.gezaehlt, self.zuletzt, self.gemeldet = 0, heute.isoformat(), None

    def melden(self, heute: date) -> str | None:
        """Sofort, danach jede Woche."""
        if self.noch():
            self.gemeldet = None
            return None
        if self.gemeldet and (heute - date.fromisoformat(self.gemeldet)).days < 7:
            return None
        self.gemeldet = heute.isoformat()
        return "faellig"
