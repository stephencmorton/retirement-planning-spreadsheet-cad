"""Reference checks for RRSP limits and core retirement formulas."""
from __future__ import annotations
import zipfile, xml.etree.ElementTree as ET, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/'Retirement-Forecaster.xlsm'
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def read(book,index):
 with zipfile.ZipFile(book) as z:
  root=ET.fromstring(z.read(f'xl/worksheets/sheet{index}.xml'))
  cells={c.get('r'):c for c in root.findall('.//m:c',NS)}
  def val(ref):
   c=cells.get(ref)
   if c is None:return None
   v=c.find('m:v',NS)
   if v is None or v.text is None:return None
   try:
    n=float(v.text);return int(n) if n.is_integer() else n
   except ValueError:return v.text
  formulas={ref:c.find('m:f',NS) for ref,c in cells.items() if c.find('m:f',NS) is not None}
  return val,formulas,cells

def projected_room(earned,annual_cap,pension_adjustment=0,unused_room=0):
 return max(0,min(.18*earned,annual_cap)-pension_adjustment+unused_room)

class RetirementFormulaTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  value,cls.f,cls.cells=read(BOOK,4)
  cls.v=staticmethod(value)
 def test_published_rrsp_caps(self):
  self.assertEqual(self.v('HK22'),2025);self.assertEqual(self.v('HL22'),32490)
  self.assertEqual(self.v('HK23'),2026);self.assertEqual(self.v('HL23'),33810)
  self.assertEqual(self.v('HK24'),2027);self.assertEqual(self.v('HL24'),35390)
  self.assertEqual(self.v('HK25'),2028);self.assertEqual(self.v('HL25'),36390)
  self.assertEqual(self.v('HL26'),37120)
 def test_future_rrsp_limits_project_from_last_published_cap(self):
  for row in range(26,88):
   self.assertEqual(self.f[f'HL{row}'].text,f'ROUND($HL$25*(1+$B$15)^(HK{row}-$HK$25)/10,0)*10')
 def test_rrsp_room_formulas_link_cap_and_room(self):
  expected={
   'CS7':'OFFSET($HL$7,$D7-$HK$7,0)',
   'CT7':'MAX(0,MIN($HR$76*BB7,CS7))',
   'DB7':'CHOOSE(AZ7,$B$23*(1+$B$16)^(D7-$B$7),0,0,0)',
   'DC7':'CX7',
   'DD7':'IF(E7>=72,0,MAX(0,CT7-DB7-DC7+DF6))',
   'DE7':'MIN(DA7,DD7*$B$56)',
  }
  for ref,formula in expected.items():self.assertEqual(self.f[ref].text,formula)
 def test_rrsp_room_math_for_cap_pension_adjustment_and_carryforward(self):
  self.assertEqual(self.v('HR76'),.18)
  self.assertEqual(projected_room(50000,33810),9000)
  self.assertEqual(projected_room(200000,35390),35390)
  self.assertEqual(projected_room(200000,35390,5000),30390)
  self.assertEqual(projected_room(200000,35390,5000,10000),40390)
 def test_withdrawals_handle_zero_weights_and_cap_account_withdrawals(self):
  self.assertTrue(self.f['GU7'].text.startswith('IF($GT7=0,0.25,'))
  for col in ['GV','GW','GX']:
   self.assertEqual(self.cells[f'{col}7'].find('m:f',NS).get('t'),'shared')
  for ref in ['BW7','BX7','BY7','BZ7']:
   self.assertIn('MIN(',self.f[ref].text)
 def test_account_balances_roll_forward_with_growth_and_withdrawals(self):
  expected={
   'DW8':'DW7+DY7+DX7-DZ7+EL7-FN7',
   'EE8':'EE7+EG7+EF7-EH7-EL7-FO7',
   'EN8':'EN7+EP7+EO7-EQ7-FP7',
   'EU8':'EU7+EW7+EV7-EX7-FQ7',
  }
  for ref,formula in expected.items():self.assertEqual(self.f[ref].text,formula)
 def test_person_sheets_share_rrsp_caps_and_projection_formulas(self):
  v2,f2,_=read(BOOK,5)
  for r in range(22,26):self.assertEqual(v2(f'HL{r}'),self.v(f'HL{r}'))
  for r in range(26,88):self.assertEqual(f2[f'HL{r}'].text,self.f[f'HL{r}'].text)
 def test_taxable_income_and_investment_income_formulas_remain_linked(self):
  expected={
   'Q7':'G7*$AX7*$HX$12','R7':'G7*$AX7*(1+$HX$12)',
   'S7':'R7*$HX$13','T7':'R7*$HX$24',
   'FD7':'EW7*(1-$O7-$P7)','FE7':'EW7*$P7*(1+$HR$69)',
   'FI7':'FH7*$HR$71','FF7':'FE7*$HW$13','FG7':'FE7*$HW$24',
   'CE7':'IF($AZ7=3,0,BI7-BH7+BW7+BX7+FD7+FE7+FI7-DE7-CX7+Q7-CG7)',
   'CA7':'SUM(BW7,BX7,BY7,BZ7)',
  }
  for ref,formula in expected.items():self.assertEqual(self.f[ref].text,formula)
  self.assertEqual(self.v('HR69'),.38);self.assertEqual(self.v('HR71'),.5)

if __name__=='__main__':unittest.main(verbosity=2)
