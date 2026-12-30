"""Say which methods the ready-made classes of Django and its REST framework answer by themselves."""

from __future__ import annotations

VIEW = ("get", "post", "put", "patch", "delete")  # The methods of a view,
SET = ("list", "create", "retrieve", "update", "partial_update", "destroy")  # and those of a set of views.

# What each class writes: `get` answers by itself, and `post>create` only hands the request on to the other method.
GIVES = {name: dict((method + ">").split(">")[:2] for method in methods.split()) for methods, names in (
    ("", """View APIView GenericAPIView MethodView ViewSet GenericViewSet ViewSetMixin AccessMixin LoginRequiredMixin PermissionRequiredMixin UserPassesTestMixin SuccessMessageMixin
            ContextMixin TemplateResponseMixin SingleObjectMixin MultipleObjectMixin SingleObjectTemplateResponseMixin MultipleObjectTemplateResponseMixin FormMixin ModelFormMixin"""),
    ("get", """TemplateView DetailView ListView BaseDetailView BaseListView ArchiveIndexView YearArchiveView MonthArchiveView WeekArchiveView DayArchiveView TodayArchiveView
               DateDetailView PasswordResetDoneView PasswordResetCompleteView PasswordChangeDoneView"""),
    ("get post>get put>get patch>get delete>get", "RedirectView"), ("post", "LogoutView"), ("delete post>delete", "DeletionMixin"), ("get post delete", "DeleteView BaseDeleteView"),
    ("get post put>post", """FormView CreateView UpdateView ProcessFormView BaseFormView BaseCreateView BaseUpdateView LoginView PasswordChangeView PasswordResetView
                             PasswordResetConfirmView"""),
    ("list", "ListModelMixin"), ("create", "CreateModelMixin"), ("retrieve", "RetrieveModelMixin"), ("update partial_update>update", "UpdateModelMixin"), ("destroy", "DestroyModelMixin"),
    ("get>list list", "ListAPIView"), ("post>create create", "CreateAPIView"), ("get>retrieve retrieve", "RetrieveAPIView"), ("delete>destroy destroy", "DestroyAPIView"),
    ("put>update patch>partial_update partial_update>update update", "UpdateAPIView"), ("get>list list post>create create", "ListCreateAPIView"),
    ("get>retrieve retrieve put>update patch>partial_update partial_update>update update", "RetrieveUpdateAPIView"),
    ("get>retrieve retrieve delete>destroy destroy", "RetrieveDestroyAPIView"),
    ("get>retrieve retrieve put>update patch>partial_update partial_update>update update delete>destroy destroy", "RetrieveUpdateDestroyAPIView"),
    ("list retrieve", "ReadOnlyModelViewSet"), ("list create retrieve update partial_update>update destroy", "ModelViewSet")) for name in names.split()}
