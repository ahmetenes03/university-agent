import unittest

from app.services.student_service import StudentService


class StudentServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.service = StudentService()
        self.student_id = "202400001"

    def test_graduation_progress_uses_demo_transcript(self) -> None:
        progress = self.service.get_graduation_progress(self.student_id)

        self.assertNotIn("error", progress)
        self.assertEqual(progress["completed_credits"], 144)
        self.assertEqual(progress["required_credits"], 240)
        self.assertEqual(progress["remaining_credits"], 96)

    def test_prerequisite_check_for_design_course(self) -> None:
        result = self.service.check_prerequisites(self.student_id, "BM308")

        self.assertTrue(result["can_take"])
        self.assertEqual(result["missing_prerequisites"], [])

    def test_elective_recommendation_uses_strength_profile(self) -> None:
        result = self.service.recommend_electives_by_strength(self.student_id)

        self.assertEqual(result["target_semester"], 6)
        self.assertGreater(len(result["strong_areas"]), 0)
        self.assertGreater(len(result["candidate_electives"]), 0)
        self.assertEqual(result["candidate_electives"][0]["semester"], 6)


if __name__ == "__main__":
    unittest.main()
