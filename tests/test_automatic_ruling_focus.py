import unittest
from automatic_ruling_focus import focus_ruling

class RulingFocusTests(unittest.TestCase):
 def packet(self):
  texts=['Preliminary procedural discussion.','Other background.','Another transition.',
         'The price of the lot is P900.', 'The signed contract fixes the lot price.',
         'Article 1370 applies to clear terms.', 'The terms control.',
         'WHEREFORE, the petition is GRANTED.', 'Pay P100 with 6% interest until payment.', 'No costs.']
  return {'role':'RULING','sheet_mode':'automatic','issue_questions':['Is the lot price P900?'],
          'evidence':[{'sentence_id':i+1,'text':s} for i,s in enumerate(texts)]}
 def test_preserves_orders_interest_costs_and_basis(self):
  p=self.packet();result=focus_ruling(p);ids=result['ruling_focus_audit']['retained_source_ids']
  self.assertTrue({4,5,6,7,8,9,10}<=set(ids));self.assertNotIn(1,ids)
  original={e['sentence_id']:e['text'] for e in p['evidence']}
  self.assertTrue(all(e['text']==original[e['sentence_id']] for e in result['evidence']))
 def test_no_disposition_or_no_match_keeps_original(self):
  p=self.packet();p['evidence']=p['evidence'][:7];self.assertEqual(focus_ruling(p),p)
  p=self.packet();p['issue_questions']=['Was consent defective?'];self.assertEqual(focus_ruling(p),p)
 def test_prepared_mode_unaffected(self):
  p=self.packet();p['sheet_mode']='prepared';self.assertEqual(focus_ruling(p),p)
 def test_match_for_one_question_cannot_prune_unmatched_question(self):
  p=self.packet();p['issue_questions'].append('Was consent defective?')
  self.assertEqual(focus_ruling(p),p)
