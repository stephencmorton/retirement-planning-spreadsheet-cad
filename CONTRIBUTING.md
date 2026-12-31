# Contributor Information

## Updating Data for a new tax year

(The spreadsheet already adjusts many tax values for inflation, so a full update is usually not needed every year. Review the tables every few years and re-hardcode the latest values when tax rates, brackets, credits, or plan limits have changed enough that CPI indexing no longer represents them.)

Review and update where needed
- Tax Rates HR29:IH64
  - Check official government sources for changes not represented by CPI. The current tax-table baseline is 2025.
  - Ontario surtax requires special pre-calculation to figure out what the *real* brackets and rates are.
  - Federal Tax Multiplier (quebec)
  - The provincial interpolation helper is HQ150:HS158; verify it if a schedule needs more lookup points.
- LIF Withdrawal Table - Note: Provincial groupings may change in which case HQ64:IH64 will change.
  - e.g. https://ca.rbcwealthmanagement.com/documents/260163/0/2025+Registered+Plan+Minimums+and+Maximums.pdf/77d85cc5-f05f-40d2-b1ca-ed4b6069f52d
- RRIF Table
- RRSP/TFSA Table
  - Refresh published RRSP limits when they are available; later years in the workbook are CPI projections.
  - https://www.canada.ca/en/revenue-agency/services/tax/individuals/topics/tax-free-savings-account/contributions.html
  - https://www.td.com/ca/en/personal-banking/personal-investing/learn/rrsp-contribution-limit-rules
- Dividend Tax Credit Rules
  - https://www.taxtips.ca/dtc/eligible-dividends/eligible-dividend-tax-credit-rates.htm
- Other Stuff HR66:HR83
- Age Amounts
  - https://www.taxtips.ca/filing/age-amount-tax-credit.htm

- **Update** the corresponding tables in Person2 and check that they match Person1.

After changing data, run the regression checks from the repository root:

```sh
python3 -m pip install -r tests/requirements.txt
python3 -m unittest discover -s tests -v
```

## Submitting Contributions

Due to macro security concerns, I'm very cautious of accepting contributions. You can submit an xlsm file, but you will need to identify which cell ranges you've changed and I will examine the contributions and copy-paste them into the existing spreadsheet as a way of accepting the contribution. (I will not simply accept a Merge Request with a spreadsheet you supply.)
