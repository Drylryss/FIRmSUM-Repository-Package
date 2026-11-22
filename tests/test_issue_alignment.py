import unittest
from workspace_qwen import with_issue_questions, issue_answer_instructions

class IssueAlignmentTests(unittest.TestCase):
 def test_only_checked_automatic_questions_are_used(self):
  packet={'role':'RULING','sheet_mode':'automatic'}
  issue={'status':'draft_for_review','sheet_origin':'automatic','rewrite_source_review':{'checks':[1]},'rewrite':{'sentences':[{'text':'Did the appellate court err?'}]}}
  self.assertEqual(with_issue_questions(packet,{'ISSUE':issue})['issue_questions'],['Did the appellate court err?'])
  for change in [{'sheet_origin':'prepared'},{'status':'withheld'},{'rewrite_source_review':None}]:
   self.assertNotIn('issue_questions',with_issue_questions(packet,{'ISSUE':dict(issue,**change)}))
 def test_prepared_mode_cannot_inject_questions(self):
  packet={'role':'RULING','sheet_mode':'prepared'}
  self.assertEqual(with_issue_questions(packet,{}),packet)
 def test_question_is_not_answer_evidence(self):
  prompt=issue_answer_instructions(['Did the Court of Appeals err?'])
  self.assertIn('organization only, never evidence',prompt)
  self.assertIn('do not force a binary answer',prompt)
  self.assertIn('claim_ids',prompt)
