import unittest
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from dsar_sla import (
    ControllerRegime,
    DsarRightType,
    calculate_dsar_sla,
)


class DsarSlaTest(unittest.TestCase):
    # Mesmo instante usado em tests/dsar-and-minors.test.ts.
    t0 = datetime(2026, 11, 9, 10, 0, tzinfo=timezone.utc)

    def test_distinguishes_standard_from_atpp(self):
        # Mesmo caso do TypeScript: SLAs padrão vs. ATPP
        # (Res. CD/ANPD nº 2/2022, Arts. 14, III e 15).
        std_simplified = calculate_dsar_sla(
            DsarRightType.CONFIRMATION_SIMPLIFIED, ControllerRegime.STANDARD, self.t0
        )
        self.assertTrue(std_simplified.immediate)
        self.assertEqual(std_simplified.max_calendar_days, 0)
        self.assertEqual(std_simplified.deadline_at, self.t0)
        self.assertEqual(std_simplified.normative_basis, "LGPD Art. 19, I")

        atpp_simplified = calculate_dsar_sla(
            DsarRightType.CONFIRMATION_SIMPLIFIED, ControllerRegime.ATPP, self.t0
        )
        self.assertFalse(atpp_simplified.immediate)
        self.assertEqual(atpp_simplified.max_calendar_days, 15)
        self.assertEqual(atpp_simplified.deadline_at, self.t0 + timedelta(days=15))
        self.assertTrue(
            atpp_simplified.normative_basis.endswith(
                "Res. CD/ANPD nº 2/2022, Art. 15"
            )
        )

        std_complete = calculate_dsar_sla(
            DsarRightType.ACCESS_COMPLETE, ControllerRegime.STANDARD, self.t0
        )
        self.assertEqual(std_complete.max_calendar_days, 15)
        self.assertEqual(std_complete.deadline_at, self.t0 + timedelta(days=15))
        self.assertEqual(std_complete.normative_basis, "LGPD Art. 19, II")

        atpp_complete = calculate_dsar_sla(
            DsarRightType.ACCESS_COMPLETE, ControllerRegime.ATPP, self.t0
        )
        self.assertEqual(atpp_complete.max_calendar_days, 30)
        self.assertEqual(atpp_complete.deadline_at, self.t0 + timedelta(days=30))
        self.assertTrue(
            atpp_complete.normative_basis.endswith(
                "Res. CD/ANPD nº 2/2022, Art. 14, III"
            )
        )

        revoke = calculate_dsar_sla(
            DsarRightType.CONSENT_REVOCATION, ControllerRegime.ATPP, self.t0
        )
        self.assertTrue(revoke.immediate)

    def test_access_simplified_follows_confirmation_simplified(self):
        std = calculate_dsar_sla("ACCESS_SIMPLIFIED", "STANDARD", self.t0)
        self.assertTrue(std.immediate)
        self.assertEqual(std.max_calendar_days, 0)

        atpp = calculate_dsar_sla("ACCESS_SIMPLIFIED", "ATPP", self.t0)
        self.assertFalse(atpp.immediate)
        self.assertEqual(atpp.max_calendar_days, 15)
        self.assertEqual(
            atpp.normative_basis,
            "LGPD Art. 19, I c/c Res. CD/ANPD nº 2/2022, Art. 15",
        )

    def test_immediate_rights_in_both_regimes(self):
        expected_basis = {
            DsarRightType.NON_CONSENT_INFO: "LGPD Art. 18, VIII",
            DsarRightType.CONSENT_REVOCATION: "LGPD Art. 8º, § 5º e Art. 18, IX",
        }
        for right, basis in expected_basis.items():
            for regime in ControllerRegime:
                with self.subTest(right=right, regime=regime):
                    result = calculate_dsar_sla(right, regime, self.t0)
                    self.assertTrue(result.immediate)
                    self.assertEqual(result.max_calendar_days, 0)
                    self.assertEqual(result.deadline_at, self.t0)
                    self.assertEqual(result.normative_basis, basis)

    def test_other_rights_double_for_atpp(self):
        others = [
            DsarRightType.CORRECTION,
            DsarRightType.ANONYMIZATION_BLOCKING_EXCESSIVE,
            DsarRightType.PORTABILITY,
            DsarRightType.ERASURE_CONSENT,
            DsarRightType.SHARING_INFO,
            DsarRightType.AUTOMATED_DECISION_REVIEW,
        ]
        for right in others:
            with self.subTest(right=right):
                std = calculate_dsar_sla(right, ControllerRegime.STANDARD, self.t0)
                self.assertFalse(std.immediate)
                self.assertEqual(std.max_calendar_days, 15)
                self.assertEqual(std.deadline_at, self.t0 + timedelta(days=15))
                self.assertEqual(std.normative_basis, "LGPD Art. 19, II")

                atpp = calculate_dsar_sla(right, ControllerRegime.ATPP, self.t0)
                self.assertFalse(atpp.immediate)
                self.assertEqual(atpp.max_calendar_days, 30)
                self.assertEqual(atpp.deadline_at, self.t0 + timedelta(days=30))
                self.assertEqual(
                    atpp.normative_basis,
                    "LGPD Art. 18 c/c Res. CD/ANPD nº 2/2022, Art. 14, I",
                )

    def test_accepts_typescript_string_values(self):
        result = calculate_dsar_sla("ACCESS_COMPLETE", "ATPP", self.t0)
        self.assertEqual(result.max_calendar_days, 30)

    def test_rejects_unknown_values(self):
        with self.assertRaises(ValueError):
            calculate_dsar_sla("UNKNOWN_RIGHT", ControllerRegime.STANDARD, self.t0)
        with self.assertRaises(ValueError):
            calculate_dsar_sla(
                DsarRightType.ACCESS_COMPLETE, "UNKNOWN_REGIME", self.t0
            )
        with self.assertRaises(ValueError):
            calculate_dsar_sla(
                DsarRightType.ACCESS_COMPLETE,
                ControllerRegime.STANDARD,
                "2026-11-09T10:00:00Z",
            )



    def test_prazo_nao_desloca_no_horario_de_verao(self):
        # 2018-11-03 12:00 em São Paulo (UTC-3); o horário de verão
        # começou em 2018-11-04. O TS soma ms absolutos, então o
        # deadline cai às 13:00 locais (UTC-2), não às 12:00.
        sp = ZoneInfo("America/Sao_Paulo")
        requested = datetime(2018, 11, 3, 12, 0, tzinfo=sp)
        result = calculate_dsar_sla("ACCESS_COMPLETE", "STANDARD", requested)
        self.assertEqual(
            result.deadline_at.astimezone(timezone.utc),
            datetime(2018, 11, 18, 15, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(result.deadline_at.hour, 13)

if __name__ == "__main__":
    unittest.main()
