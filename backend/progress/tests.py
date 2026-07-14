"""
API-тесты KOTONOHA: аутентификация, безопасность контента и полный учебный цикл.
Запуск:  python manage.py test
"""
from django.core.management import call_command
from rest_framework.test import APITestCase

from accounts.models import User
from content.models import Lesson, Question, Test


class BaseAPITestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content")

    def register(self, username="hana", email="hana@example.com",
                 password="Strong_pass123", display_name="Хана"):
        return self.client.post("/api/auth/register/", {
            "username": username, "email": email,
            "password": password, "display_name": display_name,
        }, format="json")

    def auth(self, **kw):
        resp = self.register(**kw)
        token = resp.json()["tokens"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return resp


class AuthTests(BaseAPITestCase):
    def test_register_creates_user_profile_and_tokens(self):
        resp = self.register()
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertIn("access", data["tokens"])
        self.assertIn("refresh", data["tokens"])
        user = User.objects.get(username="hana")
        self.assertTrue(hasattr(user, "profile"))
        self.assertFalse(user.profile.placement_completed)

    def test_register_rejects_duplicate_email(self):
        self.register()
        resp = self.register(username="other", email="hana@example.com")
        self.assertEqual(resp.status_code, 400)

    def test_register_rejects_weak_password(self):
        resp = self.register(password="123")
        self.assertEqual(resp.status_code, 400)

    def test_login_and_me(self):
        self.register()
        login = self.client.post("/api/auth/login/",
                                 {"username": "hana", "password": "Strong_pass123"},
                                 format="json")
        self.assertEqual(login.status_code, 200)
        token = login.json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["username"], "hana")

    def test_me_requires_auth(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)


class ContentSecurityTests(BaseAPITestCase):
    def test_public_endpoints_open(self):
        for url in ["/api/spirits/", "/api/lessons/", "/api/tests/placement/",
                    "/api/trainer/random/?count=5"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_placement_does_not_leak_correct_answers(self):
        data = self.client.get("/api/tests/placement/").json()
        self.assertEqual(len(data["questions"]),
                         Test.objects.get(slug="placement").items.count())
        for q in data["questions"]:
            for opt in q["options"]:
                self.assertNotIn("is_correct", opt)

    def test_trainer_does_not_leak_correct_answers(self):
        data = self.client.get("/api/trainer/random/?count=10").json()
        for q in data["questions"]:
            for opt in q["options"]:
                self.assertNotIn("is_correct", opt)

    def test_lesson_detail_has_steps(self):
        data = self.client.get("/api/lessons/hiragana-1/").json()
        self.assertEqual(data["slug"], "hiragana-1")
        self.assertTrue(len(data["steps"]) > 0)
        quiz_steps = [s for s in data["steps"] if s["step_type"] == "quiz"]
        self.assertTrue(quiz_steps)
        for s in quiz_steps:
            # Проверочные шаги урока раскрывают правильный ответ (контекст обучения):
            # ровно один верный вариант.
            correct = [o for o in s["question"]["options"] if o.get("is_correct")]
            self.assertEqual(len(correct), 1)


class LearningFlowTests(BaseAPITestCase):
    def setUp(self):
        self.auth()

    def _correct_option(self, question_id):
        return Question.objects.get(pk=question_id).correct_option.id

    def test_placement_submit_assigns_spirit_and_skills(self):
        test = Test.objects.get(slug="placement")
        # Отвечаем правильно на все вопросы
        answers = [{"question_id": it.question_id,
                    "option_id": it.question.correct_option.id}
                   for it in test.items.all()]
        resp = self.client.post("/api/tests/placement/submit/",
                                {"answers": answers}, format="json")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        total = Test.objects.get(slug="placement").items.count()
        self.assertEqual(body["score"], total)
        self.assertEqual(body["spirit"]["code"], "dragon")  # все верно, высший дух
        self.assertEqual(body["xp_awarded"], total * 15)
        # Профиль обновился
        me = self.client.get("/api/auth/me/").json()
        self.assertTrue(me["profile"]["placement_completed"])
        self.assertEqual(me["profile"]["xp"], total * 15)

    def test_placement_low_score_is_sparrow(self):
        test = Test.objects.get(slug="placement")
        # Отвечаем заведомо неверно (вариант 0, если он не верный, иначе всё равно мало)
        answers = []
        for it in test.items.all():
            wrong = it.question.options.exclude(
                id=it.question.correct_option.id).first()
            answers.append({"question_id": it.question_id, "option_id": wrong.id})
        resp = self.client.post("/api/tests/placement/submit/",
                                {"answers": answers}, format="json")
        self.assertEqual(resp.json()["score"], 0)
        self.assertEqual(resp.json()["spirit"]["code"], "sparrow")

    def test_complete_lesson_awards_xp_and_kana(self):
        from content.models import Lesson
        lesson = Lesson.objects.get(slug="hiragana-1")
        resp = self.client.post("/api/lessons/hiragana-1/complete/",
                                {"mistakes": 0}, format="json")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "completed")
        self.assertEqual(body["xp_awarded"], lesson.xp_reward)
        self.assertTrue(body["first_completion"])
        self.assertEqual(body["profile"]["kana_learned"], lesson.total_kana_reward)
        # Повторное завершение не начисляет повторно
        again = self.client.post("/api/lessons/hiragana-1/complete/",
                                 {"mistakes": 1}, format="json").json()
        self.assertFalse(again["first_completion"])
        self.assertEqual(again["xp_awarded"], 0)

    def test_trainer_answer_correct_and_wrong(self):
        q = Question.objects.filter(kind="TRAINER").first()
        correct_id = q.correct_option.id
        wrong_id = q.options.exclude(id=correct_id).first().id

        ok = self.client.post("/api/trainer/answer/",
                              {"question_id": q.id, "option_id": correct_id},
                              format="json").json()
        self.assertTrue(ok["correct"])
        self.assertEqual(ok["xp_awarded"], 5)

        no = self.client.post("/api/trainer/answer/",
                              {"question_id": q.id, "option_id": wrong_id},
                              format="json").json()
        self.assertFalse(no["correct"])
        self.assertEqual(no["xp_awarded"], 0)
        self.assertEqual(no["correct_option_id"], correct_id)

    def test_profile_dashboard_shape(self):
        self.client.post("/api/lessons/hiragana-1/complete/", {"mistakes": 0}, format="json")
        data = self.client.get("/api/profile/").json()
        for key in ["xp", "streak", "kana_learned", "kana_total", "skills",
                    "weekly", "lessons", "overall_percent"]:
            self.assertIn(key, data)
        self.assertEqual(len(data["weekly"]), 7)
        from content.models import Lesson
        self.assertEqual(data["lessons"]["total"], Lesson.objects.filter(is_published=True).count())
        self.assertEqual(data["lessons"]["completed"], 1)

    def test_reset_progress(self):
        self.client.post("/api/lessons/hiragana-1/complete/", {"mistakes": 0}, format="json")
        self.client.post("/api/profile/reset/")
        data = self.client.get("/api/profile/").json()
        self.assertEqual(data["xp"], 0)
        self.assertEqual(data["kana_learned"], 0)
        self.assertFalse(data["placement_completed"])

    def test_achievements_awarded_and_in_profile(self):
        test = Test.objects.get(slug="placement")
        answers = [{"question_id": it.question_id,
                    "option_id": it.question.correct_option.id}
                   for it in test.items.all()]
        res = self.client.post("/api/tests/placement/submit/",
                               {"answers": answers}, format="json").json()
        codes = [a["code"] for a in res["new_achievements"]]
        self.assertIn("first-step", codes)  # пройден тест
        # Дашборд отражает полученные/закрытые достижения
        data = self.client.get("/api/profile/").json()
        self.assertIn("achievements", data)
        first = next(a for a in data["achievements"] if a["code"] == "first-step")
        self.assertTrue(first["earned"])
        self.assertGreaterEqual(data["achievements_total"], 1)
        # Повторно то же достижение не выдаётся
        res2 = self.client.post("/api/tests/placement/submit/",
                                {"answers": answers}, format="json").json()
        self.assertNotIn("first-step", [a["code"] for a in res2["new_achievements"]])

    def test_write_endpoints_require_auth(self):
        self.client.credentials()  # сбросить токен
        self.assertEqual(self.client.post("/api/trainer/answer/",
                         {"question_id": 1, "option_id": 1}, format="json").status_code, 401)
        self.assertEqual(self.client.get("/api/profile/").status_code, 401)
