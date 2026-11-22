import copy
import unittest
from automatic_ruling_answers import align_ruling_answers


class RulingAnswerTests(unittest.TestCase):
    def setUp(self):
        self.packet = {'sheet_mode': 'automatic', 'role': 'RULING',
                       'issue_questions': ['Is payment due?', 'Are costs awarded?']}
        texts = ['No costs are awarded.', 'Payment is due under the contract.', 'The petition is granted.']
        self.result = {'sheet': {'claims': [dict(id='c'+str(i), statement=t, support=[{'quote': t}]) for i,t in enumerate(texts)]},
                       'rewrite': {'sentences': [dict(text=t, claim_ids=['c'+str(i)]) for i,t in enumerate(texts)]}}

    def responses(self):
        return [dict(issue_index=i, answered=True, answer_indices=[j], reason_indices=[], reason='Express source holding.',
                     answer_text=['Yes, payment is due under the contract.', 'No, costs are not awarded.'][i])
                for i,j in enumerate([1,0])]

    def test_orders_answers_without_changing_wording_or_losing_disposition(self):
        original=copy.deepcopy(self.result['rewrite'])
        responses=iter(self.responses())
        output=align_ruling_answers(self.packet,self.result,lambda _:next(responses))
        self.assertEqual([output['sentences'][i] for i in [1,3,4]],[original['sentences'][i] for i in [1,0,2]])
        self.assertEqual(output['sentences'][0]['text'],'Yes, payment is due under the contract.')
        self.assertEqual(output['sentences'][2]['text'],'No, costs are not awarded.')
        self.assertEqual(output['sentences'][0]['claim_ids'],['c1'])
        self.assertEqual(self.result['rewrite'],original)

    def test_missing_answer_is_not_silently_accepted(self):
        rows=self.responses();rows[1].update(answered=False,answer_indices=[])
        responses=iter(rows)
        with self.assertRaisesRegex(ValueError,'Issue\(s\): 2'):
            align_ruling_answers(self.packet,self.result,lambda _:next(responses))
        self.assertEqual(self.result['issue_answer_review']['unanswered_issue_numbers'],[2])

    def test_invalid_citations_and_missing_resolution_rejected(self):
        for change in [dict(answer_indices=[99]),dict(answer_indices=[True]),dict(issue_index=True),dict(answer_indices=[]),dict(reason=''),dict(answer_text='No costs.'),dict(answer_text='')]:
            rows=self.responses();rows[0].update(change);responses=iter(rows)
            with self.assertRaises(ValueError):
                align_ruling_answers(self.packet,self.result,lambda _:next(responses))

    def test_prepared_mode_unchanged(self):
        self.packet['sheet_mode']='prepared'
        self.assertIsNone(align_ruling_answers(self.packet,self.result,lambda _:self.fail('No call expected')))

    def test_recheck_replaces_answer_leads_without_accumulating_them(self):
        rows=iter(self.responses())
        first=align_ruling_answers(self.packet,self.result,lambda _:next(rows))
        self.result['rewrite']=first
        # Original explanations are now in question order.
        rows=self.responses()
        rows[0]['answer_indices']=[0]; rows[1]['answer_indices']=[1]
        responses=iter(rows)
        second=align_ruling_answers(self.packet,self.result,lambda _:next(responses))
        self.assertEqual(first,second)

    def test_partial_answer_retains_qualification(self):
        rows=self.responses(); rows[0]['answer_text']='Yes, in part, payment is due only for delivered goods.'
        responses=iter(rows)
        result=align_ruling_answers(self.packet,self.result,lambda _:next(responses))
        self.assertIn('only for delivered goods',result['sentences'][0]['text'])

    def test_questions_do_not_supply_answer_evidence(self):
        rows=iter(self.responses())
        def gen(messages):
            prompt=messages[-1]['content']
            self.assertIn('petition granted/denied alone',prompt)
            self.assertIn('question is organization, not evidence',prompt)
            self.assertIn('lower-court holding not adopted',prompt)
            return next(rows)
        align_ruling_answers(self.packet,self.result,gen)
