#!/usr/bin/env python3
"""Tests for UK Self Assessment Tax Calculator."""

import json
import importlib.util
import os
import pytest

# Load tax_calculator from the same directory regardless of sys.path
_spec = importlib.util.spec_from_file_location(
    "tax_calculator",
    os.path.join(os.path.dirname(__file__), "tax-calculator.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

calculate_personal_allowance = _mod.calculate_personal_allowance
calculate_income_tax = _mod.calculate_income_tax
calculate_nic_class4 = _mod.calculate_nic_class4
calculate_student_loan = _mod.calculate_student_loan
calculate_cgt = _mod.calculate_cgt
calculate_child_benefit_charge = _mod.calculate_child_benefit_charge
calculate_payment_on_account = _mod.calculate_payment_on_account
calculate_tax = _mod.calculate_tax
TAX_RATES = _mod.TAX_RATES

RATES_2024 = TAX_RATES["2024-25"]
RATES_2025 = TAX_RATES["2025-26"]


# ─── Personal Allowance ─────────────────────────────────────────────────────

class TestPersonalAllowance:
    def test_standard_pa(self):
        assert calculate_personal_allowance(50000, RATES_2024) == 12570

    def test_pa_no_taper_at_threshold(self):
        assert calculate_personal_allowance(100000, RATES_2024) == 12570

    def test_pa_taper_starts_above_100k(self):
        # £110k: excess = £10k, reduction = £5k, PA = £7,570
        assert calculate_personal_allowance(110000, RATES_2024) == 7570

    def test_pa_taper_to_zero(self):
        # £125,140+: PA = 0
        assert calculate_personal_allowance(125140, RATES_2024) == 0
        assert calculate_personal_allowance(150000, RATES_2024) == 0

    def test_pa_taper_exact_elimination(self):
        # PA eliminated at exactly £125,140
        pa = calculate_personal_allowance(125140, RATES_2024)
        assert pa == 0

    def test_blind_persons_allowance(self):
        pa = calculate_personal_allowance(50000, RATES_2024, blind=True)
        assert pa == 12570 + 2870

    def test_blind_persons_allowance_2025(self):
        pa = calculate_personal_allowance(50000, RATES_2025, blind=True)
        assert pa == 12570 + 3070

    def test_marriage_allowance_received(self):
        pa = calculate_personal_allowance(30000, RATES_2024, marriage_allowance_received=True)
        assert pa == 12570 + 1260

    def test_marriage_allowance_given(self):
        pa = calculate_personal_allowance(30000, RATES_2024, marriage_allowance_given=True)
        assert pa == 12570 - 1260

    def test_pa_taper_with_blind(self):
        # Blind PA is added before taper; taper can reduce below blind amount
        pa = calculate_personal_allowance(130000, RATES_2024, blind=True)
        # excess = 30000, reduction = 15000, PA = 12570 + 2870 - 15000 = 440
        assert pa == 440

    def test_pa_cannot_go_negative(self):
        pa = calculate_personal_allowance(200000, RATES_2024)
        assert pa == 0


# ─── Income Tax ──────────────────────────────────────────────────────────────

class TestIncomeTax:
    def test_basic_rate_only(self):
        result = calculate_income_tax(30000, 0, 0, RATES_2024, 12570)
        assert result["taxable_non_savings"] == 17430
        assert result["non_savings_tax"] == pytest.approx(3486.0)
        assert result["non_savings_breakdown"]["basic_rate"] == 17430

    def test_basic_and_higher_rate(self):
        result = calculate_income_tax(70000, 0, 0, RATES_2024, 12570)
        taxable = 57430
        basic = 37700
        higher = taxable - basic  # 19730
        expected = basic * 0.20 + higher * 0.40
        assert result["non_savings_tax"] == pytest.approx(expected)

    def test_all_three_bands(self):
        result = calculate_income_tax(150000, 0, 0, RATES_2024, 0)
        # PA = 0 (tapered), basic = 37700, higher = 87440, additional = 24860
        assert result["non_savings_breakdown"]["basic_rate"] == pytest.approx(37700)
        assert result["non_savings_breakdown"]["higher_rate"] == pytest.approx(87440)
        assert result["non_savings_breakdown"]["additional_rate"] == pytest.approx(24860)
        expected = 37700 * 0.20 + 87440 * 0.40 + 24860 * 0.45
        assert result["non_savings_tax"] == pytest.approx(expected)

    def test_pa_taper_widens_higher_band(self):
        """When PA is tapered to £1,070, higher band should be wider than standard."""
        # Income £120k, PA = £1,070
        result = calculate_income_tax(120000, 0, 0, RATES_2024, 1070)
        # Taxable = 118930, basic = 37700, higher = 125140-1070-37700 = 86370
        # 118930 - 37700 = 81230 < 86370, so all remaining is higher rate
        assert result["non_savings_breakdown"]["higher_rate"] == pytest.approx(81230)
        assert result["non_savings_breakdown"]["additional_rate"] == pytest.approx(0)

    def test_pa_zero_widens_higher_band(self):
        """When PA is zero, higher band = 125140 - 0 - 37700 = 87440."""
        result = calculate_income_tax(150000, 0, 0, RATES_2024, 0)
        assert result["non_savings_breakdown"]["higher_rate"] == pytest.approx(87440)

    def test_savings_psa_basic_rate_taxpayer(self):
        result = calculate_income_tax(30000, 800, 0, RATES_2024, 12570)
        # PSA = £1,000 for basic rate taxpayer; £800 fully covered
        assert result["savings_tax"] == pytest.approx(0)

    def test_savings_psa_higher_rate_taxpayer(self):
        result = calculate_income_tax(60000, 800, 0, RATES_2024, 12570)
        # PSA = £500 for higher rate; £300 taxed at higher rate
        assert result["savings_tax"] == pytest.approx(300 * 0.40)

    def test_savings_psa_additional_rate_taxpayer(self):
        result = calculate_income_tax(160000, 1000, 0, RATES_2024, 0)
        # PSA = £0 for additional rate; all savings taxed
        assert result["savings_tax"] == pytest.approx(1000 * 0.45)

    def test_savings_starting_rate(self):
        # Non-savings taxable = 0, so full £5,000 starting rate available
        result = calculate_income_tax(12570, 4000, 0, RATES_2024, 12570)
        # All £4k covered by starting rate (0%)
        assert result["savings_tax"] == pytest.approx(0)

    def test_savings_starting_rate_reduced(self):
        # Non-savings taxable = £2,000, starting rate reduced to £3,000
        result = calculate_income_tax(14570, 4000, 0, RATES_2024, 12570)
        # Starting rate: £3,000 at 0%, PSA: £1,000 at 0%, remaining: £0
        assert result["savings_tax"] == pytest.approx(0)

    def test_dividend_allowance(self):
        result = calculate_income_tax(30000, 0, 400, RATES_2024, 12570)
        # £400 < £500 allowance → no tax
        assert result["dividend_tax"] == pytest.approx(0)

    def test_dividend_basic_rate(self):
        result = calculate_income_tax(30000, 0, 3000, RATES_2024, 12570)
        # Allowance: £500 at 0%, remaining £2500 at basic dividend rate (8.75%)
        assert result["dividend_tax"] == pytest.approx(2500 * 0.0875)

    def test_dividend_higher_rate(self):
        result = calculate_income_tax(80000, 0, 5000, RATES_2024, 12570)
        # All dividends in higher band; allowance £500, remaining £4500 at 33.75%
        assert result["dividend_tax"] == pytest.approx(4500 * 0.3375)

    def test_dividend_additional_rate(self):
        result = calculate_income_tax(160000, 0, 5000, RATES_2024, 0)
        # All in additional band; £500 allowance, £4500 at 39.35%
        assert result["dividend_tax"] == pytest.approx(4500 * 0.3935)

    def test_pension_extends_basic_band(self):
        # £60k income, £5k pension contribution extends basic band by £5k
        result_no_pension = calculate_income_tax(60000, 0, 0, RATES_2024, 12570, 0)
        result_pension = calculate_income_tax(60000, 0, 0, RATES_2024, 12570, 5000)
        # With pension: basic band = 42700, so less income at higher rate
        assert result_pension["non_savings_tax"] < result_no_pension["non_savings_tax"]
        # Difference should be £5,000 * (40% - 20%) = £1,000
        assert result_no_pension["non_savings_tax"] - result_pension["non_savings_tax"] == pytest.approx(1000)

    def test_pa_applied_to_non_savings_first(self):
        # PA should absorb non-savings before savings
        result = calculate_income_tax(10000, 5000, 0, RATES_2024, 12570)
        assert result["taxable_non_savings"] == 0
        assert result["taxable_savings"] == pytest.approx(2430)

    def test_zero_income(self):
        result = calculate_income_tax(0, 0, 0, RATES_2024, 12570)
        assert result["total_income_tax"] == 0

    def test_psa_correct_for_tapered_pa(self):
        """Someone earning £123k should be higher rate (not additional) and get £500 PSA."""
        pa = calculate_personal_allowance(123000, RATES_2024)
        result = calculate_income_tax(120000, 3000, 0, RATES_2024, pa)
        # Total taxable = 120000 - 1070 + 3000 = 121930
        # Higher rate band width = 125140 - 1070 - 37700 = 86370
        # Basic + higher = 37700 + 86370 = 124070 > 121930
        # So taxpayer is higher rate → PSA = £500
        assert result["savings_breakdown"]["psa_0pc"] == pytest.approx(500)


# ─── NIC Class 4 ─────────────────────────────────────────────────────────────

class TestNICClass4:
    def test_below_threshold(self):
        result = calculate_nic_class4(10000, RATES_2024)
        assert result["class4_nic"] == 0

    def test_at_threshold(self):
        result = calculate_nic_class4(12570, RATES_2024)
        assert result["class4_nic"] == 0

    def test_main_rate_only(self):
        result = calculate_nic_class4(40000, RATES_2024)
        expected = (40000 - 12570) * 0.06
        assert result["class4_nic"] == pytest.approx(expected)

    def test_main_and_additional(self):
        result = calculate_nic_class4(60000, RATES_2024)
        main = (50270 - 12570) * 0.06
        additional = (60000 - 50270) * 0.02
        assert result["class4_nic"] == pytest.approx(main + additional)


# ─── Student Loans ───────────────────────────────────────────────────────────

class TestStudentLoans:
    def test_plan1(self):
        result = calculate_student_loan(40000, ["plan1"], RATES_2024)
        expected = (40000 - 22015) * 0.09
        assert result["plan1"]["repayment"] == pytest.approx(expected)

    def test_plan2(self):
        result = calculate_student_loan(40000, ["plan2"], RATES_2024)
        expected = (40000 - 27295) * 0.09
        assert result["plan2"]["repayment"] == pytest.approx(expected)

    def test_plan4(self):
        result = calculate_student_loan(40000, ["plan4"], RATES_2024)
        expected = (40000 - 27660) * 0.09
        assert result["plan4"]["repayment"] == pytest.approx(expected)

    def test_postgrad(self):
        result = calculate_student_loan(40000, ["postgraduate"], RATES_2024)
        expected = (40000 - 21000) * 0.06
        assert result["postgraduate"]["repayment"] == pytest.approx(expected)

    def test_multiple_plans(self):
        result = calculate_student_loan(40000, ["plan2", "postgraduate"], RATES_2024)
        plan2 = (40000 - 27295) * 0.09
        pg = (40000 - 21000) * 0.06
        assert result["total_student_loan"] == pytest.approx(plan2 + pg)

    def test_below_threshold(self):
        result = calculate_student_loan(20000, ["plan2"], RATES_2024)
        assert result["plan2"]["repayment"] == 0

    def test_empty_plans(self):
        result = calculate_student_loan(40000, [], RATES_2024)
        assert result["total_student_loan"] == 0

    def test_plan5(self):
        result = calculate_student_loan(40000, ["plan5"], RATES_2024)
        expected = (40000 - 25000) * 0.09
        assert result["plan5"]["repayment"] == pytest.approx(expected)

    def test_2025_thresholds(self):
        result = calculate_student_loan(40000, ["plan1"], RATES_2025)
        expected = (40000 - 26065) * 0.09
        assert result["plan1"]["repayment"] == pytest.approx(expected)


# ─── Capital Gains Tax ───────────────────────────────────────────────────────

class TestCGT:
    def test_below_annual_exempt(self):
        gains = [{"proceeds": 5000, "cost": 3000, "type": "shares"}]
        result = calculate_cgt(gains, RATES_2024, 10000)
        assert result["cgt_due"] == 0

    def test_basic_rate_cgt(self):
        gains = [{"proceeds": 20000, "cost": 5000, "type": "shares"}]
        result = calculate_cgt(gains, RATES_2024, 20000)
        # Gain = 15000, AEA = 3000, taxable = 12000, all in basic band
        assert result["cgt_due"] == pytest.approx(12000 * 0.18)

    def test_higher_rate_cgt(self):
        gains = [{"proceeds": 20000, "cost": 5000, "type": "shares"}]
        result = calculate_cgt(gains, RATES_2024, 0)
        # No basic band remaining, all at higher rate
        assert result["cgt_due"] == pytest.approx(12000 * 0.24)

    def test_split_basic_higher_cgt(self):
        gains = [{"proceeds": 20000, "cost": 5000, "type": "shares"}]
        result = calculate_cgt(gains, RATES_2024, 5000)
        # 5000 at basic (18%), 7000 at higher (24%)
        assert result["cgt_due"] == pytest.approx(5000 * 0.18 + 7000 * 0.24)

    def test_badr_rate(self):
        gains = [{"proceeds": 50000, "cost": 10000, "type": "shares", "badr": True}]
        result = calculate_cgt(gains, RATES_2024, 20000)
        # Gain = 40000, AEA = 3000, taxable = 37000, all at BADR rate
        assert result["cgt_due"] == pytest.approx(37000 * 0.10)

    def test_badr_rate_2025(self):
        gains = [{"proceeds": 50000, "cost": 10000, "type": "shares", "badr": True}]
        result = calculate_cgt(gains, RATES_2025, 20000)
        assert result["cgt_due"] == pytest.approx(37000 * 0.14)

    def test_losses_offset_gains(self):
        gains = [
            {"proceeds": 20000, "cost": 5000, "type": "shares"},
            {"proceeds": 3000, "cost": 8000, "type": "shares"},
        ]
        result = calculate_cgt(gains, RATES_2024, 20000)
        # Gain = 15000, loss = 5000, net = 10000, AEA = 3000, taxable = 7000
        assert result["net_gains"] == pytest.approx(10000)
        assert result["taxable_gains"] == pytest.approx(7000)

    def test_empty_gains(self):
        result = calculate_cgt([], RATES_2024, 20000)
        assert result["cgt_due"] == 0


# ─── Child Benefit Charge ────────────────────────────────────────────────────

class TestChildBenefitCharge:
    def test_below_threshold(self):
        result = calculate_child_benefit_charge(55000, 2, RATES_2024)
        assert result["charge"] == 0

    def test_at_threshold(self):
        result = calculate_child_benefit_charge(60000, 2, RATES_2024)
        assert result["charge"] == 0

    def test_partial_clawback(self):
        result = calculate_child_benefit_charge(70000, 1, RATES_2024)
        # excess = 10000, percentage = 10000/200 = 50%
        assert result["percentage_clawed_back"] == 50.0
        assert result["charge"] == pytest.approx(1331.20 * 0.50)

    def test_full_clawback(self):
        result = calculate_child_benefit_charge(80000, 2, RATES_2024)
        benefit = 1331.20 + 881.40
        assert result["charge"] == pytest.approx(benefit)
        assert result["percentage_clawed_back"] == 100

    def test_above_full_clawback(self):
        result = calculate_child_benefit_charge(100000, 1, RATES_2024)
        assert result["percentage_clawed_back"] == 100
        assert result["charge"] == pytest.approx(1331.20)

    def test_no_children(self):
        result = calculate_child_benefit_charge(70000, 0, RATES_2024)
        assert result["charge"] == 0

    def test_2025_rates(self):
        result = calculate_child_benefit_charge(80000, 2, RATES_2025)
        benefit = 1354.60 + 897.00
        assert result["charge"] == pytest.approx(benefit)


# ─── Payment on Account ──────────────────────────────────────────────────────

class TestPaymentOnAccount:
    def test_below_threshold(self):
        result = calculate_payment_on_account(900, 0)
        assert result["poa_required"] is False

    def test_at_threshold(self):
        result = calculate_payment_on_account(1000, 0)
        assert result["poa_required"] is False

    def test_required_no_paye(self):
        result = calculate_payment_on_account(5000, 0)
        assert result["poa_required"] is True
        assert result["each_payment"] == pytest.approx(2500)

    def test_not_required_80pc_at_source(self):
        # £10,000 total, £8,500 from PAYE = 85% → no POA
        result = calculate_payment_on_account(10000, 8500)
        assert result["poa_required"] is False

    def test_required_under_80pc_at_source(self):
        # £10,000 total, £7,000 from PAYE = 70% → POA required
        # Net liability = £3,000, each POA = £1,500
        result = calculate_payment_on_account(10000, 7000)
        assert result["poa_required"] is True
        assert result["each_payment"] == pytest.approx(1500)

    def test_exactly_80pc(self):
        result = calculate_payment_on_account(10000, 8000)
        assert result["poa_required"] is False


# ─── Full Calculator Integration ─────────────────────────────────────────────

class TestCalculateTax:
    def test_basic_employed(self):
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 45000, "tax_deducted": 6486}],
            "savings_interest": 200,
        }
        result = calculate_tax(data)
        assert result["headline"]["amount_owed"] == pytest.approx(0, abs=1)

    def test_higher_earner_with_dividends_and_rental(self):
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 85000, "tax_deducted": 23432}],
            "dividends": 5000,
            "rental": {"profit": 2000, "finance_costs": 1500},
        }
        result = calculate_tax(data)
        assert result["headline"]["total_income"] == 92000
        assert result["tax_reducers"]["finance_cost_reducer"] == pytest.approx(300)
        # Should owe a small amount (dividend + rental not covered by PAYE)
        assert result["headline"]["amount_owed"] > 0

    def test_self_employed_with_student_loan(self):
        data = {
            "tax_year": "2024-25",
            "self_employment": [{"profit": 60000}],
            "pension": {"personal_gross": 5000},
            "student_loan_plans": ["plan2"],
        }
        result = calculate_tax(data)
        assert result["national_insurance"]["class4_nic"] > 0
        assert result["student_loans"]["total_student_loan"] > 0
        assert result["headline"]["amount_owed"] > 0

    def test_pa_taper_scenario(self):
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 120000, "tax_deducted": 35432}],
            "savings_interest": 3000,
        }
        result = calculate_tax(data)
        assert result["personal_allowance"] == pytest.approx(1070)
        # Higher band should include all remaining (no additional rate)
        assert result["income_tax"]["non_savings_breakdown"]["additional_rate"] == pytest.approx(0)

    def test_pa_fully_tapered(self):
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 150000, "tax_deducted": 50000}],
        }
        result = calculate_tax(data)
        assert result["personal_allowance"] == 0
        # Higher rate band should be 87440 (not 74870)
        assert result["income_tax"]["non_savings_breakdown"]["higher_rate"] == pytest.approx(87440)
        assert result["income_tax"]["non_savings_breakdown"]["additional_rate"] == pytest.approx(24860)

    def test_poa_not_required_high_paye(self):
        """POA should not be required when >80% of tax is collected via PAYE."""
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 150000, "tax_deducted": 50000}],
            "child_benefit": {"num_children": 2},
        }
        result = calculate_tax(data)
        # Total ~55.9k, PAYE 50k = ~89%, so no POA
        assert result["payment_on_account"]["poa_required"] is False

    def test_cgt_with_remaining_basic_band(self):
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 40000, "tax_deducted": 5486}],
            "capital_gains": [{"proceeds": 20000, "cost": 5000, "type": "shares"}],
        }
        result = calculate_tax(data)
        assert result["capital_gains_tax"]["cgt_due"] > 0
        assert result["capital_gains_tax"]["taxable_gains"] == pytest.approx(12000)

    def test_empty_input(self):
        result = calculate_tax({})
        assert result["headline"]["amount_owed"] == 0
        assert result["headline"]["total_income"] == 0

    def test_unsupported_tax_year(self):
        result = calculate_tax({"tax_year": "2023-24"})
        assert "error" in result

    def test_2025_26_tax_year(self):
        data = {
            "tax_year": "2025-26",
            "employment": [{"gross_pay": 45000, "tax_deducted": 6486}],
        }
        result = calculate_tax(data)
        assert result["tax_year"] == "2025-26"
        assert result["headline"]["total_tax_due"] > 0

    def test_gift_aid_extends_basic_band(self):
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 55000, "tax_deducted": 8632}],
            "gift_aid": 1000,
        }
        result = calculate_tax(data)
        # Gift aid £1000 grossed up to £1250 extends basic band
        # This reduces adjusted net income and extends the band
        result_no_gift = calculate_tax({
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 55000, "tax_deducted": 8632}],
        })
        assert result["income_tax_after_reducers"] < result_no_gift["income_tax_after_reducers"]

    def test_marriage_allowance_reducer(self):
        data = {
            "tax_year": "2024-25",
            "employment": [{"gross_pay": 30000, "tax_deducted": 3486}],
            "marriage_allowance_received": True,
        }
        result = calculate_tax(data)
        assert result["tax_reducers"]["marriage_allowance_reducer"] == pytest.approx(1260 * 0.20)

    def test_multiple_employments(self):
        data = {
            "tax_year": "2024-25",
            "employment": [
                {"gross_pay": 30000, "tax_deducted": 3486},
                {"gross_pay": 15000, "tax_deducted": 3000},
            ],
        }
        result = calculate_tax(data)
        assert result["income_summary"]["employment_gross"] == 45000
        assert result["headline"]["tax_already_paid"] == 6486
