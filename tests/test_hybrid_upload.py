import asyncio
import io
import json
import unittest
from unittest.mock import patch, AsyncMock
from starlette.datastructures import UploadFile
from fastapi import HTTPException
from inference import summarize
from prepared_workspace import CASES, RELEASE


class HybridUploadTests(unittest.TestCase):
    def test_all_eight_load_exact_revised_text_without_generation(self):
        references=json.loads((RELEASE/'revised_summaries.json').read_bytes())
        for docket in CASES:
            with self.subTest(docket=docket):
                upload=UploadFile(filename='renamed.pdf',file=io.BytesIO((RELEASE/'full_cases'/f'{docket}.pdf').read_bytes()))
                with patch('inference.execute',side_effect=AssertionError('Unexpected model run')), \
                     patch('inference.workspace_qwen.attach',side_effect=AssertionError('Unexpected generation')):
                    result=asyncio.run(summarize(upload,sheet_mode='hybrid'))
                abstract=result['summary_outputs']['abstractive']
                self.assertFalse(abstract['generated_this_request'])
                for role in ('FACT','ISSUE','RULING'):
                    self.assertEqual(abstract['sections'][role]['display_text'],references[docket][role])

    def test_unknown_upload_routes_to_automatic_and_rewinds(self):
        upload=UploadFile(filename='106063.pdf',file=io.BytesIO(b'not a recognized PDF'))
        async def inspect(file, *, sheet_mode):
            self.assertEqual(sheet_mode,'automatic')
            self.assertEqual(await file.read(),b'not a recognized PDF')
            raise HTTPException(422,'test stops before inference')
        with patch('inference.prepare_upload',side_effect=inspect):
            with self.assertRaises(HTTPException):asyncio.run(summarize(upload,sheet_mode='hybrid'))

    def test_explicit_automatic_does_not_load_saved_case(self):
        upload=UploadFile(filename='case.pdf',file=io.BytesIO(b'input'))
        with patch('prepared_workspace.matching_pdf',side_effect=AssertionError('Saved lookup used')), \
             patch('inference.prepare_upload',new=AsyncMock(side_effect=HTTPException(422,'stop'))):
            with self.assertRaises(HTTPException):asyncio.run(summarize(upload,sheet_mode='automatic'))
