"""Cálculo de prazos DSAR compatível com dsar-sla.ts (Python 3.10+, só stdlib).

Espelha ``calculateDsarSla`` do TypeScript, com os mesmos prazos e as
mesmas citações normativas:

- Controlador padrão: formato simplificado = imediato (LGPD, Art. 19, I);
  declaração completa = até 15 dias corridos da requisição (Art. 19, II).
- Agente de tratamento de pequeno porte (ATPP, Res. CD/ANPD nº 2/2022):
  declaração simplificada = até 15 dias (Art. 15);
  declaração completa = até 30 dias (prazo em dobro do Art. 14, III);
  demais solicitações do Art. 18 = prazo em dobro (Art. 14, I).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum


class ControllerRegime(Enum):
    STANDARD = "STANDARD"
    ATPP = "ATPP"


class DsarRightType(Enum):
    CONFIRMATION_SIMPLIFIED = "CONFIRMATION_SIMPLIFIED"  # Art. 18, I + Art. 19, I
    ACCESS_SIMPLIFIED = "ACCESS_SIMPLIFIED"  # Art. 18, II + Art. 19, I
    ACCESS_COMPLETE = "ACCESS_COMPLETE"  # Art. 18, II + Art. 19, II
    CORRECTION = "CORRECTION"  # Art. 18, III
    ANONYMIZATION_BLOCKING_EXCESSIVE = "ANONYMIZATION_BLOCKING_EXCESSIVE"  # Art. 18, IV
    PORTABILITY = "PORTABILITY"  # Art. 18, V
    ERASURE_CONSENT = "ERASURE_CONSENT"  # Art. 18, VI
    SHARING_INFO = "SHARING_INFO"  # Art. 18, VII
    NON_CONSENT_INFO = "NON_CONSENT_INFO"  # Art. 18, VIII
    CONSENT_REVOCATION = "CONSENT_REVOCATION"  # Art. 18, IX + Art. 8º, § 5º
    AUTOMATED_DECISION_REVIEW = "AUTOMATED_DECISION_REVIEW"  # Art. 20


@dataclass(frozen=True)
class DsarSlaResult:
    immediate: bool
    max_calendar_days: int
    deadline_at: datetime
    normative_basis: str


def _coerce_right(right: DsarRightType | str) -> DsarRightType:
    if isinstance(right, DsarRightType):
        return right
    try:
        return DsarRightType(right)
    except ValueError:
        raise ValueError(f"Direito DSAR desconhecido: {right!r}") from None


def _coerce_regime(regime: ControllerRegime | str) -> ControllerRegime:
    if isinstance(regime, ControllerRegime):
        return regime
    try:
        return ControllerRegime(regime)
    except ValueError:
        raise ValueError(f"Regime de controlador desconhecido: {regime!r}") from None


def _add_calendar_days(moment: datetime, days: int) -> datetime:
    """Soma dias como o TypeScript (``getTime() + dias * MS_PER_DAY``).

    Aritmética absoluta em UTC para o prazo não deslocar em transições
    de horário de verão; datetimes naive somam direto.
    """
    if moment.tzinfo is None:
        return moment + timedelta(days=days)
    return (moment.astimezone(timezone.utc) + timedelta(days=days)).astimezone(moment.tzinfo)


def calculate_dsar_sla(
    right: DsarRightType | str,
    regime: ControllerRegime | str,
    requested_at: datetime,
) -> DsarSlaResult:
    """Calcula o prazo normativo de resposta a requisições de titulares (DSAR).

    ``right`` e ``regime`` aceitam os enums acima ou os mesmos valores em
    texto usados pelo TypeScript (ex.: ``"ACCESS_COMPLETE"``, ``"ATPP"``).
    """
    right = _coerce_right(right)
    regime = _coerce_regime(regime)
    if not isinstance(requested_at, datetime):
        raise ValueError("requested_at deve ser um datetime")

    if right in (DsarRightType.CONFIRMATION_SIMPLIFIED, DsarRightType.ACCESS_SIMPLIFIED):
        if regime is ControllerRegime.ATPP:
            return DsarSlaResult(
                immediate=False,
                max_calendar_days=15,
                deadline_at=_add_calendar_days(requested_at, 15),
                normative_basis="LGPD Art. 19, I c/c Res. CD/ANPD nº 2/2022, Art. 15",
            )
        return DsarSlaResult(
            immediate=True,
            max_calendar_days=0,
            deadline_at=requested_at,
            normative_basis="LGPD Art. 19, I",
        )

    if right in (DsarRightType.NON_CONSENT_INFO, DsarRightType.CONSENT_REVOCATION):
        return DsarSlaResult(
            immediate=True,
            max_calendar_days=0,
            deadline_at=requested_at,
            normative_basis=(
                "LGPD Art. 8º, § 5º e Art. 18, IX"
                if right is DsarRightType.CONSENT_REVOCATION
                else "LGPD Art. 18, VIII"
            ),
        )

    base_days = 15
    max_calendar_days = base_days * 2 if regime is ControllerRegime.ATPP else base_days
    if regime is ControllerRegime.ATPP:
        normative_basis = (
            "LGPD Art. 19, II c/c Res. CD/ANPD nº 2/2022, Art. 14, III"
            if right is DsarRightType.ACCESS_COMPLETE
            else "LGPD Art. 18 c/c Res. CD/ANPD nº 2/2022, Art. 14, I"
        )
    else:
        normative_basis = "LGPD Art. 19, II"
    return DsarSlaResult(
        immediate=False,
        max_calendar_days=max_calendar_days,
        deadline_at=_add_calendar_days(requested_at, max_calendar_days),
        normative_basis=normative_basis,
    )
