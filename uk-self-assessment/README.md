# UK Self Assessment Tax Return Skill

A Claude Code skill that reads your tax documents, extracts income data, calculates your UK tax liability, and produces a complete Self Assessment return summary ready for HMRC filing.

## What It Does

1. **Scans your repository** for tax documents (P60s, bank statements, dividend vouchers, rental accounts, capital gains reports, etc.)
2. **Reads and extracts data** from PDFs, images, CSVs, and spreadsheets
3. **Asks clarifying questions** about personal circumstances (marriage allowance, student loans, child benefit, etc.)
4. **Calculates your tax** including income tax, National Insurance, student loan repayments, Capital Gains Tax, and High Income Child Benefit Charge
5. **Produces a complete return summary** with SA form box references and a detailed calculation breakdown
6. **Prints headline numbers** so you can see at a glance what you owe

## Supported Tax Years

- 2024/25 (6 April 2024 - 5 April 2025)
- 2025/26 (6 April 2025 - 5 April 2026)

## Income Types Covered

- Employment income (P60/P45)
- Benefits in kind (P11D)
- Self-employment profits
- Savings interest
- UK dividends
- UK rental income (with mortgage interest tax reducer)
- Capital gains (shares, property, crypto)
- Pension contributions (higher rate relief)
- Gift Aid donations

## Installation

### Claude Code (local skill)

```bash
# Copy to your Claude Code skills directory
cp -r uk-self-assessment ~/.claude/skills/uk-self-assessment

# Or symlink it
ln -s /path/to/uk-self-assessment ~/.claude/skills/uk-self-assessment
```

Then invoke with `/uk-self-assessment` in Claude Code.

### Claude Code Plugin (from GitHub)

```
/plugin install uk-self-assessment@your-marketplace
```

## Usage

1. Create a directory for your tax documents (e.g., `documents/`, `tax/`)
2. Add your P60, bank statements, dividend vouchers, rental accounts, etc.
3. Run `/uk-self-assessment` in Claude Code
4. Answer the clarifying questions about your personal circumstances
5. Review the extracted figures and confirm
6. Get your tax calculation and return summary

## Example

```
/uk-self-assessment
```

The skill will:
- Find your P60 showing £65,000 gross pay and £13,432 tax deducted
- Read your bank's annual interest summary showing £850 interest
- Extract £3,200 in dividends from your share dealing statements
- Calculate your rental profit from letting agent statements
- Ask about student loans, marriage allowance, etc.
- Run the tax calculator and show you exactly what you owe

## Tax Calculator

The `scripts/tax-calculator.py` script can also be used standalone:

```bash
echo '{
  "tax_year": "2024-25",
  "employment": [{"gross_pay": 45000, "tax_deducted": 6486}],
  "savings_interest": 200
}' | python3 scripts/tax-calculator.py
```

It accepts JSON input with income/deduction data and outputs a complete tax breakdown as JSON.

## Files Produced

- `tax-return-summary.md` — Complete return with SA form box references
- `tax-calculation-breakdown.md` — Detailed calculation showing how each figure was derived

## Disclaimer

This skill provides tax calculations for informational purposes only. It is not a substitute for professional tax advice. Always verify figures before submitting your return to HMRC.

## License

Apache 2.0 — see [LICENSE.txt](LICENSE.txt)
