from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from .forms import TaskForm, TagForm
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError
from .models import Tag, Task
from django.utils import timezone
from datetime import timedelta


# Models tests
class TagModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="fixture-owner")
        self.tag = Tag.objects.create(owner=self.user, name="Test Tag")

    def test_tag_unique(self):
        tag_2 = Tag(owner=self.user, name="Test Tag")
        with self.assertRaises(IntegrityError), transaction.atomic():
            tag_2.save()


class TaskModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="fixture-owner")
        self.tag1 = Tag.objects.create(owner=self.user, name="Work")
        self.tag2 = Tag.objects.create(owner=self.user, name="Home")

        self.task = Task.objects.create(owner=self.user,
            content="Finish the project",
            deadline=timezone.now() + timedelta(days=1),
            is_done=False
        )
        self.task.tags.add(self.tag1, self.tag2)

    def test_task_tags(self):
        task = self.task
        self.assertIn(self.tag1, task.tags.all())
        self.assertIn(self.tag2, task.tags.all())

    def test_task_is_done_toggle(self):
        task = self.task
        task.is_done = True
        task.save()
        self.assertTrue(task.is_done)

    def test_task_deadline(self):
        task = self.task
        self.assertEqual(task.deadline.date(), (timezone.now() + timedelta(days=1)).date())


# View tests
class TaskViewTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password")
        self.client.login(username="testuser", password="password")
        self.tag = Tag.objects.create(owner=self.user, name="Test Tag")
        self.task = Task.objects.create(owner=self.user,
            content="Test task 1",
            created_at=timezone.now(),
            is_done=False
        )
        self.task.tags.add(self.tag)

    def test_task_list_view(self):
        response = self.client.get(reverse("todolist:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test task 1")
        self.assertContains(response, "Tags")

    def test_task_create_view(self):
        response = self.client.get(reverse("todolist:task-create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Create a New Task")
        response = self.client.post(reverse("todolist:task-create"), {
            "content": "New Task",
            "tags": [self.tag.pk],
            "is_done": False
        })
        self.assertRedirects(response, reverse("todolist:home"))
        task = Task.objects.get(content="New Task")
        self.assertEqual(task.content, "New Task")

    def test_task_update_view(self):
        response = self.client.get(reverse("todolist:task-edit", args=[self.task.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit Task")
        response = self.client.post(reverse("todolist:task-edit", args=[self.task.pk]), {
            "content": "Updated Task",
            "tags": [self.tag.pk],
            "is_done": True
        })
        self.assertRedirects(response, reverse("todolist:home"))
        self.task.refresh_from_db()
        self.assertEqual(self.task.content, "Updated Task")

    def test_task_delete_view(self):
        response = self.client.get(reverse("todolist:task-delete", args=[self.task.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Are you sure you want to delete")
        response = self.client.post(reverse("todolist:task-delete", args=[self.task.pk]))
        self.assertRedirects(response, reverse("todolist:home"))
        with self.assertRaises(Task.DoesNotExist):
            Task.objects.get(pk=self.task.pk)


class TaskStatusToggleViewTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password")
        self.client.login(username="testuser", password="password")
        self.tag = Tag.objects.create(owner=self.user, name="Test Tag")
        self.task = Task.objects.create(owner=self.user,
            content="Test task 1",
            created_at=timezone.now(),
            is_done=False
        )
        self.task.tags.add(self.tag)

    def test_toggle_task_status_to_done(self):
        response = self.client.post(reverse("todolist:toggle-task", args=[self.task.pk]))
        self.assertRedirects(response, reverse("todolist:home"))
        self.task.refresh_from_db()
        self.assertTrue(self.task.is_done)

    def test_toggle_task_status_to_undone(self):
        self.task.is_done = True
        self.task.save()

        response = self.client.post(reverse("todolist:toggle-task", args=[self.task.pk]))
        self.assertRedirects(response, reverse("todolist:home"))
        self.task.refresh_from_db()
        self.assertFalse(self.task.is_done)


class TagViewTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password")
        self.client.login(username="testuser", password="password")
        self.tag = Tag.objects.create(owner=self.user, name="Test Tag")

    def test_tag_list_view(self):
        response = self.client.get(reverse("todolist:tag-list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tags")
        self.assertContains(response, self.tag.name)

    def test_tag_create_view(self):
        response = self.client.get(reverse("todolist:tag-create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Add New Tag")
        response = self.client.post(reverse("todolist:tag-create"), {
            "name": "New Tag"
        })
        self.assertRedirects(response, reverse("todolist:tag-list"))
        tag = Tag.objects.get(name="New Tag")
        self.assertEqual(tag.name, "New Tag")

    def test_tag_update_view(self):
        response = self.client.get(reverse("todolist:tag-edit", args=[self.tag.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit Tag")
        response = self.client.post(reverse("todolist:tag-edit", args=[self.tag.pk]), {
            "name": "Updated Tag"
        })
        self.assertRedirects(response, reverse("todolist:tag-list"))
        self.tag.refresh_from_db()
        self.assertEqual(self.tag.name, "Updated Tag")

    def test_tag_delete_view(self):
        response = self.client.get(reverse("todolist:tag-delete", args=[self.tag.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Are you sure you want to delete")
        response = self.client.post(reverse("todolist:tag-delete", args=[self.tag.pk]))
        self.assertRedirects(response, reverse("todolist:tag-list"))
        with self.assertRaises(Tag.DoesNotExist):
            Tag.objects.get(pk=self.tag.pk)


class TaskFilterTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")
        self.tag1 = Tag.objects.create(owner=self.user, name="Work")
        self.tag2 = Tag.objects.create(owner=self.user, name="Personal")
        self.task1 = Task.objects.create(owner=self.user, content="Task 1", is_done=False)
        self.task2 = Task.objects.create(owner=self.user, content="Task 2", is_done=False)
        self.task1.tags.add(self.tag1)
        self.task2.tags.add(self.tag2)

    def test_filter_by_tag(self):
        response = self.client.get(reverse("todolist:home"), {"tag": "Work"})
        self.assertContains(response, "Task 1")
        self.assertNotContains(response, "Task 2")

    def test_filter_by_no_tag(self):
        response = self.client.get(reverse("todolist:home"), {"tag": ""})
        self.assertContains(response, "Task 1")
        self.assertContains(response, "Task 2")


class TaskSearchTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")
        self.task1 = Task.objects.create(owner=self.user, content="Task 1", is_done=False)
        self.task2 = Task.objects.create(owner=self.user, content="Task 2", is_done=True)
        self.task3 = Task.objects.create(owner=self.user, content="Important Task 3", is_done=False)
        self.task4 = Task.objects.create(owner=self.user, content="Task 4", is_done=True)

    def test_search_task_content(self):
        response = self.client.get(reverse("todolist:home"), {"search": "Task"})

        self.assertContains(response, "Task 1")
        self.assertContains(response, "Task 4")
        self.assertContains(response, "Important Task 3")
        self.assertNotContains(response, "Task 2")
        params = {"search": response.context["search_query"], "page": 2}
        self.assertContains(self.client.get(reverse("todolist:home"), params), "Task 2")

        self.assertNotContains(response, "Non-existing Task")

    def test_search_task_content_empty_result(self):
        response = self.client.get(reverse("todolist:home"), {"search": "Non-existing"})

        self.assertNotContains(response, "Task 1")
        self.assertNotContains(response, "Task 2")
        self.assertNotContains(response, "Important Task 3")

        self.assertContains(response, "No tasks found")

    def test_search_task_with_tag(self):
        tag = Tag.objects.create(owner=self.user, name="Important")
        self.task1.tags.add(tag)
        self.task3.tags.add(tag)

        response = self.client.get(reverse("todolist:home"), {"search": "Task", "tag": "Important"})

        self.assertContains(response, "Task 1")
        self.assertContains(response, "Important Task 3")

        self.assertNotContains(response, "Task 2")
        self.assertNotContains(response, "Task 4")

    def test_search_task_empty_search(self):
        response = self.client.get(reverse("todolist:home"), {"search": ""})

        self.assertContains(response, "Task 1")
        self.assertContains(response, "Task 4")
        self.assertContains(response, "Important Task 3")
        self.assertNotContains(response, "Task 2")
        params = {"search": response.context["search_query"], "page": 2}
        self.assertContains(self.client.get(reverse("todolist:home"), params), "Task 2")


class TagSearchTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")
        Tag.objects.create(owner=self.user, name="Work")
        Tag.objects.create(owner=self.user, name="Personal")
        Tag.objects.create(owner=self.user, name="Shopping")

    def test_search_tags(self):
        response = self.client.get(reverse("todolist:tag-list") + "?search=Work")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Work")
        self.assertNotContains(response, "Personal")
        self.assertNotContains(response, "Shopping")

        response = self.client.get(reverse("todolist:tag-list") + "?search=Personal")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Personal")
        self.assertNotContains(response, "Work")
        self.assertNotContains(response, "Shopping")

    def test_no_tags_found(self):
        response = self.client.get(reverse("todolist:tag-list") + "?search=NonExistentTag")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No Tags Found")
        self.assertNotContains(response, "Work")
        self.assertNotContains(response, "Personal")
        self.assertNotContains(response, "Shopping")


# Form tests
class TaskFormTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="fixture-owner")
        self.tag = Tag.objects.create(owner=self.user, name="Test Tag")

    def test_valid_task_form(self):
        form_data = {
            "content": "Test Task",
            "tags": [self.tag.pk],
            "is_done": False
        }
        form = TaskForm(data=form_data, owner=self.user)
        self.assertTrue(form.is_valid())

    def test_invalid_task_form(self):
        form_data = {
            "content": "",
            "tags": [self.tag.pk],
            "is_done": False
        }
        form = TaskForm(data=form_data, owner=self.user)
        self.assertFalse(form.is_valid())


class TagFormTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="form-owner")

    def test_valid_tag_form(self):
        form_data = {"name": "New Tag"}
        form = TagForm(data=form_data, owner=self.user)
        self.assertTrue(form.is_valid())

    def test_invalid_tag_form(self):
        form_data = {"name": ""}
        form = TagForm(data=form_data, owner=self.user)
        self.assertFalse(form.is_valid())


# Auth tests
class AuthenticationTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="password")

    def test_login_view(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)

    def test_login_user(self):
        response = self.client.post(reverse("login"), {
            "username": "testuser",
            "password": "password"
        })
        self.assertRedirects(response, reverse("todolist:home"))

    def test_logout_view(self):
        self.client.login(username="testuser", password="password")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertTemplateUsed(response, "registration/logged_out.html")


# Template tests
class TemplateTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")

    def test_home_template(self):
        response = self.client.get(reverse("todolist:home"))
        self.assertTemplateUsed(response, "db/home.html")
        self.assertContains(response, "Todo List")

    def test_sidebar_template(self):
        response = self.client.get(reverse("todolist:home"))
        self.assertContains(response, "Navigation:")

    def test_tag_list_template(self):
        response = self.client.get(reverse("todolist:tag-list"))
        self.assertContains(response, "Tags")


# Other tests
class HomePagePaginationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")

    def test_task_pagination(self):
        for i in range(15):
            Task.objects.create(owner=self.user, content=f"Task {i}", is_done=False)

        response = self.client.get(reverse("todolist:home"))
        self.assertContains(response, "Next")
        self.assertNotContains(response, "Previous")

        response = self.client.get(reverse("todolist:home") + "?page=5")
        self.assertNotContains(response, "Next")
        self.assertContains(response, "Previous")

        response = self.client.get(reverse("todolist:home") + "?page=2")
        self.assertContains(response, "Next")
        self.assertContains(response, "Previous")


class TagPaginationTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass")
        self.client.login(username="testuser", password="testpass")
        for i in range(15):
            Tag.objects.create(owner=self.user, name=f"Tag {i + 1}")

    def test_pagination_on_tag_list_page(self):
        response = self.client.get(reverse("todolist:tag-list"))

        self.assertEqual(len(response.context["tags"]), 10)
        self.assertTemplateUsed(response, "db/tag_list.html")

    def test_pagination_second_page(self):
        response = self.client.get(reverse("todolist:tag-list") + "?page=2")

        self.assertEqual(len(response.context["tags"]), 5)
        self.assertTemplateUsed(response, "db/tag_list.html")

    def test_search_with_pagination(self):
        response = self.client.get(reverse("todolist:tag-list") + "?search=Tag 1")

        self.assertContains(response, "Tag 1")
        self.assertTemplateUsed(response, "db/tag_list.html")

        self.assertEqual(len(response.context["tags"]), 7)

    def test_pagination_with_search(self):
        response = self.client.get(reverse("todolist:tag-list") + "?search=Tag&page=2")

        self.assertTemplateUsed(response, "db/tag_list.html")
        self.assertEqual([tag.name for tag in response.context["tags"]], ["Tag 5", "Tag 6", "Tag 7", "Tag 8", "Tag 9"])
        self.assertContains(response, "search=Tag")
        self.assertEqual(len(response.context["tags"]), 5)

class IsolationTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="SyntheticA-4821")
        self.bob = User.objects.create_user(username="bob", password="SyntheticB-4821")
        self.atag = Tag.objects.create(owner=self.alice, name="AliceTag")
        self.btag = Tag.objects.create(owner=self.bob, name="BobPrivateTag")
        self.atask = Task.objects.create(owner=self.alice, content="Alice task")
        self.btask = Task.objects.create(owner=self.bob, content="Bob private task")
        self.atask.tags.add(self.atag)
        self.btask.tags.add(self.btag)
        self.client.force_login(self.alice)

    def test_list_and_search_do_not_leak(self):
        for path in [reverse("todolist:home"), reverse("todolist:home") + "?search=Bob", reverse("todolist:home") + "?tag=BobPrivateTag", reverse("todolist:tag-list")]:
            result = self.client.get(path)
            self.assertEqual(result.status_code, 200)
            self.assertNotContains(result, "BobPrivateTag")
            self.assertNotContains(result, "Bob private task")

    def test_other_user_task_get_and_post_return_404(self):
        for name in ["task-edit", "task-delete"]:
            url = reverse("todolist:" + name, args=[self.btask.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {"content": "hijack"}).status_code, 404)
        url = reverse("todolist:toggle-task", args=[self.btask.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.btask.refresh_from_db()
        self.assertEqual(self.btask.content, "Bob private task")
        self.assertFalse(self.btask.is_done)

    def test_other_user_tag_get_and_post_return_404(self):
        for name in ["tag-edit", "tag-delete"]:
            url = reverse("todolist:" + name, args=[self.btag.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {"name": "hijack"}).status_code, 404)
        self.btag.refresh_from_db()
        self.assertEqual(self.btag.name, "BobPrivateTag")

    def test_forged_foreign_tag_on_create_and_edit(self):
        for url in [reverse("todolist:task-create"), reverse("todolist:task-edit", args=[self.atask.pk])]:
            result = self.client.post(url, {"content": "Attempt", "tags": [self.btag.pk]})
            self.assertEqual(result.status_code, 200)
            self.assertIn("tags", result.context["form"].errors)
            self.assertFalse(Task.objects.filter(content="Attempt").exists())
        self.assertEqual(list(self.atask.tags.all()), [self.atag])

    def test_user_cannot_assign_owner_via_post(self):
        result = self.client.post(reverse("todolist:task-create"), {"content": "Mine", "tags": [self.atag.pk], "owner": self.bob.pk})
        self.assertRedirects(result, reverse("todolist:home"))
        self.assertEqual(Task.objects.get(content="Mine").owner, self.alice)

    def test_tags_unique_per_owner(self):
        self.assertTrue(TagForm(data={"name": "BobPrivateTag"}, owner=self.alice).is_valid())
        self.assertFalse(TagForm(data={"name": "AliceTag"}, owner=self.alice).is_valid())
        Tag.objects.create(owner=self.alice, name="BobPrivateTag")
        self.assertEqual(Tag.objects.filter(name="BobPrivateTag").count(), 2)

    def test_relation_guard_on_direct_and_reverse_add(self):
        with self.assertRaises(ValidationError), transaction.atomic():
            self.atask.tags.add(self.btag)
        with self.assertRaises(ValidationError), transaction.atomic():
            self.btag.tasks.add(self.atask)
        self.assertEqual(list(self.atask.tags.all()), [self.atag])

    def test_get_toggle_does_not_mutate(self):
        self.assertEqual(self.client.get(reverse("todolist:toggle-task", args=[self.atask.pk])).status_code, 405)
        self.atask.refresh_from_db()
        self.assertFalse(self.atask.is_done)

    def test_get_delete_does_not_mutate(self):
        self.assertEqual(self.client.get(reverse("todolist:task-delete", args=[self.atask.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("todolist:tag-delete", args=[self.atag.pk])).status_code, 200)
        self.assertTrue(Task.objects.filter(pk=self.atask.pk).exists())
        self.assertTrue(Tag.objects.filter(pk=self.atag.pk).exists())

    def test_csrf_guard(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.alice)
        url = reverse("todolist:toggle-task", args=[self.atask.pk])
        self.assertEqual(strict.post(url).status_code, 403)
        page = strict.get(reverse("todolist:home"))
        self.assertEqual(page.status_code, 200)
        token = strict.cookies["csrftoken"].value
        self.assertEqual(strict.post(url, {"csrfmiddlewaretoken": token}).status_code, 302)
        self.atask.refresh_from_db()
        self.assertTrue(self.atask.is_done)

    def test_anonymous_redirects(self):
        self.client.logout()
        for name, args in [("home", []), ("tag-list", []), ("task-edit", [self.atask.pk]), ("task-delete", [self.atask.pk]), ("tag-edit", [self.atag.pk])]:
            result = self.client.get(reverse("todolist:" + name, args=args))
            self.assertEqual(result.status_code, 302)
            self.assertTrue(result.url.startswith(reverse("login")))

    def test_registration_and_login(self):
        self.client.logout()
        result = self.client.post(reverse("todolist:register"), {
            "username": "new_user", "email": "synthetic@example.invalid",
            "password1": "UniqueExample-5420", "password2": "UniqueExample-5420",
        })
        self.assertRedirects(result, reverse("login"))
        self.assertTrue(User.objects.filter(username="new_user").exists())
        self.assertTrue(self.client.login(username="new_user", password="UniqueExample-5420"))
        result = self.client.get(reverse("todolist:home"))
        self.assertContains(result, "No tasks found")

    def test_filter_pagination_retained(self):
        for n in range(4):
            task = Task.objects.create(owner=self.alice, content=f"Search & task {n}")
            task.tags.add(self.atag)
        result = self.client.get(reverse("todolist:home"), {"tag": self.atag.name, "search": "Search & task"})
        self.assertContains(result, "tag=AliceTag")
        self.assertContains(result, "search=Search%20%26%20task")
        self.assertEqual(result.context["paginator"].count, 4)
        self.assertEqual(len(result.context["tasks"]), 3)
        next_result = self.client.get(reverse("todolist:home"), {"tag": self.atag.name, "search": "Search & task", "page": 2})
        self.assertEqual(len(next_result.context["tasks"]), 1)

    def test_deadline_prefill_and_preservation(self):
        self.atask.deadline = timezone.now().replace(second=0, microsecond=0) + timedelta(days=1)
        self.atask.save()
        form = TaskForm(instance=self.atask, owner=self.alice)
        value = self.atask.deadline.strftime("%Y-%m-%dT%H:%M")
        self.assertIn(value, str(form["deadline"]))
        result = self.client.post(reverse("todolist:task-edit", args=[self.atask.pk]), {"content": "Changed", "deadline": value, "tags": [self.atag.pk]})
        self.assertEqual(result.status_code, 302)
        self.atask.refresh_from_db()
        self.assertEqual(self.atask.deadline.strftime("%Y-%m-%dT%H:%M"), value)


from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class LegacyMigrationSafetyTests(TransactionTestCase):
    def test_legacy_records_are_not_assigned_or_deleted(self):
        old = [("db", "0001_initial")]
        new = [("db", "0002_private_ownership")]
        executor = MigrationExecutor(connection)
        executor.migrate(old)
        legacy = executor.loader.project_state(old).apps.get_model("db", "Task")
        row = legacy.objects.create(content="Synthetic legacy task")
        try:
            with self.assertRaisesMessage(RuntimeError, "Existing task/tag ownership is unknown"):
                MigrationExecutor(connection).migrate(new)
            self.assertTrue(legacy.objects.filter(pk=row.pk, content="Synthetic legacy task").exists())
        finally:
            legacy.objects.all().delete()
            MigrationExecutor(connection).migrate(new)
