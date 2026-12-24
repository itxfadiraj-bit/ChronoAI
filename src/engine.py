"""Constraint satisfaction, heuristic search, and utility of schedules."""
from dataclasses import dataclass, replace, asdict
from time import perf_counter
from collections import defaultdict
import re

DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
COLUMNS = ["course","section","faculty","room","day","start","end"]
def minutes(s):
    h,m=map(int,str(s).split(":")); 
    if not (0 <= h < 24 and 0 <= m < 60): raise ValueError("Invalid time")
    return h*60+m
def clock(n):
    return f"{n//60:02}:{n%60:02}"
@dataclass(frozen=True)
class Lesson:
    course: str
    section: str
    faculty: str
    room: str
    day: str
    start: str
    end: str
    @classmethod
    def from_row(cls,row):
        obj=cls(*(str(row.get(k,"") or "").strip() for k in COLUMNS))
        if not obj.course or not obj.section: raise ValueError("Course and section required")
        if obj.day not in DAYS: raise ValueError("Use full weekday names")
        if minutes(obj.end)<=minutes(obj.start): raise ValueError("End must be after start")
        return obj

def overlap(a,b):
    return a.day==b.day and minutes(a.start)<minutes(b.end) and minutes(b.start)<minutes(a.end)

def conflicts(rows):
    notes=[]
    for i,a in enumerate(rows):
        for j,b in enumerate(rows[:i]):
            if overlap(a,b):
                same=[k for k in ("section","faculty","room") if getattr(a,k) and getattr(a,k).casefold()==getattr(b,k).casefold()]
                if same: notes.append({"lesson_1":j+1,"lesson_2":i+1,"resources":", ".join(same)})
    return notes

@dataclass(frozen=True)
class SchedulePolicy:
    """Finite search domain and transparent utility weights."""
    earliest: str = "08:00"
    latest: str = "19:00"
    slot_minutes: int = 30
    day_weight: int = 6
    time_weight: int = 4
    room_weight: int = 2
    allow_room_changes: bool = True

    def __post_init__(self):
        if minutes(self.earliest) >= minutes(self.latest):
            raise ValueError("Teaching end must be after start.")
        if type(self.slot_minutes) is not int or not 5 <= self.slot_minutes <= 120:
            raise ValueError("Choose a slot interval between 5 and 120 minutes.")
        weights = (self.day_weight, self.time_weight, self.room_weight)
        if any(type(w) is not int or not 0 <= w <= 100 for w in weights) or not sum(weights):
            raise ValueError("Preference weights must be non-negative integers with a positive total.")

    @property
    def max_points(self):
        return self.day_weight + self.time_weight + self.room_weight


DEFAULT_POLICY = SchedulePolicy()
UNKNOWN_RESOURCES = {"", "tba", "tbd", "unknown", "n/a", "none", "-"}


def resource_missing(row):
    """An unknown room or teacher cannot support verified university-wide scheduling."""
    return any(getattr(row, k).strip().casefold() in UNKNOWN_RESOURCES for k in ("room", "faculty"))


def preference(a, b, policy=DEFAULT_POLICY):
    return (
        policy.day_weight * (a.day == b.day)
        + policy.time_weight * (minutes(a.start) == minutes(b.start))
        + policy.room_weight * (a.room.strip().casefold() == b.room.strip().casefold())
    )


def _compatible(a, b):
    return not (
        overlap(a, b)
        and any(getattr(a, k) and getattr(a, k).strip().casefold() == getattr(b, k).strip().casefold()
                for k in ("section", "faculty", "room"))
    )


def feasible(a, assigned, blocked):
    if any(
        a.day == day and kind in ("room", "faculty")
        and getattr(a, kind).strip().casefold() == value.strip().casefold()
        for kind, value, day in blocked
    ):
        return False
    return all(_compatible(a, b) for b in assigned)


def domains(rows, rooms, days, policy=DEFAULT_POLICY, blocked=()):
    """Preserve durations, honour actual available rooms and prune blocked values."""
    result = []
    low, high = minutes(policy.earliest), minutes(policy.latest)
    total = 0
    for r in rows:
        duration = minutes(r.end) - minutes(r.start)
        allowed_rooms = rooms if policy.allow_room_changes else [
            room for room in rooms if room.casefold() == r.room.casefold()
        ]
        starts = sorted(set(range(low, high, policy.slot_minutes)) | {minutes(r.start)})
        options = []
        for day in days:
            for start in starts:
                if start < low or start + duration > high:
                    continue
                for room in allowed_rooms:
                    x = replace(r, day=day, start=clock(start), end=clock(start + duration), room=room)
                    if feasible(x, (), blocked):
                        options.append(x)
                        total += 1
                        if total > 250_000:
                            raise ValueError("Search domain is too large. Limit rooms, days or sessions, or use a larger slot interval.")
        result.append(sorted(options, key=lambda x: (-preference(r, x, policy), DAYS.index(x.day), x.start, x.room.casefold())))
    return result


def solve(rows, rooms, days=DAYS[:6], blocked=(), mode="optimized", limit=15000,
          *, policy=DEFAULT_POLICY, seconds_limit=3.0):
    """First maximize scheduled sessions, then utility. Search is budget-bounded.

    Optimized search starts with a preference-first feasible incumbent,
    uses MRV, degree tie-breaking and forward checking, and prunes branches
    that cannot beat the incumbent. An incomplete result never claims that
    all classes were scheduled.
    """
    t = perf_counter()
    if mode not in ("optimized", "greedy"):
        raise ValueError("Unknown scheduling algorithm.")
    if limit < 1 or seconds_limit <= 0:
        raise ValueError("Search limits must be positive.")
    rows = [Lesson.from_row(asdict(row)) for row in rows]
    if any(resource_missing(r) for r in rows):
        raise ValueError("Complete all instructor and room details (including TBA) before optimization.")
    # Preserve first spelling of each room; never introduce fictional rooms.
    rooms = list({r.strip().casefold(): r.strip() for r in reversed(list(rooms))
                  if r.strip().casefold() not in UNKNOWN_RESOURCES}.values())[::-1]
    days = list(dict.fromkeys(days))
    if any(day not in DAYS for day in days):
        raise ValueError("Choose valid teaching days.")
    blocked = tuple(blocked)
    if any(kind not in ("room", "faculty") or day not in DAYS or not value.strip()
           for kind, value, day in blocked):
        raise ValueError("Invalid resource unavailability.")
    options = domains(rows, rooms, days, policy, blocked)
    best = {}
    best_score = 0
    nodes = 0
    exhausted = False
    total_checks = 0

    def out_of_time():
        nonlocal exhausted
        if perf_counter() - t >= seconds_limit:
            exhausted = True
        return exhausted

    def value(i, x):
        return preference(rows[i], x, policy)

    def consider(assigned, score):
        nonlocal best, best_score
        if (len(assigned), score) > (len(best), best_score):
            best, best_score = assigned.copy(), score

    def seed(chronological=False):
        nonlocal total_checks, nodes
        assigned = {}
        score = 0
        order = range(len(rows)) if chronological else sorted(range(len(rows)), key=lambda i: (len(options[i]), i))
        for i in order:
            if out_of_time():
                break
            vals = sorted(options[i], key=lambda x: (DAYS.index(x.day), x.start, x.room.casefold())) if chronological else options[i]
            for x in vals:
                if out_of_time():
                    break
                total_checks += 1
                if chronological:
                    nodes += 1
                if feasible(x, assigned.values(), ()):
                    assigned[i] = x
                    score += value(i, x)
                    break
        consider(assigned, score)

    if mode == "greedy":
        seed(chronological=True)
    else:
        seed()
        theoretical_score = sum(value(i, opts[0]) for i, opts in enumerate(options) if opts)
        degree = {
            i: sum(any(getattr(rows[i], k).casefold() == getattr(rows[j], k).casefold()
                       for k in ("section", "faculty"))
                   for j in range(len(rows)) if i != j)
            for i in range(len(rows))
        }

        def at_bound():
            return len(best) == len(rows) and best_score == theoretical_score

        def search(live, assigned, score):
            nonlocal nodes, exhausted, total_checks
            if at_bound():
                return
            if nodes >= limit or out_of_time():
                exhausted = True
                return
            nodes += 1
            consider(assigned, score)
            # A zero-domain variable cannot be assigned in this branch.
            live = {i: vals for i, vals in live.items() if vals}
            if not live:
                return
            ceiling_count = len(assigned) + len(live)
            if ceiling_count < len(best):
                return
            ceiling_score = score + sum(value(i, vals[0]) for i, vals in live.items())
            if ceiling_count == len(best) and ceiling_score <= best_score:
                return
            i = min(live, key=lambda idx: (len(live[idx]), -degree[idx], idx))
            rest = {j: vals for j, vals in live.items() if j != i}
            for x in live[i]:
                if at_bound() or out_of_time():
                    return
                # Forward checking: remove incompatible future values immediately.
                next_live = {}
                for j, vals in rest.items():
                    keep = []
                    for y in vals:
                        if out_of_time():
                            return
                        total_checks += 1
                        if _compatible(x, y):
                            keep.append(y)
                    next_live[j] = keep
                assigned[i] = x
                search(next_live, assigned, score + value(i, x))
                del assigned[i]
                if exhausted or at_bound():
                    return
            # Skip a variable only when needed to find a better partial schedule.
            if len(best) < len(rows):
                search(rest, assigned, score)

        if not exhausted and not at_bound():
            search(dict(enumerate(options)), {}, 0)

    result = [best[i] for i in sorted(best)]
    count = len(rows)
    def percent(n):
        return round(100 * n / count, 2) if count else 0

    return result, dict(
        scheduled=len(result), requested=count, conflicts=len(conflicts(result)),
        preference_pct=round(100 * best_score / (policy.max_points * count), 2) if count else 0,
        seconds=round(perf_counter()-t, 4), nodes=nodes, search_limited=exhausted,
        unscheduled=[rows[i].course + " / " + rows[i].section for i in range(count) if i not in best],
        complete=len(result) == count,
        optimality_proven=mode == "optimized" and not exhausted,
        objective_score=best_score, max_possible_score=policy.max_points * count,
        constraint_checks=total_checks,
        day_retained_pct=percent(sum(rows[i].day == x.day for i, x in best.items())),
        time_retained_pct=percent(sum(minutes(rows[i].start) == minutes(x.start) for i, x in best.items())),
        room_retained_pct=percent(sum(rows[i].room.casefold() == x.room.casefold() for i, x in best.items())),
    )


def ics(rows,first_monday):
    from datetime import timedelta
    if first_monday.weekday()!=0: raise ValueError("Choose a Monday")
    def esc(x): return str(x).replace("\\","\\\\").replace(";","\\;").replace(",","\\,").replace("\n","\\n")
    lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//ChronoAI//Timetable//EN","CALSCALE:GREGORIAN"]
    from datetime import datetime,timezone
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    import uuid
    for r in rows:
        d=(first_monday+timedelta(days=DAYS.index(r.day))).strftime("%Y%m%d")
        lines += ["BEGIN:VEVENT",f"UID:{uuid.uuid4()}@chronoai",f"DTSTAMP:{stamp}",f"DTSTART:{d}T{r.start.replace(':','')}00",f"DTEND:{d}T{r.end.replace(':','')}00",f"SUMMARY:{esc(r.course+' • '+r.section)}",f"LOCATION:{esc(r.room)}",f"DESCRIPTION:{esc(r.faculty)}","RRULE:FREQ=WEEKLY;COUNT=16","END:VEVENT"]
    return "\r\n".join(lines+["END:VCALENDAR",""])
