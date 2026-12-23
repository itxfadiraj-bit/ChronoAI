from datetime import date,timedelta
from dataclasses import asdict
from html import escape
from pathlib import Path
import pandas as pd
import streamlit as st
from src.engine import COLUMNS,DAYS,Lesson,minutes,conflicts,solve,ics
from src.importer import extract,select,local_ai

st.set_page_config(page_title="ChronoAI | University Scheduling",page_icon="◈",layout="wide")
st.markdown("""<style>
[data-testid="stAppViewContainer"]{background:#f5f7fb}
[data-testid="stSidebar"]{background:#171b33;color:#fff}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{color:#edf0ff!important}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:9px 6px}
.block-container{max-width:1400px;padding-top:2rem}
[data-testid="stMetric"]{padding:18px 20px;background:white;border:1px solid #e4e7f0;border-radius:16px;box-shadow:0 4px 16px #26345208}
h1,h2,h3{letter-spacing:-0.035em}
.hero{background:linear-gradient(120deg,#25254d,#4841a4);border-radius:22px;padding:30px 34px;margin-bottom:25px;color:white;position:relative;overflow:hidden}
.hero:after{content:'';position:absolute;right:-30px;top:-140px;width:300px;height:300px;border:42px solid #ffffff13;border-radius:50%}
.hero h1{color:white;font-size:34px;margin:0 0 8px;line-height:1.2}
.hero p{color:#dbdcf6;margin:0;font-size:15px;max-width:570px}
.hero small{font-size:11px;letter-spacing:2px;color:#b4b3ff;font-weight:700;display:block;margin-bottom:13px}
.weekgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:11px;margin:15px 0 24px}
.day{min-height:176px;background:white;border:1px solid #e7e9f3;padding:11px;border-radius:15px}
.day-title{font-size:13px;font-weight:750;color:#515a74;border-bottom:1px solid #e7e9f3;padding:6px 0 10px;margin-bottom:10px}
.lesson{border-left:3px solid #6755e7;background:#f0efff;padding:9px;margin:8px 0;border-radius:7px;color:#24234d}
.lesson b{font-size:13px;display:block;overflow-wrap:anywhere}.lesson span{font-size:11px;color:#5a5f7e;display:block;margin-top:3px}
.empty{font-size:12px;color:#8992a8;padding-top:8px}
[data-testid="stDataFrame"]{border:1px solid #e4e7f0;border-radius:12px}
</style>""",unsafe_allow_html=True)

ROOT=Path(__file__).parent
def frame(rows):
    return pd.DataFrame([asdict(r) if isinstance(r,Lesson) else r for r in rows],columns=COLUMNS).fillna("")
def read_rows(df):
    valid=[]; errors=[]
    for i,row in enumerate(df.to_dict("records"),1):
        if not any(str(v).strip() for v in row.values()): continue
        try: valid.append(Lesson.from_row(row))
        except Exception as e: errors.append(f"Row {i}: {e}")
    return valid,errors
def commit(df):
    rows,errors=read_rows(df.fillna(""))
    if errors:
        for err in errors: st.error(err)
        return False
    st.session_state.rows=rows
    st.session_state.rev+=1
    return True
def grid(rows,days):
    out='<div class="weekgrid">'
    for day in days:
        out+=f'<div class="day"><div class="day-title">{escape(day)}</div>'
        items=sorted((r for r in rows if r.day==day),key=lambda r:r.start)
        for r in items: out+=f'<div class="lesson"><b>{escape(r.course)}</b><span>{escape(r.start)} – {escape(r.end)}</span><span>{escape(r.section)} · {escape(r.room or "Room TBD")}</span><span>{escape(r.faculty)}</span></div>'
        if not items: out+='<div class="empty">No classes</div>'
        out+='</div>'
    st.markdown(out+'</div>',unsafe_allow_html=True)
def page_header(title,desc):
    st.title(title); st.caption(desc)
def editor(df,key):
    return st.data_editor(df,num_rows="dynamic",hide_index=True,width="stretch",key=key,column_config={
        "day":st.column_config.SelectboxColumn("Day",options=DAYS),
        "start":st.column_config.TextColumn("Start · HH:MM"),"end":st.column_config.TextColumn("End · HH:MM")
    })
if "rows" not in st.session_state:
    st.session_state.rows=[]; st.session_state.rev=0
if "candidate" not in st.session_state: st.session_state.candidate=None
with st.sidebar:
    st.markdown("## ◈ ChronoAI")
    st.caption("University scheduling workspace")
    page=st.radio("Workspace",["Overview","My timetable","AI document import","Schedule optimizer","Repair schedule","Evaluation"],label_visibility="collapsed")
    st.divider()
    st.caption("DEVELOPMENT WORKSPACE")
    if st.button("Load sample timetable",width="stretch"):
        rows,_=read_rows(pd.read_csv(ROOT/"samples/timetable.csv").fillna(""))
        st.session_state.rows=rows; st.session_state.rev+=1
        st.session_state.candidate=None
        st.success("Sample loaded")
    st.caption("Local session • Export to retain your work")
rows=st.session_state.rows

if page=="Overview":
    st.markdown('<div class="hero"><small>CHRONOAI / SCHEDULING STUDIO</small><h1>Your week, thoughtfully organized.</h1><p>Plan academic schedules, extract timetables from documents and resolve resource conflicts with an intelligent scheduling engine.</p></div>',unsafe_allow_html=True)
    a,b,c,d=st.columns(4)
    a.metric("Class sessions",len(rows)); b.metric("Sections",len({r.section for r in rows})); c.metric("Rooms",len({r.room for r in rows if r.room})); d.metric("Resource conflicts",len(conflicts(rows)))
    st.subheader("Weekly overview")
    sections=["All sections"]+sorted({r.section for r in rows})
    section=st.selectbox("View section",sections)
    grid([r for r in rows if section=="All sections" or r.section==section],DAYS[:6]+(["Sunday"] if any(r.day=="Sunday" for r in rows) else []))
    if not rows: st.info("Load the sample timetable from the sidebar, import your own file, or add lessons manually.")
    if conflicts(rows): st.warning("This schedule contains overlapping resources. Open Schedule optimizer to resolve them.")

elif page=="My timetable":
    page_header("My timetable","Add, edit, or remove individual sessions. Save before navigating.")
    df=editor(frame(rows),"edit_"+str(st.session_state.rev))
    if st.button("Save timetable",type="primary"):
        if commit(df): st.success("Timetable saved for this session."); st.rerun()
    issues=conflicts(rows)
    if issues: st.warning(f"{len(issues)} resource conflicts"); st.dataframe(issues,hide_index=True)
    st.subheader("Export")
    a,b=st.columns(2)
    a.download_button("Download CSV",frame(rows).to_csv(index=False),"chronoai_timetable.csv","text/csv",disabled=not rows)
    monday=date.today()-timedelta(days=date.today().weekday())
    start=b.date_input("First Monday of semester",monday)
    if start.weekday()==0: b.download_button("Download Calendar (.ics)",ics(rows,start),"chronoai.ics","text/calendar",disabled=not rows)
    else: b.info("Select a Monday.")

elif page=="AI document import":
    page_header("Document import","Extract your section from an existing timetable, review it, then add it to your workspace.")
    f=st.file_uploader("Upload timetable",type=["csv","xlsx","xls","docx","pdf","png","jpg","jpeg","webp","bmp","txt"])
    a,b=st.columns([2,1])
    prompt=a.text_area("Tell AI what to extract",placeholder="Extract only Section A8 from this file. Keep course, days, times, faculty and classroom.")
    section=b.text_input("Section (optional)",placeholder="A8")
    mode=st.radio("Extraction mode",["Structured tables / OCR (local)","AI prompt (local Ollama)"],horizontal=True)
    model=st.text_input("Ollama model name",value="qwen2.5:3b") if mode.startswith("AI") else ""
    if mode.startswith("AI"): st.caption("Requires Ollama running locally with this model installed. No documents are sent to a cloud API.")
    else: st.caption("Supports recognizable column headers and section filtering. For irregular tables or raw OCR text, use the AI mode or edit manually.")
    if st.button("Extract timetable",type="primary",disabled=f is None):
        try:
            with st.spinner("Reading document…"):
                text,table=extract(f.getvalue(),f.name)
                st.session_state.raw=text
                if mode.startswith("AI"): table=local_ai(text,prompt,model)
                st.session_state.imported=select(table,prompt,section)
                st.session_state.import_rev=st.session_state.get("import_rev",0)+1
        except Exception as e: st.error(f"Extraction failed: {e}. You can use the manual editor.")
    if "raw" in st.session_state:
        with st.expander("Extracted source text"): st.text_area("Source",st.session_state.raw[:50000],height=220,disabled=True)
    if "imported" in st.session_state:
        st.subheader("Review extracted entries")
        st.caption("Confirm every row against your document. Missing times and sections must be corrected; blank resource fields require completion for university-wide optimization.")
        if not st.session_state.imported: st.warning("No matching structured rows; add rows below or try AI prompt extraction.")
        df=editor(frame(st.session_state.imported),"import_"+str(st.session_state.import_rev))
        action=st.radio("Save imported entries",["Replace current timetable","Append to current timetable"],horizontal=True)
        if st.button("Confirm and save",type="primary"):
            if commit(pd.concat([frame(rows),df],ignore_index=True) if action.startswith("Append") else df):
                st.success("Imported timetable saved to your session.")

elif page in ("Schedule optimizer","Repair schedule"):
    is_repair=page=="Repair schedule"
    page_header(page,"Preserve preferred class times while resolving hard resource constraints." if not is_repair else "Block unavailable resources and search for the least disruptive alternative.")
    if not rows: st.info("Add or import sessions first.")
    else:
        st.caption("Every row represents one required class session and its original/preferred time. Add repeated sessions as separate rows. Rooms and faculty must be known.")
        room_text=st.text_input("Available rooms (comma-separated)",", ".join(sorted({r.room for r in rows if r.room}|{"R101","R102","R103"})))
        rooms=list(dict.fromkeys(x.strip() for x in room_text.split(",") if x.strip()))
        days=st.multiselect("Teaching days",DAYS,default=DAYS[:6])
        blocked=[]
        if is_repair:
            kind=st.radio("Unavailable resource",["room","faculty"],horizontal=True)
            names=rooms if kind=="room" else sorted({r.faculty for r in rows if r.faculty})
            target=st.selectbox("Resource",names) if names else ""
            off=st.selectbox("Unavailable on",DAYS)
            if target: blocked=[(kind,target,off)]
        if st.button("Find conflict-free schedule",type="primary",disabled=not rooms or not days or (is_repair and not blocked)):
            if any(not r.faculty or not r.room for r in rows): st.error("Complete every faculty and room field in My timetable before optimization.")
            else:
                with st.spinner("Searching feasible timetable assignments…"):
                    output,metrics=solve(rows,rooms,days,blocked)
                    st.session_state.candidate=(output,metrics,st.session_state.rev,page)
        candidate=st.session_state.candidate
        if candidate and candidate[2]==st.session_state.rev and candidate[3]==page:
            output,m,_,_=candidate
            a,b,c,d=st.columns(4)
            a.metric("Scheduled",f"{m['scheduled']}/{m['requested']}"); b.metric("Conflicts",m["conflicts"]); c.metric("Preferences retained",f"{m['preference_pct']}%"); d.metric("Solve time",f"{m['seconds']:.3f}s")
            if m["unscheduled"]: st.error("Unscheduled: "+", ".join(m["unscheduled"]))
            if m["search_limited"]: st.warning("Search budget reached. Best feasible result shown; global optimality is not guaranteed.")
            st.dataframe(frame(output),hide_index=True,width="stretch")
            grid(output,days)
            if st.button("Apply this schedule",disabled=m["scheduled"]!=m["requested"]):
                st.session_state.rows=output; st.session_state.rev+=1; st.session_state.candidate=None; st.rerun()

else:
    page_header("Algorithm evaluation","Compare first-fit greedy scheduling with heuristic CSP search and utility optimization.")
    if not rows: st.info("Load or create a timetable first.")
    elif st.button("Run baseline comparison",type="primary"):
        rooms=sorted({r.room for r in rows if r.room}|{"R101","R102","R103"})
        if any(not r.faculty or not r.room for r in rows): st.error("Complete resource fields first.")
        else:
            out=[]
            for mode in ("greedy","optimized"):
                _,m=solve(rows,rooms,mode=mode); out.append({"algorithm":mode,**m})
            metrics=pd.DataFrame(out)
            st.dataframe(metrics,hide_index=True)
            st.bar_chart(metrics.set_index("algorithm")["preference_pct"])
            st.caption("Preference score rewards original day (6), time (4), room (2); maximum 12 points per requested session. Compare completeness alongside conflicts; unassigned classes are not conflicts.")
            st.download_button("Download results",metrics.to_csv(index=False),"evaluation.csv","text/csv")
