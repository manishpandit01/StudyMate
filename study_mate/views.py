import re
from tkinter import N

from django.contrib import messages
from django.http import request
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from study_mate.utils.charts import create_weekly_activity_chart

from .forms import QuestionForm, StudyMaterialForm, SubjectForm
from .models import Question, StudyMaterial, Subject
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Count,Q
from datetime import timedelta

from .rag.pipeline import answer_question

# Create your views here.


def signup_view(request):
    if request.method == "POST":

        full_name = request.POST.get("full_name", "")
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")
        terms = request.POST.get("terms")

    # Validation for empty fields
        if not full_name or not email or not password or not confirm_password:
            messages.error(request, "All fields are required.")
            return render(request, "study_mate/signup.html")

        if not terms:
            messages.error(request, "Please accept the Terms & Conditions.")
            return render(request, "study_mate/signup.html")

    # Check duplicate email
        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "This email is already registered.")
            return render(request, "study_mate/signup.html")

    # Check Password matching
        if password != confirm_password:
            messages.error(request, "Password do not match.")
            return render(request, "study_mate/signup.html")

        try:
            validate_password(password)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)
            return render(request, "study_mate/signup.html")

        if not full_name.replace(" ", "").isalpha():
            messages.error(request, "Name should contain only letters and spaces.")
            return render(request, "study_mate/signup.html")
        
        User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=full_name,
        )

        messages.success(request, "Account created sucessfully.Please log in.")
        return redirect("signup")

    return render(request, "study_mate/signup.html")


def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        remember = request.POST.get("remember")

        if not email or not password:
            messages.error(request, "Please enter email and password.")
            return render(request, "study_mate/login.html")

        user_obj = User.objects.filter(email__iexact=email).first()
        if user_obj:
            user = authenticate(request, username=user_obj.username, password=password)
        else:
            user=None
            
        if user is not None:
            login(request, user)

            if remember:
                request.session.set_expiry(1209600)  # 2 weeks
            else:
                request.session.set_expiry(0)

            return redirect("dashboard")
        else:
            messages.error(request, "Invalid email or password.")
    return render(request, "study_mate/login.html")


@login_required(login_url='login')
def dashboard_view(request):
    
    total_subjects = Subject.objects.filter(
        user=request.user
    ).count()

    total_materials = StudyMaterial.objects.filter(
        user=request.user
    ).count()

    total_questions = Question.objects.filter(
        user=request.user
    ).count()

    pending_review = Question.objects.filter(
        user=request.user
    ).filter(
        Q(answer__isnull=True) | Q(answer__exact="")
    ).count()

    # Recent questions
    recent_questions = Question.objects.filter(
        user=request.user
    ).select_related(
        "subject", "material"
    ).order_by("-created_at")[:5]

    # Recent subjects
    recent_subjects = Subject.objects.filter(
        user=request.user
    ).order_by("-created_at")[:3]

    # Study activity for the last 7 days
    today = timezone.localdate()
    daily_questions = []

    for i in range(6, -1, -1):
        day = today - timedelta(days=i)

        count = Question.objects.filter(
            user=request.user,
            created_at__date=day
        ).count()

        daily_questions.append({
            "label": day.strftime("%a"),
            "total": count,
            "height": max(count * 15, 5) if count else 5,
        })
        
        weekly_chart = create_weekly_activity_chart(request.user)

    context = {
        "total_subjects": total_subjects,
        "total_materials": total_materials,
        "total_questions": total_questions,
        "pending_review": pending_review,
        "recent_questions": recent_questions,
        "recent_subjects": recent_subjects,
        "daily_questions": daily_questions,
        "weekly_chart": weekly_chart,
    }
    
    return render(request, "study_mate/dashboard.html", context)


@login_required(login_url='login')
@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")


@login_required(login_url='login')
def subjects_view(request):
    if request.method == "POST" and request.POST.get("action") == "delete":
        subject_id = request.POST.get("subject_id")

        subject = get_object_or_404(
            Subject,
            id=subject_id,
            user=request.user
        )

        subject.delete()

        messages.success(request, "Subject deleted successfully.")
        return redirect("subjects")
    
    subjects = Subject.objects.filter(user=request.user)
    search_query = request.GET.get("q", "").strip()
    if search_query:
        subjects = subjects.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    semester = request.GET.get("semester", "")
    if semester in ["winter", "summer"]:
        subjects = subjects.filter(semester__iexact=semester)
        
    sort = request.GET.get("sort", "recent")
    if sort == "name":
        subjects = subjects.order_by("name")
    else:
        subjects = subjects.order_by("-created_at")

    if request.method == "POST":
        form = SubjectForm(request.POST)

        if form.is_valid():
            subject_name = form.cleaned_data["name"]
            
            if Subject.objects.filter(user=request.user, name__iexact=subject_name).exists():
                messages.error(request, "You already have a subject with this name.")
            else:
                subject = form.save(commit=False)
                subject.user = request.user
                subject.save()

                messages.success(request, "Subject added successfully.")
                return redirect("subjects")
    else:
        form = SubjectForm()
    
    

    context = {
            "subjects": subjects,
            "form": form,
            "search_query": search_query,
            "selected_semester": semester,
            "sort": sort,
                    }
    return render(request, "study_mate/subjects.html", context)


@login_required(login_url='login')
def subject_detail_view(request, subject_id):
    subject = get_object_or_404(
        Subject,
        id=subject_id,
        user=request.user)
    
    if request.method == "POST" and request.POST.get("action") == "delete_question":
        question = get_object_or_404(
            Question,
            id=request.POST.get("question_id"),
            subject=subject,
            user=request.user
        )

        if not question.answer:
            question.delete()
            messages.success(request, "Question deleted successfully.")
        else:
            messages.error(request, "Answered questions cannot be deleted here.")

        return redirect("subject_detail", subject_id=subject.id)
    
    total_materials = StudyMaterial.objects.filter(
        subject=subject,
        user=request.user
    ).count()

    total_answered = Question.objects.filter(
    subject=subject,
    user=request.user
    ).exclude(answer__isnull=True).exclude(answer="").order_by("-created_at").count()
    
    latest_answer = Question.objects.filter(
    subject=subject,
        user=request.user
        ).exclude(
        answer__isnull=True
        ).exclude(
        answer=""
        ).order_by("-created_at").first()
        
    all_questions = Question.objects.filter(
        subject=subject,
        user=request.user).order_by("-created_at")
    
    total_topics = 0

    return render(request,
                  "study_mate/subject_detail.html",
                  {"subject": subject,
                   "total_materials": total_materials,
                   "latest_answer": latest_answer,
                   "all_questions": all_questions,
                   "total_answered": total_answered,
                   "total_topics": total_topics}
                  )

@login_required(login_url='login')
def upload_study_material_view(request):
    
    if request.method == "POST" and request.POST.get("action") == "delete_material":
        material = get_object_or_404(
            StudyMaterial,
            id=request.POST.get("material_id"),
            user=request.user
        )

        material.file.delete(save=False)
        material.delete()

        messages.success(request, "Study material deleted successfully.")
        return redirect("upload")

    uploaded_materials = StudyMaterial.objects.filter(
        user=request.user
    ).order_by('-uploaded_at')
    
    uploaded_materials = StudyMaterial.objects.filter(
        user=request.user
    ).order_by('-uploaded_at')
    if request.method == "POST":
        form = StudyMaterialForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            material = form.save(commit=False)
            material.user = request.user
            allowed_extensions = ('.pdf', '.docx')
            file_name = material.file.name.lower()
           
            if material.file.size > 10 * 1024 * 1024:  # 10 MB limit
               form.add_error('file', "File size exceeds the 10MB limit.")
            elif not file_name.endswith(allowed_extensions):
                form.add_error('file', "Only PDF files and DOCX files are allowed.")
            else:
                material.save()
                messages.success(request, "Study material uploaded successfully.")
                return redirect("subject_detail", subject_id=material.subject.id)    
    else:
        form = StudyMaterialForm(user=request.user)
    return render(request, "study_mate/upload.html", {"form": form,
                                                      "uploaded_materials": uploaded_materials})

@login_required(login_url='login')
def ask_question_view(request):
    if request.method == "POST":
        form=QuestionForm(
         request.POST,
         user=request.user
        )
        
        if form.is_valid():
            question=form.save(commit=False)
            question.user=request.user
            question.save()
            
            if not question.material:
                messages.error(request, "Please select a study material to get an answer.")
                return redirect("ask_question")

            try:
                result = answer_question(question.material.file.path, question.question)
            except Exception as error:
                print("RAG error:", error)
                messages.error(request, "Your question was saved, but it could not be answered.")
                return redirect("ask_question")
            
            question.answer = result["answer"]
            question.sources=result["sources"]
            question.save(update_fields=["answer","sources"])
            request.session[f"sources_{question.id}"] = result["sources"]
            return redirect("answer_detail", question_id=question.id)
    else:
        form=QuestionForm(user=request.user)
        
    recent_questions=Question.objects.filter(
        user=request.user).select_related(
            "subject",
            "material"
    ).order_by("-created_at")[:4]
        
    return render(request,"study_mate/ask.html",
    {
        "form":form,
        "recent_questions":recent_questions
    }) 
    
@login_required(login_url='login')
def question_history_view(request):
    questions = Question.objects.filter(
        user=request.user
    ).select_related(
        "subject",
        "material"
    ).order_by("-created_at")
    
    search_query=request.GET.get("q", "").strip()
    if search_query:
        questions=questions.filter(
            Q(question__icontains=search_query)|
            Q(subject__name__icontains=search_query)
        )
        
    subject_id=request.GET.get("subject","")
    if subject_id.isdigit():
        questions=questions.filter(subject_id=subject_id)
        
    subjects=Subject.objects.filter(user=request.user)
    
    paginator=Paginator(questions,5)
    page_number=request.GET.get("page")
    page_obj=paginator.get_page(page_number)
    
    return render(
        request,
        "study_mate/history.html",
        {
            "page_obj":page_obj,
            "subjects":subjects,
            "search_query":search_query,
            "selected_subject":subject_id
        }
        
    )

@login_required(login_url='login')
def analtyics_view(request):
    user_questions=Question.objects.filter(user=request.user)
    total_questions=user_questions.count()
    unanswered_questions=user_questions.filter(
        Q(answer__isnull=True)| Q(answer__exact="")
    ).count()
    materials_used=StudyMaterial.objects.filter(
        user=request.user
    ).count()
    
    subject_stats=(
        user_questions.values("subject__name")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    
    most_asked_subject=(
        subject_stats[0]["subject__name"]
        if subject_stats else "No question yet"
    )
    
    most_asked_subject_count=(
        subject_stats[0]["total"]
        if subject_stats else 0
    )
    
    questions_by_subject=[]
    
    for item in subject_stats:
        item["percentage"]=round(
            (item["total"]/total_questions)*100
        ) if total_questions else 0
        
        questions_by_subject.append(item)
        
    today=timezone.localdate()
    daily_questions=[]
    
    for i in range(6,-1,-1):
        day=today-timedelta(days=i)
        count=user_questions.filter(
            created_at__date=day
        ).count()
        
        daily_questions.append({
            "label": day.strftime("%a"),
            "total": count,
            "height": max(count * 15, 5) if count else 5, 
        })
        
    unanswered_question_list = (
        user_questions
        .filter(Q(answer__isnull=True) | Q(answer__exact=""))
        .select_related("subject", "material")
        .order_by("-created_at")
    )

    return render(
        request,
        "study_mate/analytics.html",
        {
            "total_questions": total_questions,
            "most_asked_subject": most_asked_subject,
            "most_asked_subject_count": most_asked_subject_count,
            "unanswered_questions": unanswered_questions,
            "materials_used": materials_used,
            "questions_by_subject": questions_by_subject,
            "daily_questions": daily_questions,
            "unanswered_question_list": unanswered_question_list,

            # Not implemented until topic extraction and
            # retrieval evaluation are available.
            "most_asked_topics": [],
            "frequently_asked_topics": [],
            "retrieval_quality": 0,
        },
    )  
    
@login_required(login_url='login')
def answer_detail_view(request, question_id):

    question = get_object_or_404(
        Question.objects.select_related("subject", "material"),
        id=question_id,
        user=request.user
    )

    return render(
        request,
        "study_mate/answer.html",
        {
            "question": question,
            "sources": question.sources,
            "confidence_score": None,
        }
    )

@login_required(login_url='login')
def settings_view(request):
    if request.method=="POST":
        form_type=request.POST.get("form_type")
        
        if form_type=="profile":
            full_name=request.POST.get("full_name","").strip()
            email=request.POST.get("email","").strip().lower()
            
            
            
            if not full_name and not email:
                messages.error(request,"Please provide a full name or email to update your profile.")
            else:
                if full_name:
                    name_parts=full_name.split(maxsplit=1)
                    request.user.first_name=name_parts[0]
                    request.user.last_name=(name_parts[1] if len(name_parts)>1 else ""
                    )    
                if email:    
                    if request.user.__class__.objects.filter(email__iexact=email).exclude(id=request.user.id).exists():
                        messages.error(request,"This email is already in use.")
                        return redirect("settings")
                    request.user.email=email
                request.user.save()
                messages.success(request,"Profile updated successfully.")
        elif form_type=="password":
            current_password=request.POST.get("current_password","")
            new_password=request.POST.get("new_password","")
            confirm_password=request.POST.get("confirm_password","")
            
            if not request.user.check_password(current_password):
                messages.error(request,"Current password is incorrect.")
                
            elif new_password!=confirm_password:
                messages.error(request,"New password and confirm password do not match.")
                
            else:
                try:
                    validate_password(new_password, user=request.user)
                    request.user.set_password(new_password)
                    request.user.save()
                    update_session_auth_hash(request, request.user)  # Keep the user logged in after password change
                    messages.success(request,"Password updated successfully.")
                except ValidationError as error:
                    for message in error.messages:
                        messages.error(request,message)
        return redirect("settings")    
    
    
    recent_questions = Question.objects.filter(
        user=request.user
    ).order_by("-created_at")[:5]
                
    recent_materials = StudyMaterial.objects.filter(
        user=request.user
    ).order_by("-uploaded_at")[:5]

    return render(request,"study_mate/settings.html",{
            "recent_questions":recent_questions,
            "recent_materials":recent_materials,
})