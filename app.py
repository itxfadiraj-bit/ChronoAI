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
:root{--ink:#14213a;--muted:#64748b;--line:#e1e7f0;--primary:#5946db;--nav:#111a30}
[data-testid="stAppViewContainer"]{background:#f4f6fb}
[data-testid="stHeader"]{background:transparent}
[data-testid="stToolbar"]{visibility:hidden}
[data-testid="stSidebar"]{background:var(--nav);color:#e6eaf5;border-right:0}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:1.1rem}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{color:#d8e1f2!important}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#a4b1c8!important}
[data-testid="stSidebar"] [role="radiogroup"]{gap:4px}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:12px 14px!important;border-radius:9px;min-height:44px;margin:0;transition:background .15s}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#26334d}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#38427a;box-shadow:inset 3px 0 #a99dff}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{color:#fff!important;font-weight:650}
[data-testid="stSidebar"] [role="radiogroup"] label>div:first-child{position:absolute;opacity:0;width:1px;height:1px;overflow:hidden}
[data-testid="stSidebar"] [role="radiogroup"] label:focus-within{outline:2px solid #c0b6ff;outline-offset:2px}
[data-testid="stSidebar"] [role="radiogroup"] label p{font-size:14px;margin:0;white-space:normal}
[data-testid="stSidebar"] [data-testid="stButton"] button{background:#25324c!important;color:#f8fafc!important;border:1px solid #52617b!important;border-radius:10px;min-height:44px}
[data-testid="stSidebar"] [data-testid="stButton"] button p{color:#fff!important;font-weight:600}
[data-testid="stSidebar"] [data-testid="stButton"] button:hover{background:#384777!important;border-color:#a99dff!important}
[data-testid="stSidebar"] [data-testid="stAlert"]{background:#263d3e;color:#d0fbe8}
.brand{display:flex;gap:12px;align-items:center;margin:8px 0 25px}
.brand-icon{display:grid;place-items:center;width:43px;height:43px;color:#fff;background:#6656e8;border-radius:13px;font-size:28px;font-weight:bold;flex:none}
.brand strong{display:block;letter-spacing:-.04em;color:#fff;font-size:23px;line-height:1.2}
.brand span{display:block;font-size:11px;color:#a9b5cc;margin-top:4px}
.nav-caption{font-size:11px;font-weight:700;color:#a4b1c8;letter-spacing:.09em;margin:12px 0 5px}
.block-container{max-width:1450px;padding-top:2.7rem;padding-bottom:3rem}
h1,h2,h3{letter-spacing:-.035em;color:var(--ink)}
[data-testid="stMetric"]{padding:19px 20px 16px;background:white;border:1px solid var(--line);border-radius:16px;box-shadow:0 5px 16px #26345206;min-height:109px}
[data-testid="stMetricLabel"] p{font-size:12px;font-weight:600;color:var(--muted)}
[data-testid="stMetricValue"]{font-weight:730;color:var(--ink);font-size:2.03rem;letter-spacing:-.045em}
.hero{background:linear-gradient(115deg,#171f3c 0%,#353975 65%,#5b4be8 100%);border-radius:20px;padding:29px 32px;margin:0 0 7px;color:white;position:relative;overflow:hidden;min-height:172px}
.hero:before,.hero:after{content:'';position:absolute;border:1px solid #ffffff24;border-radius:32px;transform:rotate(-28deg);pointer-events:none}
.hero:before{width:230px;height:230px;right:30px;top:-24px}
.hero:after{width:320px;height:320px;right:-10px;top:-70px}
.hero-content{position:relative;z-index:1;max-width:650px}
.hero h1{color:white;font-size:clamp(26px,4vw,38px);margin:0 0 10px;line-height:1.15;font-weight:730;letter-spacing:-.045em;padding:0}
.hero p{color:#d5dcf4;margin:0;font-size:14px;line-height:1.6;max-width:530px}
.hero .status{font-size:12px;color:#d5dcf4;margin-top:16px;display:flex;gap:8px;align-items:center}
.status-dot{width:8px;height:8px;border-radius:50%;background:#55e6bc;display:inline-block}
.status-dot.warn{background:#fbbf24}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button{border-radius:9px;min-height:42px;font-weight:650}
[data-testid="stButton"] button[kind="secondary"]{border:1px solid #dce3ee}
div[data-testid="stButton"] button:hover{border-color:#5946db}
[data-testid="stFileUploaderDropzone"]{border:1.5px dashed #a6b1e6;border-radius:14px;background:#f0f1fc;min-height:110px}
[data-testid="stDataFrame"],[data-testid="stDataEditor"]{border:1px solid var(--line);border-radius:12px;overflow:hidden}
.weekgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin:12px 0 16px}
.day{min-height:188px;background:#fff;border:1px solid var(--line);padding:12px;border-radius:13px}
.day-title{font-size:12px;font-weight:730;color:#23344e;border-bottom:1px solid var(--line);padding:1px 0 10px;margin-bottom:10px;display:flex;justify-content:space-between;gap:4px;align-items:center}
.day-count{font-size:10px;color:#65748b;font-weight:600;white-space:nowrap}
.lesson{border-left:3px solid var(--accent);background:var(--tint);padding:10px 8px;margin:8px 0;border-radius:8px;color:#16243d}
.lesson b{font-size:12.5px;display:block;overflow-wrap:anywhere;line-height:1.35}
.lesson span{font-size:11px;color:#52617b;display:block;margin-top:4px;overflow-wrap:anywhere}
.lesson .time{font-weight:700;color:#334155;font-size:10px;margin:0 0 4px}
.empty{font-size:12px;color:#8090a8;padding:14px 2px}
@media(max-width:700px){.hero{padding:23px 20px}.hero:before,.hero:after{opacity:.35}.block-container{padding:2rem 1rem}.weekgrid{grid-template-columns:repeat(2,minmax(0,1fr))}[data-testid="stMetric"]{padding:12px}}
@media(max-width:380px){.weekgrid{grid-template-columns:1fr}}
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
# Consistent, accessible subject colors; same course keeps the same accent.
PALETTE=[("#6356dc","#efedff"),("#0f8c83","#e9f8f4"),("#c27a27","#fff4e4"),("#3c7bd2","#eaf2fd"),("#bf5b87","#fcecf4"),("#598529","#eff7e6")]
def grid(rows,days):
    out='<div class="weekgrid">'
    for day in days:
        items=sorted((r for r in rows if r.day==day),key=lambda r:minutes(r.start))
        count=f"{len(items)} class"+("es" if len(items)!=1 else "")
        out+=f'<div class="day"><div class="day-title"><span>{escape(day)}</span><span class="day-count">{count}</span></div>'
        for r in items:
            accent,tint=PALETTE[sum(ord(ch) for ch in r.course.casefold()) % len(PALETTE)]
            out+=f'<div class="lesson" style="--accent:{accent};--tint:{tint}"><span class="time">{escape(r.start)} – {escape(r.end)}</span><b>{escape(r.course)}</b><span>{escape(r.section)} · {escape(r.room or "Room TBD")}</span><span>{escape(r.faculty or "Faculty TBD")}</span></div>'
        if not items: out+='<div class="empty">No classes scheduled</div>'
        out+='</div>'
    st.markdown(out+'</div>',unsafe_allow_html=True)
def page_header(title,desc):
    st.title(title); st.caption(desc)
def navigate(destination):
    st.session_state.navigation=destination
def editor(df,key):
    return st.data_editor(df,num_rows="dynamic",hide_index=True,width="stretch",key=key,column_config={
        "day":st.column_config.SelectboxColumn("Day",options=DAYS),
        "start":st.column_config.TextColumn("Start · HH:MM"),"end":st.column_config.TextColumn("End · HH:MM")
    })
if "rows" not in st.session_state:
    st.session_state.rows=[]; st.session_state.rev=0
if "candidate" not in st.session_state: st.session_state.candidate=None
PAGES=["Overview","My timetable","AI document import","Schedule optimizer","Repair schedule","Evaluation"]
NAV_LABELS={
    "Overview":"◈   Overview",
    "My timetable":"▦   My timetable",
    "AI document import":"↥   AI document import",
    "Schedule optimizer":"✦   Schedule optimizer",
    "Repair schedule":"↻   Repair schedule",
    "Evaluation":"▥   Evaluation",
}
with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon">◈</div><div><strong>ChronoAI</strong><span>University scheduling</span></div></div>',unsafe_allow_html=True)
    st.markdown('<div class="nav-caption">WORKSPACE</div>',unsafe_allow_html=True)
    page=st.radio("Workspace",PAGES,key="navigation",format_func=lambda value:NAV_LABELS[value],label_visibility="collapsed")
    st.divider()
    if st.button("Load sample timetable",width="stretch",icon=":material/calendar_add_on:"):
        rows,_=read_rows(pd.read_csv(ROOT/"samples/timetable.csv").fillna(""))
        st.session_state.rows=rows; st.session_state.rev+=1
        st.session_state.candidate=None
        st.success("Sample loaded")
    st.caption("Session only · Export to save your timetable.")
rows=st.session_state.rows

if page=="Overview":
    issues=len(conflicts(rows))
    status="No timetable loaded" if not rows else (f"{issues} resource conflicts need attention" if issues else "No resource conflicts detected")
    dot_class="status-dot warn" if issues or not rows else "status-dot"
    st.markdown(f'<div class="hero"><div class="hero-content"><h1>Timetable workspace</h1><p>Manage your university schedule, import class documents and resolve resource conflicts.</p><div class="status"><span class="{dot_class}"></span>{escape(status)}</div></div></div>',unsafe_allow_html=True)
    a,b,c,d=st.columns(4)
    a.metric("Class sessions",len(rows)); b.metric("Sections",len({r.section for r in rows})); c.metric("Rooms",len({r.room for r in rows if r.room})); d.metric("Resource conflicts",issues)
    st.subheader("Quick actions")
    a,b,c=st.columns(3)
    a.button("Build timetable",icon=":material/edit_calendar:",width="stretch",on_click=navigate,args=("My timetable",))
    b.button("Import with AI",icon=":material/upload_file:",width="stretch",on_click=navigate,args=("AI document import",))
    c.button("Optimize schedule",icon=":material/auto_awesome:",width="stretch",on_click=navigate,args=("Schedule optimizer",))
    st.subheader("Weekly timetable")
    sections=["All sections"]+sorted({r.section for r in rows})
    section=st.selectbox("View section",sections)
    visible=[r for r in rows if section=="All sections" or r.section==section]
    grid(visible,DAYS[:6]+(["Sunday"] if any(r.day=="Sunday" for r in visible) else []))
    if not rows: st.info("Start with the sample timetable in the sidebar, or add your own classes.")
    elif issues: st.warning("Overlapping resources detected. Use Optimize schedule to resolve them.")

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
