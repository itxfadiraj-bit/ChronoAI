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

def preference(a,b):
    # A repair is less disruptive if it preserves time and weekday; room changes are cheaper.
    return 6*(a.day==b.day)+4*(a.start==b.start)+2*(a.room.casefold()==b.room.casefold())

def feasible(a,assigned,blocked):
    if any(a.day==d and ((kind=="room" and a.room.casefold()==value.casefold()) or (kind=="faculty" and a.faculty.casefold()==value.casefold())) for kind,value,d in blocked): return False
    return not any(overlap(a,b) and any(getattr(a,k) and getattr(a,k).casefold()==getattr(b,k).casefold() for k in ("section","faculty","room")) for b in assigned)

def domains(rows,rooms,days):
    result=[]
    for r in rows:
        duration=minutes(r.end)-minutes(r.start)
        options=[]
        for d in days:
            for s in sorted(set(range(8*60,18*60,30))|{minutes(r.start)}):
                if s+duration>19*60 or s<8*60: continue
                for room in rooms:
                    options.append(replace(r,day=d,start=clock(s),end=clock(s+duration),room=room))
        result.append(sorted(options,key=lambda x:(-preference(r,x),DAYS.index(x.day),x.start,x.room)))
    return result

def solve(rows,rooms,days=DAYS[:6],blocked=(),mode="optimized",limit=15000):
    t=perf_counter(); options=domains(rows,rooms,days)
    best={}; best_score=-1; nodes=0; exhausted=False
    # Greedy first-fit ignores preferences. It may leave unscheduled classes.
    if mode=="greedy":
        for i,opts in enumerate(options):
            for x in sorted(opts,key=lambda x:(DAYS.index(x.day),x.start,x.room)):
                nodes+=1
                if feasible(x,best.values(),blocked): best[i]=x; break
    else:
        # MRV + degree tie break, utility-ordered branching and branch-and-bound.
        maxscore=[max((preference(r,x) for x in opts),default=0) for r,opts in zip(rows,options)]
        def search(remaining,assigned,score):
            nonlocal best,best_score,nodes,exhausted
            if nodes>=limit or perf_counter()-t>3:
                exhausted=True; return
            nodes+=1
            if (len(assigned),score)>(len(best),best_score):
                best=assigned.copy(); best_score=score
            if not remaining: return
            if len(assigned)+len(remaining)<len(best): return
            if len(best)==len(rows) and score+sum(maxscore[i] for i in remaining)<=best_score: return
            choices=[(i,[x for x in options[i] if feasible(x,assigned.values(),blocked)]) for i in remaining]
            i,opts=min(choices,key=lambda pair:(len(pair[1]),-sum(rows[pair[0]].section.casefold()==rows[j].section.casefold() or rows[pair[0]].faculty.casefold()==rows[j].faculty.casefold() for j in remaining if j!=pair[0])))
            rest=[j for j in remaining if j!=i]
            for x in opts:
                assigned[i]=x
                search(rest,assigned,score+preference(rows[i],x))
                del assigned[i]
                if exhausted or (len(best)==len(rows) and best_score==sum(maxscore)): return
            if len(best)<len(rows): search(rest,assigned,score)
        search(list(range(len(rows))),{},0)
    result=[best[i] for i in sorted(best)]
    score=sum(preference(rows[i],v) for i,v in best.items())
    return result,dict(scheduled=len(result),requested=len(rows),conflicts=len(conflicts(result)),preference_pct=round(100*score/(12*len(rows)),2) if rows else 0,seconds=round(perf_counter()-t,4),nodes=nodes,search_limited=exhausted,unscheduled=[rows[i].course+" / "+rows[i].section for i in range(len(rows)) if i not in best])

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
