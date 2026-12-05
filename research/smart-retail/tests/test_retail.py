import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from retail import analyze, Detection, iou


def detection(product='A', category='snacks', confidence=.9, box=None):
    return dict(product=product, category=category, confidence=confidence,
                box=[0, 0, 10, 10] if box is None else box)


class RetailTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(analyze([], [])['product_counts'], {})
    def test_product_and_category_counts(self):
        r = analyze([detection(), detection(box=[20,0,30,10]), detection('B','drinks',box=[40,0,50,10])], [])
        self.assertEqual(r['product_counts'], {'A':2,'B':1})
        self.assertEqual(r['category_counts'], {'drinks':1,'snacks':2})
    def test_confidence(self):
        r = analyze([detection(confidence=.1)], [])
        self.assertEqual((r['below_confidence'], r['retained_detections']), (1,0))
    def test_iou(self):
        self.assertEqual(iou((0,0,10,10),(0,0,10,10)),1)
        self.assertEqual(iou((0,0,10,10),(10,0,20,10)),0)
        self.assertAlmostEqual(iou((0,0,10,10),(5,0,15,10)),1/3)
    def test_cross_product_overlap_is_not_silently_removed(self):
        inv=[{'product':p,'expected':3,'minimum':1} for p in ('A','B')]
        r = analyze([detection('B',confidence=.4),detection('A')],inv)
        self.assertEqual(r['product_counts'], {'A':1,'B':1})
        self.assertEqual(r['overlap_suppressed'],0)
        self.assertEqual(r['ambiguous_product_pairs'],[['A','B']])
        self.assertEqual(r['overlap_mode'],'same-product')
        self.assertTrue(all(x['overlap_review_required'] and x['review_required'] for x in r['shelf']))

    def test_cross_product_suppression_is_explicit(self):
        r = analyze([detection('B',confidence=.4),detection('A')],[],
                    cross_product_suppression=True)
        self.assertEqual(r['product_counts'], {'A':1})
        self.assertEqual(r['overlap_suppressed'],1)
        self.assertEqual(r['ambiguous_product_pairs'],[['A','B']])
        self.assertEqual(r['overlap_mode'],'cross-product')

    def test_same_product_duplicate_is_suppressed(self):
        r=analyze([detection(),detection(confidence=.8)],[])
        self.assertEqual(r['product_counts'],{'A':1})
        self.assertEqual(r['overlap_suppressed'],1)
        self.assertEqual(r['ambiguous_product_pairs'],[])

    def test_disabled_overlap_reports_no_overlap_assessment(self):
        r=analyze([detection('B'),detection('A')],[],overlap_threshold=None)
        self.assertEqual(r['overlap_mode'],'disabled')
        self.assertEqual(r['ambiguous_product_pairs'],[])
        self.assertEqual(r['retained_detections'],2)

    def test_non_boolean_cross_product_switch_rejected(self):
        with self.assertRaises(ValueError):
            analyze([],[],cross_product_suppression='true')
    def test_disabled_suppression(self):
        r = analyze([detection('B'),detection('A')],[],overlap_threshold=None)
        self.assertEqual(r['retained_detections'],2)
    def test_nearby_distinct(self):
        self.assertEqual(analyze([detection(), detection(box=[2,0,12,10])],[])['retained_detections'],2)
    def test_zero_observation_not_empty_claim(self):
        r=analyze([], [{'product':'A','expected':10,'minimum':3}])
        self.assertEqual(r['shelf'][0]['status'],'not_observed')
        self.assertTrue(r['shelf'][0]['review_required'])
    def test_stock_threshold(self):
        inv=[{'product':'A','expected':10,'minimum':2}]
        self.assertEqual(analyze([detection()],inv)['shelf'][0]['status'],'below_minimum_observed')
        self.assertEqual(analyze([detection(),detection(box=[20,0,30,10])],inv)['shelf'][0]['status'],'minimum_met_observed')
    def test_recommendation(self):
        self.assertEqual(analyze([detection()],[])['recommendations'][0]['category'],'snacks')
    def test_unknown_category(self):
        self.assertEqual(analyze([detection(category='other')],[])['recommendations'],[])
    def test_invalid_detection(self):
        for row in [detection(confidence=float('nan')),detection(confidence=2),detection(box=[0,0,0,5]),detection(product=' '),detection(box=[False,0,1,1])]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                Detection.parse(row)
    def test_invalid_thresholds(self):
        for kwargs in [{'min_confidence':2},{'overlap_threshold':0},{'min_confidence':float('nan')}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                analyze([],[],**kwargs)
    def test_inventory_validation(self):
        row={'product':'A','expected':10,'minimum':3}
        for inv in [[row,row],[dict(row,minimum=11)],[dict(row,expected=True)]]:
            with self.subTest(inv=inv),self.assertRaises(ValueError):
                analyze([],inv)
    def test_deterministic(self):
        rows=[detection('B'),detection('A')]
        self.assertEqual(analyze(rows,[]),analyze(rows[::-1],[]))


if __name__ == '__main__':
    unittest.main()
