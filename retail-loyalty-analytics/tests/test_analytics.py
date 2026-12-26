import tempfile
import unittest
from pathlib import Path
import pandas as pd
from generate_data import generate
from loyalty import normalize, model, compare, monthly, cents
from reconcile import reconcile

C = ["event_id","customer_id","date","channel","kind","order_id","amount_cents","requested_points"]
def tiny():
    return pd.DataFrame([
        ("E1","C1","2026-08-01","online","purchase","O1",8500,0),
        ("E2","C1","2026-08-02","app","return","O1",1200,0),
        ("E3","C1","2026-08-03","register","redemption","",0,150),
    ],columns=C)

class Tests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(cents("$12.35"),1235)
        with self.assertRaises(ValueError): cents("3.141")
    def test_rule_and_redemption_cap(self):
        base=model(tiny(),2); changed=model(tiny(),3)
        self.assertEqual(base.point_delta.tolist(),[170,-24,-146])
        self.assertEqual(base.balance.tolist(),[170,146,0])
        self.assertEqual(changed.redeemed.sum(),150)
        self.assertEqual(changed.balance.iloc[-1],69)
    def test_partial_return_rounding(self):
        d=tiny().iloc[:2].copy(); d.loc[0,"amount_cents"]=150; d.loc[1,"amount_cents"]=60
        row=d.iloc[1].copy();row["event_id"]="E4";row["date"]="2026-08-04";row["amount_cents"]=90
        d=pd.concat([d,pd.DataFrame([row])],ignore_index=True)
        self.assertEqual(model(d,3).point_delta.sum(),0)
    def test_invalid_return(self):
        d=tiny();d.loc[1,"amount_cents"]=8501
        with self.assertRaises(ValueError): model(d)
    def test_monthly_totals(self):
        df=monthly(model(tiny()))
        self.assertEqual(df.net_sales_cents.sum(),7300)
        self.assertEqual(df.issued.sum(),170)
        self.assertEqual(compare(tiny()).redeemed.tolist(),[146,150])
    def test_export_and_reconciliation(self):
        with tempfile.TemporaryDirectory() as tmp:
            generate(tmp)
            events,duplicates=normalize(tmp)
            self.assertEqual(duplicates,3)
            settlement=pd.read_csv(Path(tmp)/"settlement.csv")
            checks=reconcile(model(events),settlement)
            self.assertEqual(checks.status.value_counts().to_dict(),
                {"matched":len(events)-5,"field_mismatch":4,"missing_settlement":1,"unexpected_settlement":1})
            for c in ["customer_mismatch","amount_mismatch","points_mismatch","balance_mismatch"]:
                self.assertEqual(checks[c].sum(),1)
            with self.assertRaises(ValueError): reconcile(model(events),pd.concat([settlement,settlement.iloc[:1]]))
    def test_conflicting_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            generate(tmp); path=Path(tmp)/"pos.csv"; df=pd.read_csv(path)
            dup=df.iloc[0].copy();dup["total"]=123456;df=pd.concat([df,pd.DataFrame([dup])]);df.to_csv(path,index=False)
            with self.assertRaisesRegex(ValueError,"conflicting duplicate"):normalize(tmp)

if __name__ == "__main__":
    unittest.main()
