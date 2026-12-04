from django.test import TestCase

import json
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model

from .ai_review import ReviewUnavailable, review_resume
from .ml_matcher import MODEL_PATH, predict_fit
from .models import Analysis
from .skills import compare_skills, extract_skills


class ReviewIntegrationTests(TestCase):
    @patch.dict('os.environ', {}, clear=True)
    def test_missing_key_does_not_send_resume(self):
        with patch('core.ai_review.urlopen') as send:
            with self.assertRaises(ReviewUnavailable):
                review_resume('Role', 'My resume', 'The job', 'en')
            send.assert_not_called()

    @patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key'}, clear=True)
    @patch('core.ai_review.urlopen')
    def test_parses_structured_response(self, send):
        from io import BytesIO

        body = {
            'output': [{'type': 'message', 'content': [{
                'type': 'output_text',
                'text': json.dumps({
                    'summary': 'Relevant experience',
                    'strengths': ['Documented work'],
                    'gaps': ['No evidence of scheduling'],
                    'next_steps': ['Describe a real scheduling project'],
                }),
            }]}],
        }
        send.return_value.__enter__.return_value = BytesIO(json.dumps(body).encode())
        review = review_resume('Coordinator', 'Real work', 'Scheduling role', 'en')
        self.assertEqual(review['strengths'], ['Documented work'])
        payload = json.loads(send.call_args.args[0].data)
        self.assertFalse(payload['store'])
        self.assertEqual(payload['text']['format']['type'], 'json_schema')


class SkillComparisonTests(TestCase):
    def test_arabic_and_english_terms_match(self):
        score, matched, missing = compare_skills(
            'عملت على التقارير باستخدام إكسل والتواصل مع فريق المطعم.',
            'نبحث عن خبرة في Excel وتحليل البيانات والتواصل مع الزبائن.',
        )
        self.assertEqual(score, 67)
        self.assertEqual(matched, ['Excel', 'Communication'])
        self.assertEqual(missing, ['Data analysis'])

    def test_rest_api_does_not_double_count_api(self):
        self.assertEqual(extract_skills('Built REST API services.'), ['REST API'])

    def test_missing_experience_is_not_a_match(self):
        score, matched, missing = compare_skills(
            'I use Python but have no experience with Docker.',
            'Python and Docker are required.',
        )
        self.assertEqual((score, matched, missing), (50, ['Python'], ['Docker']))

    def test_partial_words_are_not_skills(self):
        self.assertEqual(extract_skills('reactive communication skills'), ['Communication'])

    def test_empty_vocabulary_has_no_percentage(self):
        self.assertEqual(compare_skills('Restaurant service', 'Manage reservations'), (0, [], []))


@skipUnless(MODEL_PATH.is_file(), "Train the local model before running integration tests")
class LocalModelIntegrationTests(TestCase):
    def test_analysis_saves_local_classification(self):
        user = get_user_model().objects.create_user("model_tester", password="safe-test-password")
        self.client.force_login(user)
        resume = (
            "I worked as a restaurant shift supervisor for three years. "
            "I managed schedules, checked inventory, prepared sales reports, "
            "and resolved customer complaints with the service team."
        )
        job = (
            "We need a restaurant operations coordinator to plan staff shifts, "
            "monitor stock, prepare sales reports, and resolve customer issues. "
            "At least one year of direct restaurant operations experience is required."
        )
        with patch("core.views.review_resume", side_effect=ReviewUnavailable("missing_api_key")):
            response = self.client.post("/analyze/", {
                "job_title": "Restaurant operations coordinator",
                "resume_text": resume,
                "job_text": job,
            })
        self.assertEqual(response.status_code, 302)
        saved = Analysis.objects.get(user=user)
        self.assertIn(saved.fit_label, (0, 1, 2))
        self.assertEqual(saved.fit_label, predict_fit(saved.job_title, resume, job))
        self.assertContains(self.client.get(response.url), "تصنيف التوافق")
