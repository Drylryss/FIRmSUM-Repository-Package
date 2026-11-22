import unittest
from automatic_claim_candidate import validate_batch, batches, build_sheet, review_claims

class AutomaticClaimsTests(unittest.TestCase):
    def setUp(self):
        self.group=[{'sentence_id':1,'text':'The Court denied the petition.'}]
        self.packet={'role':'RULING','evidence':self.group}
        self.raw={'claims':[{'id':'c1','kind':'court_order','attributed_to':'the Court','statement':'The petition was denied.','source_ids':[1]}],'excluded':[]}

    def test_original_source_attached(self):
        result=validate_batch(self.raw,self.packet,self.group)
        self.assertEqual(result['claims'][0]['support'][0]['quote'],self.group[0]['text'])

    def test_negative_semantic_review_is_not_accepted(self):
        sheet=validate_batch(self.raw,self.packet,self.group)
        with self.assertRaisesRegex(ValueError,'Automatic source review raised'):
            review_claims(sheet,self.packet,self.group,lambda messages:{'checks':[{'id':'c1','supported':False,'reason':'Wrong actor'}],'material_omissions':[]})

    def test_incomplete_semantic_review_is_not_accepted(self):
        sheet=validate_batch(self.raw,self.packet,self.group)
        with self.assertRaisesRegex(ValueError,'every claim'):
            review_claims(sheet,self.packet,self.group,lambda messages:{'checks':[],'material_omissions':[]})

    def test_reviewer_prompt_lists_all_required_ids(self):
        sheet=validate_batch(self.raw,self.packet,self.group)
        import copy
        second=copy.deepcopy(sheet['claims'][0]);second['id']='c2'
        sheet['claims'].append(second)
        def generate(messages):
            self.assertIn('Required check IDs: ["c1", "c2"]',messages[-1]['content'])
            return {'checks':[{'id':'c1','supported':True},{'id':'c2','supported':True}], 'material_omissions':[]}
        self.assertEqual(len(review_claims(sheet,self.packet,self.group,generate)['checks']),2)

    def test_semantic_omission_is_not_accepted(self):
        sheet=validate_batch(self.raw,self.packet,self.group)
        with self.assertRaisesRegex(ValueError,'material omissions'):
            review_claims(sheet,self.packet,self.group,lambda messages:{'checks':[{'id':'c1','supported':True}],'material_omissions':[{'sentence_id':1,'reason':'Missing remedy'}]})

    def test_omission_cannot_cite_unsupplied_source(self):
        sheet=validate_batch(self.raw,self.packet,self.group)
        with self.assertRaisesRegex(ValueError,'source ID not supplied'):
            review_claims(sheet,self.packet,self.group,lambda messages:{'checks':[{'id':'c1','supported':True}],
                'material_omissions':[{'sentence_id':999,'source_quote':'Invented metadata','reason':'Missing'}]})

    def test_omission_cannot_misquote_a_real_source_id(self):
        sheet=validate_batch(self.raw,self.packet,self.group)
        with self.assertRaisesRegex(ValueError,'quotation does not match'):
            review_claims(sheet,self.packet,self.group,lambda messages:{'checks':[{'id':'c1','supported':True}],
                'material_omissions':[{'sentence_id':1,'source_quote':'The petition was granted.','reason':'Missing'}]})

    def test_unknown_source_fails(self):
        self.raw['claims'][0]['source_ids']=[2]
        with self.assertRaises(ValueError):validate_batch(self.raw,self.packet,self.group)

    def test_wrong_role_fails(self):
        self.raw['claims'][0]['kind']='party_allegation'
        with self.assertRaises(ValueError):validate_batch(self.raw,self.packet,self.group)

    def test_unresolved_is_not_silently_certified(self):
        self.raw['claims'][0]['attributed_to']='unresolved'
        with self.assertRaises(ValueError):validate_batch(self.raw,self.packet,self.group)

    def test_missing_evidence_accounting_fails(self):
        self.raw['claims']=[]
        with self.assertRaises(ValueError):validate_batch(self.raw,self.packet,self.group)

    def test_cited_and_excluded_fails(self):
        self.raw['excluded']=[{'sentence_id':1,'reason':'irrelevant'}]
        with self.assertRaises(ValueError):validate_batch(self.raw,self.packet,self.group)

    def test_failed_retry_is_recorded(self):
        audit=[]
        with self.assertRaises(ValueError):build_sheet(self.packet,lambda messages:{},audit)
        self.assertEqual(len(audit[0]['attempts']),4)

    def test_batches_preserve_every_whole_sentence(self):
        rows=[{'sentence_id':i,'text':'a'*1200} for i in range(12)]
        groups=list(batches(rows))
        self.assertEqual([r for group in groups for r in group],rows)
        self.assertTrue(all(len(g)<=5 for g in groups))
