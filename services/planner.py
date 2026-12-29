from datetime import timedelta


def build_plan(subjects, daily_hours, start, days=7):
    """Create a repeatable weekly plan, prioritizing weaker subjects and nearer exams."""
    days = max(1, min(30, days))
    weights = {}
    for s in subjects:
        weight = 1.35 if s.strength == "weak" else (.8 if s.strength == "strong" else 1)
        if s.exam_date:
            try:
                remaining = ( __import__("datetime").date.fromisoformat(s.exam_date) - start).days
                if 0 <= remaining <= 30:
                    weight *= 1.6
            except ValueError:
                pass
        weights[s.id] = weight
    ordered = sorted(subjects, key=lambda s: (-weights[s.id], s.name))
    plan = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        count = min(len(ordered), max(1, daily_hours))
        # Rotate the start subject to distribute subjects fairly over the week.
        rotation = (offset * count) % len(ordered)
        selected = (ordered[rotation:] + ordered[:rotation])[:count]
        slot = 0
        for subject in selected:
            plan.append({"subject": subject.name, "title": f"{subject.name} — focused study session",
                         "date": day.isoformat(), "start": f"{9 + slot * 2:02d}:00", "duration": 1,
                         "notes": "Review key ideas, practise a few questions, then note what to revisit."})
            slot += 1
    return plan
