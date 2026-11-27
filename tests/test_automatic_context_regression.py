import unittest
from automatic_source_fidelity import claim_source_flags
from automatic_attribution_context import restore_argument_context

class ContextRegressionTests(unittest.TestCase):
    def flags(self,text,source):
        return claim_source_flags({'claims':[{'statement':text,'support':[{'quote':source}]}]})
    def test_pretrial(self):
        source='During the pre-trial, the parties agreed to reset the same.'
        self.assertIn('pretrial_rescheduling_changed_to_issue_reset',self.flags('The parties agreed to reset the issue.',source))
        self.assertEqual([],self.flags('The parties agreed to reschedule the pre-trial.',source))
    def test_contract_interest(self):
        source='The pre-need purchase agreement: interest shall be charged at 21% per annum.'
        self.assertIn('contract_interest_not_identified_as_contractual',self.flags('Interest shall be charged at 21% per annum.',source))
        self.assertEqual([],self.flags('The agreement provided interest at 21% per annum.',source))
    def test_argument_context(self):
        rows=[{'id':1,'text':'The petitioners aver that:'},{'id':2,'text':'I. THE BUYER UNDERSTOOD THE TRANSACTION.'},{'id':3,'text':'The Court now resolves the petition.'}]
        p=restore_argument_context(rows,{'role':'FACT','evidence':[{'sentence_id':2,'text':rows[1]['text']}]})
        item=next(e for e in p['evidence'] if e['sentence_id']==2)
        self.assertEqual(1,item['attribution_context'][0]['sentence_id'])
        source=rows[0]['text']+' '+rows[1]['text']
        self.assertIn('enumerated_party_argument_attribution_missing',self.flags('The buyer understood the transaction.',source))
        self.assertEqual([],self.flags('The petitioners argued that the buyer understood the transaction.',source))

    def test_context_exclusions_are_not_unknown_ids(self):
        from automatic_claim_candidate import reconcile_source_accounting
        group=[{'sentence_id':2,'text':'Requested relief.','attribution_context':[{'sentence_id':1,'text':'The plaintiff prayed:'}]}]
        raw={'claims':[{'source_ids':[2]}],'excluded':[{'sentence_id':1,'reason':'Context only'}]}
        fixed,edits=reconcile_source_accounting(raw,group)
        self.assertEqual([],fixed['excluded'])
        self.assertEqual('remove_context_only_exclusion',edits[0]['action'])
        raw['excluded'][0]['sentence_id']=999
        fixed,edits=reconcile_source_accounting(raw,group)
        self.assertEqual(raw,fixed)
        self.assertEqual([],edits)
