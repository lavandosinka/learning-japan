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

    def test_placement_submit_assigns_level_and_skills(self):
        test = Test.objects.get(slug="placement")
        # Отвечаем правильно на все вопросы всех уровней → верхняя ступень.
        answers = [{"question_id": it.question_id,
                    "option_id": it.question.correct_option.id}
                   for it in test.items.all()]
        resp = self.client.post("/api/tests/placement/submit/",
                                {"answers": answers}, format="json")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        total = test.items.count()
        self.assertEqual(body["score"], total)
        self.assertEqual(body["accuracy"], 100)
        self.assertEqual(body["jlpt_level"], "N1")
        self.assertEqual(body["cefr_level"], "C1")
        self.assertEqual(body["spirit"]["code"], "dragon")  # высшая ступень
        # Награда: база 40 + 30 за ступень (N1 = индекс 5) + 5 за верный ответ.
        expected_xp = 40 + 5 * 30 + total * 5
        self.assertEqual(body["xp_awarded"], expected_xp)
        # Все четыре секции JLPT отвечены полностью.
        for section in ("vocab", "grammar", "reading", "listening"):
            self.assertEqual(body["sections"][section], 100)
        self.assertTrue(body["advice"])

        me = self.client.get("/api/auth/me/").json()
        self.assertTrue(me["profile"]["placement_completed"])
        self.assertEqual(me["profile"]["xp"], expected_xp)

    def test_placement_low_score_is_kana_level(self):
        test = Test.objects.get(slug="placement")
        # Отвечаем заведомо неверно на всё — лестница не поднимается выше каны.
        answers = []
        for it in test.items.all():
            wrong = it.question.options.exclude(
                id=it.question.correct_option.id).first()
            answers.append({"question_id": it.question_id, "option_id": wrong.id})
        resp = self.client.post("/api/tests/placement/submit/",
                                {"answers": answers}, format="json")
        body = resp.json()
        self.assertEqual(body["score"], 0)
        self.assertEqual(body["jlpt_level"], "KANA")
        self.assertEqual(body["spirit"]["code"], "sparrow")
        # Совет должен вести на самый первый урок курса.
        self.assertEqual(body["start_lesson"], "hiragana-1")

    def test_placement_answer_endpoint_grades_single_question(self):
        """Адаптивность требует знать исход ответа сразу — но только по одному вопросу."""
        item = Test.objects.get(slug="placement").items.first()
        right = item.question.correct_option
        wrong = item.question.options.exclude(id=right.id).first()

        ok = self.client.post("/api/tests/placement/answer/",
                              {"question_id": item.question_id, "option_id": right.id},
                              format="json").json()
        self.assertTrue(ok["correct"])
        self.assertEqual(ok["correct_option_id"], right.id)

        bad = self.client.post("/api/tests/placement/answer/",
                               {"question_id": item.question_id, "option_id": wrong.id},
                               format="json").json()
        self.assertFalse(bad["correct"])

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


class CatalogTests(BaseAPITestCase):
    """Каталоги каны, лексики, кандзи и грамматики доступны без авторизации."""

    def test_kana_covers_both_scripts_fully(self):
        body = self.client.get("/api/kana/").json()
        chars = body["characters"]
        # 46 основных + 25 озвончённых + 33 сочетания на каждую азбуку.
        for script in ("hiragana", "katakana"):
            subset = [c for c in chars if c["script"] == script]
            self.assertEqual(len(subset), 104, script)
            self.assertEqual(len([c for c in subset if c["group"] == "base"]), 46)
        # У основных знаков есть мнемоника — ради неё модуль и нужен.
        base = [c for c in chars if c["group"] == "base"]
        self.assertTrue(all(c["mnemonic"] for c in base))

    def test_kanji_detail_has_radicals_and_words(self):
        body = self.client.get("/api/kanji/語/").json()
        self.assertEqual(body["char"], "語")
        self.assertGreaterEqual(len(body["radicals"]), 2)
        self.assertTrue(all({"char", "meaning"} <= set(r) for r in body["radicals"]))
        self.assertTrue(body["examples"])
        self.assertTrue(body["mnemonic"])

    def test_catalogs_filter_by_level(self):
        for path in ("/api/vocab/", "/api/kanji/", "/api/grammar/"):
            items = self.client.get(f"{path}?level=N4").json()
            self.assertTrue(items, path)
            self.assertTrue(all(i["jlpt_level"] == "N4" for i in items), path)

    def test_curriculum_phases_are_ordered(self):
        body = self.client.get("/api/curriculum/").json()
        codes = [p["code"] for p in body["phases"]]
        self.assertEqual(codes, ["script", "n5", "n4", "n3", "n2", "n1"])
        # Азбуки идут раньше любого урока N5 — порядок курса несёт смысл.
        lessons = self.client.get("/api/lessons/").json()
        script_orders = [l["order"] for l in lessons if l["phase"] == "script"]
        n5_orders = [l["order"] for l in lessons if l["phase"] == "n5"]
        self.assertLess(max(script_orders), min(n5_orders))

    def test_placement_pool_hides_correct_answers(self):
        body = self.client.get("/api/tests/placement/pool/").json()
        self.assertEqual(body["start_level"], "N4")
        for sections in body["questions"].values():
            for items in sections.values():
                for q in items:
                    for opt in q["options"]:
                        self.assertNotIn("is_correct", opt)


class SrsTests(BaseAPITestCase):
    """Интервальное повторение: очередь, оценки SM-2 и рост интервалов."""

    def setUp(self):
        self.auth()

    def test_queue_starts_with_new_cards(self):
        body = self.client.get("/api/srs/queue/?deck=vocab&level=N5").json()
        self.assertEqual(body["deck"], "vocab")
        self.assertTrue(body["cards"])
        self.assertTrue(all(c["state"] == "new" for c in body["cards"]))
        self.assertEqual(body["counts"]["known"], 0)

    def test_good_grades_grow_the_interval(self):
        card = self.client.get("/api/srs/queue/?deck=vocab&level=N5").json()["cards"][0]
        item_id = card["item"]["id"]

        first = self.client.post("/api/srs/review/", {
            "deck": "vocab", "item_id": item_id, "grade": "good"}, format="json").json()
        self.assertEqual(first["interval_days"], 1)
        self.assertEqual(first["state"], "review")
        self.assertTrue(first["correct"])
        self.assertGreater(first["xp_awarded"], 0)

        second = self.client.post("/api/srs/review/", {
            "deck": "vocab", "item_id": item_id, "grade": "good"}, format="json").json()
        self.assertEqual(second["interval_days"], 6)

        third = self.client.post("/api/srs/review/", {
            "deck": "vocab", "item_id": item_id, "grade": "good"}, format="json").json()
        self.assertGreater(third["interval_days"], 6)

    def test_again_resets_progress_and_returns_card_soon(self):
        card = self.client.get("/api/srs/queue/?deck=kanji").json()["cards"][0]
        item_id = card["item"]["id"]
        self.client.post("/api/srs/review/", {
            "deck": "kanji", "item_id": item_id, "grade": "good"}, format="json")
        lapsed = self.client.post("/api/srs/review/", {
            "deck": "kanji", "item_id": item_id, "grade": "again"}, format="json").json()

        self.assertFalse(lapsed["correct"])
        self.assertEqual(lapsed["repetitions"], 0)
        self.assertEqual(lapsed["interval_days"], 0)
        self.assertEqual(lapsed["state"], "learning")
        self.assertEqual(lapsed["lapses"], 1)
        self.assertEqual(lapsed["xp_awarded"], 0)
        # Карточка должна вернуться в этом же сеансе, а не через сутки.
        self.assertIsNotNone(lapsed["repeat_in_minutes"])

    def test_review_requires_auth_and_valid_deck(self):
        self.client.credentials()
        anon = self.client.get("/api/srs/queue/?deck=vocab")
        self.assertEqual(anon.status_code, 401)

        self.auth(username="taro", email="taro@example.com")
        bad = self.client.get("/api/srs/queue/?deck=nonsense")
        self.assertEqual(bad.status_code, 400)

    def test_dashboard_reports_deck_stats_and_daily_goal(self):
        card = self.client.get("/api/srs/queue/?deck=vocab").json()["cards"][0]
        self.client.post("/api/srs/review/", {
            "deck": "vocab", "item_id": card["item"]["id"], "grade": "good"}, format="json")

        body = self.client.get("/api/profile/").json()
        self.assertEqual(body["srs"]["vocab"]["started"], 1)
        self.assertGreater(body["srs"]["vocab"]["catalog"], 0)
        self.assertGreater(body["daily"]["xp"], 0)
        self.assertEqual(body["daily"]["goal"], 50)
        self.assertEqual(body["level"]["level"], 1)
        self.assertIsNotNone(body["lessons"]["next"])
