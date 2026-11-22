import unittest
from automatic_source_fidelity import claim_source_flags

class SourceFidelityTests(unittest.TestCase):
    def test_surcharge_is_not_silently_included(self):
        source='Pay P100 representing unpaid installments plus the corresponding surcharge.'
        self.assertIn('additional_surcharge_changed_to_included_amount',self.check('Pay P100 including installments and surcharge.',source))
        self.assertEqual(self.check('Pay P100 for installments plus surcharge.',source),[])
    def test_lot_identifier_is_not_quantity(self):
        self.assertIn('lot_identifier_changed_to_quantity',self.check(
            'The purchaser acquired 18 lots.', 'The purchaser acquired 18-Lot.'))
        self.assertEqual(self.check('The purchaser acquired 18-Lot.', 'The purchaser acquired 18-Lot.'),[])

    def test_negation_does_not_expand_to_second_defendant(self):
        source='A filed a complaint against X, not against Y, and Maria Cruz in the trial court.'
        self.assertIn('party_exclusion_scope_changed',self.check(
            'A filed a complaint against X, not against Y or Maria Cruz, in the trial court.',source))
        self.assertEqual(self.check('A filed a complaint against X and Maria Cruz, not against Y.',source),[])
        self.assertIn('party_exclusion_scope_changed',self.check(
            'A filed a complaint against X, not Y or Maria Cruz, in the trial court.',source))
        self.assertIn('party_exclusion_scope_changed',self.check(
            'A filed a complaint against X, not Y Corporation, Inc. or Maria Cruz, in the trial court.',source))

    def test_pleading_prayer_is_not_a_granted_order(self):
        source='The plaintiff prayed for judgment: Ordering defendant to return the overpayment.'
        self.assertIn('pleading_request_changed_to_court_order',self.check(
            'The Court ordered the return of the overpayment.',source))
        self.assertEqual(self.check('The plaintiff requested return of the overpayment.',source),[])

    def check(self,statement,source):
        return claim_source_flags({'claims':[{'statement':statement,'support':[{'quote':source}]}]})

    def test_pleadings_are_not_dismissal(self):
        self.assertIn('judgment_on_pleadings_changed_to_dismissal',self.check(
            'The RTC dismissed the case without trial.',
            'The RTC correctly resorted to Judgment on the Pleadings to cut short a needless trial.'))

    def test_source_supported_dismissal_is_not_blocked(self):
        self.assertEqual(self.check('The Court dismissed the case.',
            'The Court dismissed the case after judgment on the pleadings.'),[])

    def test_so_ordered_does_not_establish_finality(self):
        self.assertEqual(self.check('The Court orders the decision as finalized.','SO ORDERED.'),['so_ordered_expanded_into_finality'])
        self.assertEqual(self.check('The Court so ordered.','SO ORDERED.'),[])

    def test_cannot_invoke_is_not_failure_to_cite(self):
        self.assertIn('legal_unavailability_changed_to_failure_to_cite', self.check(
            'The buyer admitted the allegations by failing to cite the article.',
            'The buyer cannot cite the article, and is deemed to have admitted the allegations.'))

    def test_payment_period_must_survive(self):
        self.assertIn('monthly_payment_unit_omitted', self.check(
            'The rent was P50,000.', 'The monthly rent was P50,000.'))
        self.assertEqual(self.check('The rent was P50,000 per month.', 'The monthly rent was P50,000.'), [])

    def test_boilerplate_cannot_create_a_new_order(self):
        self.assertIn('boilerplate_expanded_into_substantive_claim', self.check(
            'The Court issued a final order in the matter.', 'SO ORDERED.'))
