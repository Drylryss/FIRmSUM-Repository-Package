import unittest
from workspace_qwen import claim_preserving_rewrite
from structured_fact_sheet import validate_rewrite, audit_completeness


class ClaimPreservingTests(unittest.TestCase):
    def test_fragment_actor_and_sentence_boundary_are_explicit(self):
        value=claim_preserving_rewrite({'claims':[{'id':'c1','statement':'Requested a refund','attributed_to':'The buyer'}]})
        self.assertEqual(value['sentences'],[{'text':'The buyer requested a refund.','claim_ids':['c1']}])
    def test_narrator_is_not_invented_as_transaction_actor(self):
        value=claim_preserving_rewrite({'claims':[{'id':'c1','statement':'Sold the property','attributed_to':'Court narrative'}]})
        self.assertEqual(value['sentences'][0]['text'],'Sold the property.')
    def test_allegation_and_order_stay_distinct_without_connective_inference(self):
        sheet={'claims':[
            {'id':'c1','statement':'The buyer requested a refund of P20,000.',
             'kind':'party_allegation','attributed_to':'the buyer'},
            {'id':'c2','statement':'The Court denied the refund request.',
             'kind':'court_order','attributed_to':'the Court'}]}
        rewrite=claim_preserving_rewrite(sheet)
        self.assertEqual(validate_rewrite(rewrite,sheet),
            'The buyer requested a refund of P20,000. The Court denied the refund request.')
        self.assertEqual([s['claim_ids'] for s in rewrite['sentences']],[['c1'],['c2']])

    def test_every_disposition_term_remains_with_its_claim(self):
        sheet={'claims':[{'id':'c9','statement':'The award is P12,000 with 6% interest from June 2010 until payment.',
                         'kind':'court_order','attributed_to':'the Court'}]}
        rewrite=claim_preserving_rewrite(sheet)
        self.assertEqual(audit_completeness({'role':'RULING'},sheet,rewrite)['flags'],[])
        self.assertEqual(rewrite['sentences'][0]['text'],sheet['claims'][0]['statement'])
