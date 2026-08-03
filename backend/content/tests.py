"""Тесты админки: валидация инварианта «ровно один правильный вариант»."""
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from content.models import Question


class AdminAnswerValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content")
        cls.admin = User.objects.create_superuser(
            username="root", email="root@k.dev", password="Root_pass123"
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def _form_data(self, question, correct_flags):
        """Собирает POST-данные формы изменения вопроса с заданными флагами правильности."""
        opts = list(question.options.order_by("order", "id"))
        data = {
            # поля самого вопроса
            "kind": question.kind, "skill": question.skill,
            "jlpt_level": question.jlpt_level,
            "category": question.category, "difficulty": question.difficulty,
            "prompt": question.prompt, "glyph": question.glyph,
            "passage": question.passage, "audio_text": question.audio_text,
            "explanation": question.explanation,
            "is_published": "on" if question.is_published else "",
            "order": question.order,
            # management form инлайна
            "options-TOTAL_FORMS": str(len(opts)),
            "options-INITIAL_FORMS": str(len(opts)),
            "options-MIN_NUM_FORMS": "0",
            "options-MAX_NUM_FORMS": "1000",
        }
        for i, opt in enumerate(opts):
            data[f"options-{i}-id"] = opt.id
            data[f"options-{i}-question"] = question.id
            data[f"options-{i}-text"] = opt.text
            data[f"options-{i}-order"] = opt.order
            if correct_flags[i]:
                data[f"options-{i}-is_correct"] = "on"
        return data

    def test_rejects_zero_correct(self):
        q = Question.objects.prefetch_related("options").first()
        url = reverse("admin:content_question_change", args=[q.id])
        flags = [False] * q.options.count()
        resp = self.client.post(url, self._form_data(q, flags))
        self.assertEqual(resp.status_code, 200)  # форма вернулась с ошибкой
        self.assertContains(resp, "ровно один правильный вариант")

    def test_rejects_two_correct(self):
        q = Question.objects.prefetch_related("options").first()
        url = reverse("admin:content_question_change", args=[q.id])
        flags = [True, True] + [False] * (q.options.count() - 2)
        resp = self.client.post(url, self._form_data(q, flags))
        self.assertContains(resp, "ровно один правильный вариант")

    def test_accepts_exactly_one_correct(self):
        q = Question.objects.prefetch_related("options").first()
        url = reverse("admin:content_question_change", args=[q.id])
        flags = [True] + [False] * (q.options.count() - 1)
        resp = self.client.post(url, self._form_data(q, flags))
        self.assertEqual(resp.status_code, 302)  # успешное сохранение, редирект
