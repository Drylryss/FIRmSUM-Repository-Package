import unittest
from automatic_issue_evidence import recover_issue_evidence
class IssueRecoveryTests(unittest.TestCase):
 def packet(self):return {'role':'ISSUE','evidence':[],'available':False,'problems':['missing']}
 def test_explicit_question_and_exact_source_ids(self):
  rows=[{'id':7,'text':'The sole issue in this case concerns the validity of the deed.'}]
  p=recover_issue_evidence(rows,self.packet())
  self.assertTrue(p['available']);self.assertEqual(p['evidence'],[{'sentence_id':7,'text':rows[0]['text']}])
 def test_no_question_invented_from_outcome(self):
  p=recover_issue_evidence([{'id':1,'text':'The petition is denied.'}],self.packet())
  self.assertFalse(p['available'])
 def test_trial_court_issue_is_not_recovered(self):
  rows=[{'id':1,'text':'Resolving the sole issue in this case concerns the title, the trial court ruled otherwise.'}]
  self.assertFalse(recover_issue_evidence(rows,self.packet())['available'])
 def test_current_petition_attribution_preserved(self):
  rows=[{'id':1,'text':'The appellants, now petitioners in this case, assert that payment was late.'},{'id':2,'text':'THE RULING OF THE COURT The petition is denied.'}]
  p=recover_issue_evidence(rows,self.packet());self.assertEqual([e['sentence_id'] for e in p['evidence']],[1])
