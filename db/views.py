from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import ListView, CreateView, DeleteView, UpdateView

from .forms import TaskForm, TagForm, RegisterForm
from .models import Task, Tag


class OwnedTaskMixin(LoginRequiredMixin):
    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user).prefetch_related("tags")


class TaskFormMixin(OwnedTaskMixin):
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs


class TaskListView(OwnedTaskMixin, ListView):
    model = Task
    template_name = "db/home.html"
    context_object_name = "tasks"
    paginate_by = 3

    def get_queryset(self):
        queryset = super().get_queryset()
        tag_filter = self.request.GET.get("tag", "")
        if tag_filter:
            queryset = queryset.filter(tags__owner=self.request.user, tags__name=tag_filter)
        search_query = self.request.GET.get("search", "")
        if search_query:
            queryset = queryset.filter(content__icontains=search_query)
        return queryset.order_by("is_done", "-created_at", "-pk").distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tags"] = Tag.objects.filter(owner=self.request.user)
        context["search_query"] = self.request.GET.get("search", "")
        if not context["tasks"]:
            context["no_tasks_message"] = "No tasks found"
        return context


@login_required
@require_POST
def toggle_task_status(request, pk):
    from django.db.models import Case, Value, When
    # Single atomic update; preserve other fields under concurrent edits.
    updated = Task.objects.filter(owner=request.user, pk=pk).update(
        is_done=Case(When(is_done=True, then=Value(False)), default=Value(True))
    )
    if not updated:
        from django.http import Http404
        raise Http404
    return redirect("todolist:home")


class TaskCreateView(TaskFormMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "db/task_form.html"
    success_url = reverse_lazy("todolist:home")


class TaskUpdateView(TaskFormMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = "db/task_edit.html"
    context_object_name = "task"
    success_url = reverse_lazy("todolist:home")


class TaskDeleteView(OwnedTaskMixin, DeleteView):
    model = Task
    template_name = "db/task_confirm_delete.html"
    context_object_name = "task"
    success_url = reverse_lazy("todolist:home")


@login_required
def tag_list(request):
    search_query = request.GET.get("search", "")
    tags = Tag.objects.filter(owner=request.user)
    if search_query:
        tags = tags.filter(name__icontains=search_query)
    paginator = Paginator(tags, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "db/tag_list.html", {
        "tags": page_obj,
        "search_query": search_query,
        "no_tags_message": "No Tags Found" if not page_obj else None,
    })


def save_tag_form(form):
    try:
        with transaction.atomic():
            form.save()
        return True
    except IntegrityError:
        form.add_error("name", "A tag with this name already exists.")
        return False


@login_required
def tag_create(request):
    form = TagForm(request.POST if request.method == "POST" else None, owner=request.user)
    if request.method == "POST" and form.is_valid() and save_tag_form(form):
        return redirect("todolist:tag-list")
    return render(request, "db/tag_create.html", {"form": form})


@login_required
def tag_edit(request, pk):
    tag = get_object_or_404(Tag, owner=request.user, pk=pk)
    form = TagForm(request.POST if request.method == "POST" else None, instance=tag, owner=request.user)
    if request.method == "POST" and form.is_valid() and save_tag_form(form):
        return redirect("todolist:tag-list")
    return render(request, "db/tag_update.html", {"form": form})


@login_required
def tag_confirm_delete(request, pk):
    tag = get_object_or_404(Tag, owner=request.user, pk=pk)
    if request.method == "POST":
        tag.delete()
        return redirect("todolist:tag-list")
    return render(request, "db/tag_confirm_delete.html", {"tag": tag})


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "db/register.html"
    success_url = reverse_lazy("login")
