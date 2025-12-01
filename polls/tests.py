from django.test import TestCase
from django.urls import reverse
import datetime
from django.utils import timezone

# Create your tests here.
from .models import Question


def create_question(question_text, days):
    """
    Helper: create a Question with the given `question_text` and published the
    given number of `days` offset to now (negative = past, positive = future).
    """
    time = timezone.now() + datetime.timedelta(days=days)
    return Question.objects.create(question_text=question_text, pub_date=time)


class QuestionModelTests(TestCase):
    def test_was_published_recently_with_future_question(self):
        future_question = create_question("Gələcək sual", days=30)
        self.assertIs(future_question.was_published_recently(), False)

    def test_was_published_recently_with_old_question(self):
        old_question = create_question("Köhnə sual", days=-30)
        self.assertIs(old_question.was_published_recently(), False)

    def test_was_published_recently_with_recent_question(self):
        recent_question = create_question("Yeni sual", days=-1)
        self.assertIs(recent_question.was_published_recently(), True)


class QuestionIndexViewTests(TestCase):
    def test_no_questions(self):
        response = self.client.get(reverse('polls:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No polls are available.")
        # assertQuerysetEqual bəzən mövcud olmur, daha sadə check edək:
        self.assertEqual(list(response.context['latest_question_list']), [])

    def test_past_question_shown(self):
        q = create_question("Keçmiş sual", days=-5)
        response = self.client.get(reverse('polls:index'))
        self.assertEqual(list(response.context['latest_question_list']), [q])

    def test_future_question_not_shown(self):
        create_question("Gələcək sual", days=5)
        response = self.client.get(reverse('polls:index'))
        self.assertContains(response, "No polls are available.")
        self.assertEqual(list(response.context['latest_question_list']), [])


class QuestionDetailViewTests(TestCase):
    def test_future_question_detail(self):
        future_question = create_question("Gələcək sual", days=5)
        url = reverse('polls:detail', args=(future_question.id,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_past_question_detail(self):
        past_question = create_question("Keçmiş sual", days=-5)
        url = reverse('polls:detail', args=(past_question.id,))
        response = self.client.get(url)
        self.assertContains(response, past_question.question_text)


class VoteViewTests(TestCase):
    def test_vote_increments(self):
        q = create_question("Vote test", days=-1)
        c1 = q.choice_set.create(choice_text="A", votes=0)
        c2 = q.choice_set.create(choice_text="B", votes=0)

        url = reverse('polls:vote', args=(q.id,))
        response = self.client.post(url, {'choice': c1.id})
        self.assertEqual(response.status_code, 302)

        c1.refresh_from_db()
        self.assertEqual(c1.votes, 1)

    def test_vote_no_selection_shows_error(self):
        q = create_question("Vote error test", days=-1)
        q.choice_set.create(choice_text="A", votes=0)

        url = reverse('polls:vote', args=(q.id,))
        response = self.client.post(url, {})  # no 'choice' provided
        self.assertEqual(response.status_code, 200)

        # HTML-escape ola biləcəyindən hər iki variantı yoxlayaq:
        self.assertTrue(
            ("You didn't select a choice." in response.content.decode())
            or ("You didn&#x27;t select a choice." in response.content.decode())
        )