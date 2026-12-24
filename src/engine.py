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


@dataclass(frozen=True)
class ResourceBlock:
    """A full-day or partial-day room/faculty unavailability."""
    kind: str
    name: str
    day: str
    start: str | None = None
    end: str | None = None

    def __post_init__(self):
        if self.kind not in ("room", "faculty") or self.day not in DAYS:
            raise ValueError("Choose a valid resource type and weekday.")
        if self.name.strip().casefold() in UNKNOWN_RESOURCES:
            raise ValueError("Choose a known resource.")
        if (self.start is None) != (self.end is None):
            raise ValueError("Provide both block start and end, or neither for a full day.")
        if self.start is not None and minutes(self.start) >= minutes(self.end):
            raise ValueError("Unavailability end must be after start.")

    def matches(self, row):
        if row.day != self.day or getattr(row, self.kind).strip().casefold() != self.name.strip().casefold():
            return False
        return self.start is None or (
            minutes(row.start) < minutes(self.end) and minutes(self.start) < minutes(row.end)
        )


def assignment_same(a, b):
    """Whether the original assignment was retained, independent of time formatting."""
    return (a.day, minutes(a.start), minutes(a.end), a.room.strip().casefold()) == (
        b.day, minutes(b.start), minutes(b.end), b.room.strip().casefold()
    )


def repair_affected(rows, rooms, days, blocks, policy=DEFAULT_POLICY):
    """Return original zero-based session indices and all reasons for repair."""
    room_keys = {room.strip().casefold() for room in rooms}
    affected = defaultdict(list)
    for i, row in enumerate(rows):
        for block in blocks:
            if block.matches(row):
                window = "all day" if block.start is None else f"{block.start}–{block.end}"
                affected[i].append(f"{block.kind} {block.name} unavailable on {block.day} ({window})")
        if row.room.strip().casefold() not in room_keys:
            affected[i].append("Original room is not available")
        if row.day not in days:
            affected[i].append("Original day is not a teaching day")
        if minutes(row.start) < minutes(policy.earliest) or minutes(row.end) > minutes(policy.latest):
            affected[i].append("Original time is outside teaching hours")
    for pair in conflicts(rows):
        a, b = pair["lesson_1"] - 1, pair["lesson_2"] - 1
        affected[a].append(f"Original conflict with session {b+1}: {pair['resources']}")
        affected[b].append(f"Original conflict with session {a+1}: {pair['resources']}")
    return dict(affected)


def repair_schedule(rows, rooms, days=DAYS[:6], blocks=(), *, policy=DEFAULT_POLICY,
                    allow_move_unaffected=False, limit=15000, seconds_limit=3.0):
    """Repair resource outages with minimum disruption.

    Lexicographic objective: maximize assigned count, then unchanged sessions,
    then weighted preference points. By default, unaffected original sessions
    are hard-locked; unlocking them is an explicit user choice. A partial
    result must never replace the active timetable.
    """
    started = perf_counter()
    if limit < 1 or seconds_limit <= 0:
        raise ValueError("Search limits must be positive.")
    rows = [Lesson.from_row(asdict(r)) for r in rows]
    if any(resource_missing(r) for r in rows):
        raise ValueError("Complete instructor and room details before repair.")
    rooms = list(dict.fromkeys(r.strip() for r in rooms if r.strip().casefold() not in UNKNOWN_RESOURCES))
    days = list(dict.fromkeys(days))
    if any(day not in DAYS for day in days):
        raise ValueError("Choose valid teaching days.")
    blocks = tuple(blocks)
    if any(not isinstance(block, ResourceBlock) for block in blocks):
        raise ValueError("Use valid resource unavailability blocks.")
    affected = repair_affected(rows, rooms, days, blocks, policy)
    fixed = {i:r for i,r in enumerate(rows) if i not in affected and not allow_move_unaffected}
    movable = [i for i in range(len(rows)) if i not in fixed]
    live = {}
    for i, options in zip(movable, domains([rows[i] for i in movable], rooms, days, policy)):
        allowed = [x for x in options if not any(b.matches(x) for b in blocks)
                   and feasible(x, fixed.values(), ())]
        live[i] = sorted(allowed, key=lambda x: (
            not assignment_same(rows[i], x), -preference(rows[i], x, policy),
            abs(DAYS.index(x.day)-DAYS.index(rows[i].day)),
            abs(minutes(x.start)-minutes(rows[i].start)), x.start, x.room.casefold()
        ))
    best = fixed.copy()
    nodes = checks = 0
    limited = False

    def objective(assigned):
        return (len(assigned), sum(assignment_same(rows[i],x) for i,x in assigned.items()),
                sum(preference(rows[i],x,policy) for i,x in assigned.items()))

    best_value = objective(best)

    def consider(assigned):
        nonlocal best, best_value
        val = objective(assigned)
        if val > best_value:
            best, best_value = assigned.copy(), val

    def timed_out():
        nonlocal limited
        if perf_counter()-started >= seconds_limit:
            limited = True
        return limited

    # Keep a fast feasible incumbent even if the deeper search hits its budget.
    seed = fixed.copy()
    for i in sorted(live, key=lambda j:(len(live[j]),j)):
        for x in live[i]:
            if timed_out():
                break
            checks += 1
            if feasible(x,seed.values(),()):
                seed[i] = x
                break
        if limited:
            break
    consider(seed)

    def upper(assigned, remaining):
        current = objective(assigned)
        nonempty = [(i,opts) for i,opts in remaining.items() if opts]
        return (
            current[0] + len(nonempty),
            current[1] + sum(any(assignment_same(rows[i],x) for x in opts) for i,opts in nonempty),
            current[2] + sum(max(preference(rows[i],x,policy) for x in opts) for i,opts in nonempty),
        )

    theoretical = upper(fixed,live)

    def search(remaining, assigned):
        nonlocal nodes, checks, limited
        if best_value >= theoretical:
            return
        if nodes >= limit or timed_out():
            limited = True
            return
        nodes += 1
        consider(assigned)
        remaining = {i:v for i,v in remaining.items() if v}
        if not remaining or upper(assigned,remaining) <= best_value:
            return
        i = min(remaining,key=lambda j:(len(remaining[j]),j))
        rest = {j:v for j,v in remaining.items() if j!=i}
        for x in remaining[i]:
            if timed_out() or best_value >= theoretical:
                return
            filtered = {}
            for j,opts in rest.items():
                keep=[]
                for y in opts:
                    if timed_out():
                        return
                    checks += 1
                    if _compatible(x,y):
                        keep.append(y)
                filtered[j]=keep
            assigned[i]=x
            search(filtered,assigned)
            del assigned[i]
            if limited or best_value >= theoretical:
                return
        if len(best)<len(rows):
            search(rest,assigned)

    if best_value < theoretical and not limited:
        search(live,fixed.copy())

    output = [best[i] for i in sorted(best)]
    changes = [
        {"session_id":i+1,"course":rows[i].course,"section":rows[i].section,
         "original_day":rows[i].day,"original_start":rows[i].start,"original_end":rows[i].end,
         "original_room":rows[i].room,
         "new_day":x.day,"new_start":x.start,"new_end":x.end,"new_room":x.room,
         "reason":"; ".join(affected.get(i,["Unlocked to enable repair"]))}
        for i,x in sorted(best.items()) if not assignment_same(rows[i],x)
    ]
    count = len(rows)
    max_score=policy.max_points*count
    def pct(n):
        return round(100*n/count,2) if count else 0
    return output,dict(
        scheduled=len(output),requested=count,conflicts=len(conflicts(output)),
        complete=len(output)==count,search_limited=limited,optimality_proven=not limited,
        preference_pct=round(100*best_value[2]/max_score,2) if max_score else 0,
        objective_score=best_value[2],max_possible_score=max_score,
        seconds=round(perf_counter()-started,4),nodes=nodes,constraint_checks=checks,
        unscheduled=[rows[i].course+" / "+rows[i].section for i in range(count) if i not in best],
        unscheduled_ids=[i+1 for i in range(count) if i not in best],
        day_retained_pct=pct(sum(rows[i].day==x.day for i,x in best.items())),
        time_retained_pct=pct(sum(minutes(rows[i].start)==minutes(x.start) for i,x in best.items())),
        room_retained_pct=pct(sum(rows[i].room.casefold()==x.room.casefold() for i,x in best.items())),
        affected_sessions=[{"session_id":i+1,"course":rows[i].course,"section":rows[i].section,
                            "reason":"; ".join(reasons)} for i,reasons in sorted(affected.items())],
        affected_count=len(affected),locked_count=len(fixed),
        unchanged_count=best_value[1],changed_count=len(changes),changes=changes,
        unaffected_moved=sum(i not in affected and not assignment_same(rows[i],x) for i,x in best.items()),
        blocked_assignments=sum(any(b.matches(x) for b in blocks) for x in output),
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
