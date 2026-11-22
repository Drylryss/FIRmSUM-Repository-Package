import copy
import json
import unittest
from pathlib import Path
from dual_summary import prepare_outputs

class DualSummaryTests(unittest.TestCase):
    def test_automatic_explicit_issue_recovery_requires_source_integrity(self):
        import hashlib
        text='The sole issue in this case concerns the agreed purchase price.'
        digest=hashlib.sha256(text.encode('utf8')).hexdigest()
        r={'execution_mode':'automatic','sentences':[{'id':1,'text':text}],
           'delivery':{'source_sha256':digest,'sections':{}},'verification':{'source_sha256':digest}}
        issue=prepare_outputs(r)['extractive']['sections']['ISSUE']
        self.assertEqual(issue['display_text'],text)
        self.assertEqual(issue['evidence'],[{'sentence_id':1,'text':text}])
        r['verification']['source_sha256']='wrong'
        self.assertEqual(prepare_outputs(r)['extractive']['sections']['ISSUE']['status'],'withheld')

    def test_party_argument_alone_not_promoted_to_extractive_issue(self):
        import hashlib
        text='The petitioners assert that payment was late.'
        digest=hashlib.sha256(text.encode('utf8')).hexdigest()
        r={'execution_mode':'automatic','sentences':[{'id':1,'text':text}],
           'delivery':{'source_sha256':digest,'sections':{}},'verification':{'source_sha256':digest}}
        self.assertEqual(prepare_outputs(r)['extractive']['sections']['ISSUE']['status'],'withheld')
    def load(self,d='212038'):
        return json.loads(Path('outputs/eight_case_v13_20261102',d+'.json').read_text(encoding='utf8'))
    def test_no_unverified_generation_in_either_output(self):
        r=self.load();r['generated_blocks']={role:'INVENTED CLAIM' for role in ['FACT','ISSUE','RULING']}
        out=prepare_outputs(r)
        self.assertNotIn('INVENTED CLAIM',json.dumps(out))
        self.assertTrue(all(s['status']=='withheld' and not s['display_text'] for s in out['abstractive']['sections'].values()))
        self.assertTrue(all(s['display_text'] for s in out['extractive']['sections'].values()))
    def test_synthesis_is_not_relabelled_extractive(self):
        for docket in ['174012','127206']:
            out=prepare_outputs(self.load(docket))
            issue=out['extractive']['sections']['ISSUE']
            self.assertEqual(issue['status'],'source_excerpts')
            self.assertTrue(issue['selection_audit'])
            lookup={r['id']:r['text'] for r in self.load(docket)['sentences']}
            for e in issue['evidence']:
                self.assertEqual(e['text'],lookup[e['sentence_id']])
    def test_source_tampering_withholds_extraction(self):
        r=self.load();r['sentences'][0]['text']='Changed source'
        self.assertTrue(all(s['status']=='withheld' for s in prepare_outputs(r)['extractive']['sections'].values()))
    def test_exact_match_does_not_certify_abstraction(self):
        r=self.load();r['verification']['blocks']['FACT']['generation_accepted']=True
        out=prepare_outputs(r)
        self.assertEqual(out['abstractive']['sections']['FACT']['status'],'withheld')
        self.assertIn('extractive',out['abstractive']['sections']['FACT']['problems'][0])
    def test_preparation_leaves_original_unchanged(self):
        r=self.load();old=copy.deepcopy(r);prepare_outputs(r);self.assertEqual(r,old)

if __name__=='__main__':unittest.main()
