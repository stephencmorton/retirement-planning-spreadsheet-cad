"""Reference checks for the workbook's tax schedules and lookup formulas."""
from __future__ import annotations
import re, unittest, zipfile, xml.etree.ElementTree as ET
import openpyxl
from pathlib import Path

NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/'Retirement-Forecaster.xlsm'
SCHEDULES={
'Newfoundland and Labrador':('HS',[44192,88382,157792,220910,282214,564429,1128858],[.087,.145,.158,.178,.198,.208,.213,.218]),
'Prince Edward Island':('HT',[33328,64656,105000,140000],[.095,.1347,.166,.1762,.19]),
'Nova Scotia':('HU',[30507,61015,95883,154650],[.0879,.1495,.1667,.175,.21]),
'New Brunswick':('HV',[51306,102614,190060],[.094,.14,.16,.195]),
'Quebec':('HW',[53255,106495,129590],[.14,.19,.24,.2575]),
'Ontario':('HX',[52886,93132,105775,109727,150000,220000],[.0505,.0915,.1098,.13392,.174096,.189696,.205296]),
'Manitoba':('HY',[47564,101200],[.108,.1275,.174]),
'Saskatchewan':('HZ',[53463,152750],[.105,.125,.145]),
'Alberta':('IA',[60000,151234,181481,241974,362961],[.08,.10,.12,.13,.14,.15]),
'British Columbia':('IB',[49279,98560,113158,137407,186306,259829],[.0506,.077,.105,.1229,.147,.168,.205]),
'Yukon':('IC',[57375,114750,177882,500000],[.064,.09,.109,.128,.15]),
'Northwest Territories':('ID',[51964,103930,168967],[.059,.086,.122,.1405]),
'Nunavut':('IE',[54707,109413,177881],[.04,.07,.09,.115]),
}
I_HR,I_IE=226,239
TAX_COLS=['HR','HS','HT','HU','HV','HW','HX','HY','HZ','IA','IB','IC','ID','IE']
TABLE_ROWS=[*range(29,39),*range(42,51),55,57,58,60,61,63,64,66,67]
FEDERAL=([57375,114750,177882,253414],[.145,.205,.26,.29,.33])
CREDITS={'HR':.145,'HS':.087,'HT':.095,'HU':.0879,'HV':.094,'HW':.14,'HX':.0505,'HY':.108,'HZ':.105,'IA':.08,'IB':.0506,'IC':.064,'ID':.059,'IE':.04}
BPA={'HR':16129,'HS':11067,'HT':14650,'HU':11744,'HV':13396,'HW':18571,'HX':12747,'HY':15780,'HZ':19491,'IA':22323,'IB':12932,'IC':16129,'ID':17842,'IE':19274}
AGE={'HR':9028,'HS':7064,'HT':6510,'HU':5734,'HV':6037,'HW':3906,'HX':6223,'HY':3728,'HZ':5785,'IA':6221,'IB':5799,'IC':9028,'ID':8727,'IE':12303}

def read_sheet(book, index):
 with zipfile.ZipFile(book) as z:
  root=ET.fromstring(z.read(f'xl/worksheets/sheet{index}.xml'))
  ss=ET.fromstring(z.read('xl/sharedStrings.xml'))
  strings=[''.join(e.itertext()) for e in ss.findall('m:si',NS)]
  cells={c.get('r'):c for c in root.findall('.//m:c',NS)}
  def value(ref):
   c=cells.get(ref)
   if c is None:return None
   v=c.find('m:v',NS)
   if v is None or v.text is None:return None
   if c.get('t')=='s':return strings[int(v.text)]
   try:
    n=float(v.text);return int(n) if n.is_integer() else n
   except ValueError:return v.text
  formulas={ref:c.findtext('m:f',namespaces=NS) for ref,c in cells.items() if c.find('m:f',NS) is not None}
  return value,formulas,cells

def tax(income, breaks, rates):
 total=0.; lower=0.
 for i,rate in enumerate(rates):
  upper=breaks[i] if i<len(breaks) else income
  total+=max(0,min(income,upper)-lower)*rate
  if income<=upper:return total
  lower=upper
 return total

def interpolate(x,xs,ys):
 i=0
 while True:
  i+=1
  if xs[i-1]>x or i==len(xs):break
 i=max(0,min(i-2,len(xs)-2))
 return ys[i] if xs[i+1]==xs[i] else (x-xs[i])/(xs[i+1]-xs[i])*(ys[i+1]-ys[i])+ys[i]

def table_formulas(sheet):
 """Formula text (without '=') for tax-table cells, with shared formulas expanded by openpyxl."""
 ws=openpyxl.load_workbook(BOOK,read_only=False)[sheet]
 return {c.coordinate:c.value[1:] for row in ws.iter_rows(min_row=27,max_row=67,min_col=I_HR,max_col=I_IE) for c in row if isinstance(c.value,str) and c.value.startswith('=')}

def resolved_value(value,formulas,ref):
 """Value of a tax-table cell, following plain references and literal products."""
 f=formulas.get(ref)
 if f is None: return value(ref)
 if re.fullmatch(r'[A-Z]+\d+',f): return resolved_value(value,formulas,f)
 if re.fullmatch(r'[\d.]+\*[\d.]+',f):
  a,b=f.split('*'); return float(a)*float(b)
 raise AssertionError(f'unexpected formula in tax table: {ref}={f}')

class TaxScheduleTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  value,cls.formulas,cls.cells=read_sheet(BOOK,4)
  cls.value=staticmethod(value)
  cls.table_formulas=table_formulas('Person1')
 def test_federal_brackets_and_rates_match_reference(self):
  self.assertEqual([self.value(f'HR{r}') for r in range(29,34)],[0,*FEDERAL[0]])
  self.assertEqual([self.value(f'HR{r}') for r in range(43,48)],FEDERAL[1])
 def test_all_13_provincial_schedules(self):
  for name,(col,breaks,rates) in SCHEDULES.items():
   with self.subTest(jurisdiction=name):
    vals=[self.value(f'{col}{r}') for r in range(29,39)]
    self.assertEqual(vals[:len(breaks)+1],[0,*breaks])
    actual=[self.value(f'{col}{r}') for r in range(43,43+len(rates))]
    self.assertEqual(actual,rates)
 def test_lookup_representation_matches_progressive_tax_near_brackets_and_at_high_income(self):
  # Rebuild the exact point arrays implied by the corrected raw schedule and
  # confirm the VBA interpolation approach can express every marginal rate.
  for name,(col,breaks,rates) in SCHEDULES.items():
   with self.subTest(jurisdiction=name):
    xs=[0,*breaks,breaks[-1]+1000000]
    ys=[0.]
    for i,rate in enumerate(rates):ys.append(ys[-1]+(xs[i+1]-xs[i])*rate)
    for income in sorted({0,1,50000,100000,500000,2000000,*[x+d for x in breaks for d in (-1,0,1)]}):
     self.assertAlmostEqual(interpolate(income,xs,ys),tax(income,breaks,rates),delta=.03,msg=f'{name}: {income}')
 def test_ontario_surtax_rates_and_brackets(self):
  self.assertEqual([self.value(f'HX{r}') for r in range(29,35)],[0,52886,93132,105775,109727,150000])
  self.assertAlmostEqual(self.value('HX46'),.13392)
  self.assertAlmostEqual(self.value('HX47'),.174096)
  self.assertEqual(self.formulas['HX46'],'0.1116*1.2')
  self.assertEqual(self.formulas['HX47'],'0.1116*1.56')
 def test_nonrefundable_credit_and_personal_amount_inputs(self):
  for col,amt in CREDITS.items():self.assertAlmostEqual(self.value(f'{col}55'),amt)
  for col,amt in BPA.items():self.assertEqual(self.value(f'{col}57'),amt)
  for col,amt in AGE.items():self.assertEqual(self.value(f'{col}58'),amt)
  self.assertEqual(self.value('HR60'),45522);self.assertEqual(self.value('HR61'),.15)
  value2,_,_=read_sheet(BOOK,5)
  self.assertAlmostEqual(value2('IA55'),.08)
 def test_tax_lookup_formulas_use_expected_point_ranges(self):
  for formula in self.formulas.values():
   if 'interpolate(' in formula.lower() and '$hq$7:' in formula.lower():
    self.assertIn('$HQ$7:$HQ$13',formula);self.assertIn('$HS$7:$HS$13',formula);self.assertIn(',7)',formula)
   if 'interpolate(' in formula.lower() and '$hq$150:' in formula.lower():
    self.assertIn('$HQ$150:$HQ$158',formula);self.assertIn('$HS$150:$HS$158',formula);self.assertIn(',9)',formula)
  self.assertEqual(self.formulas['HQ150'],'OFFSET(HS29,0,$HQ$15-1)*(1+$B$15)^($B$7-$HQ$26)')
  self.assertEqual(self.value('HQ26'),2025)
 def test_padded_schedule_rows_repeat_top_rate_and_stay_ordered(self):
  for name,(col,breaks,rates) in SCHEDULES.items():
   with self.subTest(jurisdiction=name):
    top=resolved_value(self.value,self.table_formulas,f'{col}{42+len(rates)}')
    for r in range(43+len(rates),51):
     self.assertAlmostEqual(resolved_value(self.value,self.table_formulas,f'{col}{r}'),top,places=10)
    thr=[resolved_value(self.value,self.table_formulas,f'{col}{r}') for r in range(29,39)]
    self.assertTrue(all(a<b for a,b in zip(thr,thr[1:])),thr)
 def test_cached_values_of_reference_formulas_match_their_targets(self):
  for sheet in ('Person1','Person2'):
   vals=openpyxl.load_workbook(BOOK,data_only=True)[sheet]
   for ref,f in table_formulas(sheet).items():
    if re.fullmatch(r'[A-Z]+\d+',f):
     with self.subTest(sheet=sheet,cell=ref):
      self.assertAlmostEqual(vals[ref].value,vals[f].value,places=9)
 def test_person_sheets_match_for_tax_tables_and_lookup_formulas(self):
  value2,_,_=read_sheet(BOOK,5)
  f1,f2=table_formulas('Person1'),table_formulas('Person2')
  for col in TAX_COLS:
   for row in TABLE_ROWS:
    with self.subTest(cell=f'{col}{row}'):
     self.assertEqual(self.value(f'{col}{row}'),value2(f'{col}{row}'))
     self.assertEqual(f1.get(f'{col}{row}'),f2.get(f'{col}{row}'))
  self.assertIn('$HQ$150:$HQ$158',read_sheet(BOOK,5)[1]['CI7'])
  self.assertEqual(read_sheet(BOOK,5)[1]['HQ150'],self.formulas['HQ150'])

if __name__=='__main__':unittest.main(verbosity=2)
