
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from datetime import timedelta
from django.utils import timezone
from django.db.models import Count

from study_mate.models import Question


def create_weekly_activity_chart(user):

    today = timezone.localdate()
    start_date = today - timedelta(days=6)

    questions = Question.objects.filter(
        user=user,
        created_at__date__gte=start_date,
        created_at__date__lte=today
    ).values("created_at__date").annotate(
        total=Count("id")
    )

    question_counts = {
        item["created_at__date"]: item["total"]
        for item in questions
    }

    dates = [
        start_date + timedelta(days=i)
        for i in range(7)
    ]

    labels = [day.strftime("%a") for day in dates]
    totals = [question_counts.get(day, 0) for day in dates]

    fig, ax = plt.subplots(figsize=(9, 4))

    ax.bar(
        labels,
        totals,
        color="#6478f5",
        width=0.5
    )

    ax.set_title("Learning Activity - Last 7 Days")
    ax.set_ylabel("Questions Asked")
    ax.set_xlabel("Days")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()

    return fig
