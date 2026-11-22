import unittest
from workspace_qwen import review_automatic_rewrite,repair_rewrite_from_sources
class BatchedReviewTests(unittest.TestCase):
 def test_yes_answer_is_not_new_name_but_new_actor_still_flags(self):
  from abstractive_candidate import hard_checks
  self.assertNotIn('new_capitalized_token_requires_review',hard_checks('Yes, payment is due.','Payment is due.'))
  self.assertIn('new_capitalized_token_requires_review',hard_checks('Yes, Santos must pay.','Payment is due.'))
 def test_answer_polarity_isolated_from_supporting_rule_review(self):
  result={'sheet':{'claims':[{'id':'c1','statement':'Payment is due.','support':[{'quote':'Payment is due.'}]},
                           {'id':'c2','statement':'Interest is 6%.','support':[{'quote':'Interest is 6%.'}]}]},
          'rewrite':{'sentences':[{'text':'Yes, payment is due.','claim_ids':['c1'],'issue_index':0},
                                  {'text':'Interest is 6%.','claim_ids':['c2']}]}}
  calls=[]
  def gen(messages):
   import json
   content=messages[-1]['content']; rows=json.loads(content.split('Section: RULING\n')[1])
   calls.append(rows)
   if rows[0]['index']==1:self.assertNotIn('Questions:',content)
   else:self.assertEqual(rows[0]['exact_issue_question'],'Is payment due?')
   return {'checks':[{'index':r['index'],'supported':True,'reason':'Source supports statement.'} for r in rows]}
  review_automatic_rewrite({'role':'RULING','issue_questions':['Is payment due?']},result,gen)
  self.assertEqual([[r['index'] for r in rows] for rows in calls],[[0],[1]])
 def test_explicit_literal_statute_checked_as_excerpt_not_paraphrase(self):
  text='Article 1370 provides that clear terms control.'
  result={'sheet':{'claims':[{'id':'c1','statement':text,'wording_origin':'source_excerpt_fallback',
          'support':[{'quote':text}]}]},'rewrite':{'sentences':[{'text':text,'claim_ids':['c1']}]}}
  def fail(messages):raise AssertionError('Exact excerpt requires literal validation')
  review=review_automatic_rewrite({'role':'RULING'},result,fail)
  self.assertEqual(review['checks'][0]['method'],'exact statutory source excerpt')
  self.assertFalse(review['independent_legal_verification'])
 def test_no_costs_is_not_a_binary_answer_to_the_issue(self):
  result={'sheet':{'claims':[{'id':'c1','statement':'No costs.','support':[{'quote':'No costs.'}]}]},
          'rewrite':{'sentences':[{'text':'No costs are awarded.','claim_ids':['c1']}]}}
  def gen(messages):
   self.assertNotIn('Questions:',messages[-1]['content'])
   return {'checks':[{'index':0,'supported':True,'reason':'No costs.'}]}
  review_automatic_rewrite({'role':'RULING','issue_questions':['Was the price agreed?']},result,gen)
 def test_actual_binary_answer_retains_question_check(self):
  result={'sheet':{'claims':[{'id':'c1','statement':'Payment is due.','support':[{'quote':'Payment is due.'}]}]},
          'rewrite':{'sentences':[{'text':'Yes, payment is due.','claim_ids':['c1']}]}}
  def gen(messages):
   self.assertIn('Questions:',messages[-1]['content'])
   self.assertIn('Apply question-answer alignment only to the Yes/No answer leads',messages[-1]['content'])
   self.assertIn('judge their factual support against their own quotations',messages[-1]['content'])
   return {'checks':[{'index':0,'supported':True,'reason':'Payment due.'}]}
  review_automatic_rewrite({'role':'RULING','issue_questions':['Is payment due?']},result,gen)
 def test_repair_only_changes_failed_sentence(self):
  import json
  result={'sheet':{'claims':[{'id':'c1','statement':'Denied.','support':[{'quote':'Denied.'}]}]},
          'rewrite':{'sentences':[{'text':'Denied.','claim_ids':['c1']},{'text':'Granted.','claim_ids':['c1']}]}}
  calls=[]
  def gen(messages):
   calls.append(messages);return {'sentences':[{'text':'Denied.','claim_ids':['c1']}]}
  feedback='Rewrite source review raised: '+json.dumps([{'index':0,'supported':True,'reason':'OK'}, {'index':1,'supported':False,'reason':'Reversed outcome'}])
  repaired=repair_rewrite_from_sources({'role':'RULING'},result,feedback,gen)
  self.assertEqual(len(calls),1)
  self.assertEqual(repaired['sentences'][0],result['rewrite']['sentences'][0])
  self.assertNotIn('"reason": "OK"',calls[0][-1]['content'])
 def test_review_checks_every_sentence_in_bounded_groups(self):
  import json
  result={'sheet':{'claims':[{'id':'c1','statement':'The petition was denied.','support':[{'quote':'The petition was denied.'}]}]},'rewrite':{'sentences':[{'text':'The petition was denied.','claim_ids':['c1']} for _ in range(9)]}}
  sizes=[]
  def gen(messages):
   records=json.loads(messages[-1]['content'].split('Section: RULING\n')[1]);sizes.append(len(records))
   return {'checks':[{'index':r['index'],'supported':True,'reason':'Exact source'} for r in records]}
  review=review_automatic_rewrite({'role':'RULING'},result,gen)
  self.assertEqual(sizes,[4,4,1]);self.assertEqual(len(review['checks']),9)
 def test_repair_rejects_invented_claim_id(self):
  result={'sheet':{'claims':[{'id':'c1','statement':'The petition was denied.','support':[{'quote':'The petition was denied.'}]}]},'rewrite':{'sentences':[{'text':'The petition was granted.','claim_ids':['c1']}]}}
  with self.assertRaises(ValueError):
   repair_rewrite_from_sources({'role':'RULING'},result,'Reversed outcome',lambda m:{'sentences':[{'text':'Denied.','claim_ids':['fake']}]})
