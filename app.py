from datetime import date,timedelta,time
from dataclasses import asdict
from html import escape
from pathlib import Path
import sqlite3
import pandas as pd
import altair as alt
from openpyxl.utils.exceptions import IllegalCharacterError
import streamlit as st
from src.engine import COLUMNS,DAYS,Lesson,minutes,conflicts,solve,ics,SchedulePolicy,resource_missing,UNKNOWN_RESOURCES,ResourceBlock,repair_affected,repair_schedule
from src.importer import extract,select,local_ai
from src.storage import save_timetable,list_timetables,load_timetable,delete_timetable,DuplicateTimetableError
from src.exports import csv_bytes,xlsx_bytes
from src.benchmark import demo_cases,workspace_case,run_suite,summarize
from src import ai_assistant as ai
from src.import_workflow import document_token,semesters_for,sections_for,filter_document,unique_import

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
def lesson_form(key, existing=None, submit_label="Add class"):
    """Collect one class session using typed widgets and HTML-free user input."""
    def default_clock(value, fallback):
        if not value: return fallback
        n=minutes(value)
        return time(n//60,n%60)
    with st.form(key, border=True):
        a,b=st.columns(2)
        course=a.text_input("Course / subject *",value=existing.course if existing else "",placeholder="e.g. Artificial Intelligence",key=key+"_course")
        section=b.text_input("Section *",value=existing.section if existing else "",placeholder="e.g. A8",key=key+"_section")
        faculty=a.text_input("Instructor",value=existing.faculty if existing else "",placeholder="e.g. Maryam Afzal",key=key+"_faculty")
        room=b.text_input("Room",value=existing.room if existing else "",placeholder="e.g. R101",key=key+"_room")
        a,b,c=st.columns([1.2,1,1])
        day=a.selectbox("Day",DAYS,index=DAYS.index(existing.day) if existing else 0,key=key+"_day")
        start=b.time_input("Start time",value=default_clock(existing.start if existing else "",time(9,0)),step=300,key=key+"_start")
        end=c.time_input("End time",value=default_clock(existing.end if existing else "",time(10,15)),step=300,key=key+"_end")
        st.caption("* Required. Instructor and room are optional for personal planning, but needed for university-wide optimization.")
        submitted=st.form_submit_button(submit_label,type="primary",width="stretch")
    if not submitted: return None
    try:
        return Lesson.from_row(dict(course=course,section=section,faculty=faculty,room=room,day=day,start=start.strftime("%H:%M"),end=end.strftime("%H:%M")))
    except (ValueError,AttributeError) as e:
        st.error(str(e))
        return None

def save_manual(rows, message):
    """Commit a deliberate edit; previously calculated schedules become stale."""
    st.session_state.rows=list(rows)
    st.session_state.rev+=1
    st.session_state.candidate=None
    st.session_state.manual_feedback=message
    st.rerun()

def class_label(index, rows):
    r=rows[index]
    return f"{index+1}. {r.course} · {r.section} · {r.day} {r.start}–{r.end}"

def detailed_conflicts(rows, issues):
    records=[]
    for issue in issues:
        a,b=rows[issue["lesson_1"]-1],rows[issue["lesson_2"]-1]
        resources=[]
        for k,label in [("section","Section"),("faculty","Instructor"),("room","Room")]:
            if k in issue["resources"].split(", "):
                resources.append(f"{label}: {getattr(a,k)}")
        records.append({"First class":class_label(issue["lesson_1"]-1,rows),"Second class":class_label(issue["lesson_2"]-1,rows),"Shared resource":"; ".join(resources)})
    return pd.DataFrame(records,columns=["First class","Second class","Shared resource"])

def timetable_downloads(rows, key, *, calendar=False):
    """Export the entire selected timetable, not just the visible section."""
    a,b=st.columns(2)
    a.download_button("Download CSV",csv_bytes(rows),"chronoai_timetable.csv","text/csv",disabled=not rows,key=key+"_csv")
    try:
        b.download_button("Download Excel (.xlsx)",xlsx_bytes(rows),"chronoai_timetable.xlsx",
                          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                          disabled=not rows,key=key+"_xlsx")
    except (ValueError,IllegalCharacterError):
        b.error("Excel cannot export one or more characters. Edit the affected class details.")
    if calendar:
        monday=date.today()-timedelta(days=date.today().weekday())
        start=st.date_input("First Monday of semester",monday,key=key+"_monday")
        if start.weekday()==0:
            st.download_button("Download Calendar (.ics)",ics(rows,start),"chronoai.ics","text/calendar",disabled=not rows,key=key+"_ics")
        else:
            st.info("Select a Monday.")


def saved_timetables_page(rows):
    page_header("Saved timetables","Create named snapshots, reopen them later, or download a copy.")
    st.caption("Local single-user storage. Snapshots persist on this computer; workspace edits are not saved automatically. Do not use this database for public multi-user hosting.")
    notice=st.session_state.pop("saved_notice",None)
    if notice:
        st.success(notice)
    try:
        records=list_timetables()
    except (sqlite3.Error,OSError,ValueError) as e:
        st.error(f"Unable to open the local timetable database: {e}")
        return
    a,b,c=st.columns(3)
    a.metric("Saved timetables",len(records))
    b.metric("Active class sessions",len(rows))
    c.metric("Stored class sessions",sum(r.session_count for r in records))
    with st.container(border=True):
        st.subheader("Save current timetable")
        if not rows:
            st.info("Add, import or load class sessions before saving a snapshot.")
        name=st.text_input("Timetable name",placeholder="e.g. Fall 2026 Demo",max_chars=100,key="snapshot_name")
        existing=next((r for r in records if r.name.casefold()==name.strip().casefold()),None)
        overwrite=False
        if existing is not None:
            overwrite=st.checkbox(f"Overwrite the saved timetable: {existing.name}",
                                  key=f"snapshot_overwrite_{existing.id}_{existing.updated_at}_{st.session_state.rev}")
        if st.button("Save timetable",type="primary",width="stretch",
                     disabled=not rows or not name.strip() or (existing is not None and not overwrite)):
            try:
                save_timetable(name,rows,overwrite=overwrite)
                st.session_state.saved_notice=f"Saved {len(rows)} class sessions as {name.strip()}."
                st.rerun()
            except DuplicateTimetableError as e:
                st.warning(str(e))
            except (sqlite3.Error,OSError,ValueError) as e:
                st.error(f"Unable to save timetable: {e}")
    st.subheader("Your saved snapshots")
    if not records:
        st.info("No snapshots saved yet.")
        return
    st.dataframe(pd.DataFrame([{"Timetable":r.name,"Class sessions":r.session_count,
                                "Updated (UTC)":r.updated_at} for r in records]),
                 hide_index=True,width="stretch")
    by_id={r.id:r for r in records}
    chosen=st.selectbox("Select saved timetable",list(by_id),
                        format_func=lambda i:f"{by_id[i].name} · {by_id[i].session_count} sessions",
                        key="snapshot_selected")
    if chosen not in by_id:
        return
    selected=by_id[chosen]
    try:
        snapshot=load_timetable(chosen)
    except (sqlite3.Error,OSError,ValueError) as e:
        st.error(f"Unable to read saved timetable: {e}")
        return
    st.subheader("Snapshot preview")
    st.dataframe(frame(snapshot),hide_index=True,width="stretch")
    with st.expander("Weekly calendar preview"):
        grid(snapshot,DAYS[:6]+(["Sunday"] if any(r.day=="Sunday" for r in snapshot) else []))
    timetable_downloads(snapshot,"saved_export")
    st.divider()
    a,b=st.columns(2)
    with a:
        st.markdown("**Open in workspace**")
        confirmed=not rows or st.checkbox(f"Replace the {len(rows)} active class sessions.",
                    key=f"snapshot_load_{chosen}_{st.session_state.rev}")
        if st.button("Load saved timetable",type="primary",width="stretch",disabled=not confirmed):
            st.session_state.rows=list(snapshot)
            st.session_state.rev+=1
            st.session_state.candidate=None
            st.session_state.pop("import_preview",None)
            st.session_state.pop("manual_feedback",None)
            st.session_state.saved_notice=f"Loaded {selected.name}. Open My timetable or Overview to edit or view it."
            st.rerun()
        st.button("Open My timetable",on_click=navigate,args=("My timetable",),width="stretch")
    with b:
        st.markdown("**Delete snapshot**")
        st.caption("Deleting a snapshot does not delete the active workspace.")
        confirmed_delete=st.checkbox(f"Permanently delete {selected.name}.",key=f"snapshot_delete_{chosen}")
        if st.button("Delete saved timetable",width="stretch",disabled=not confirmed_delete):
            try:
                deleted=delete_timetable(chosen)
                st.session_state.saved_notice=f"Deleted {selected.name}." if deleted else "Snapshot was already removed."
                st.rerun()
            except (sqlite3.Error,OSError,ValueError) as e:
                st.error(f"Unable to delete timetable: {e}")


if "rows" not in st.session_state:
    st.session_state.rows=[]; st.session_state.rev=0
if "candidate" not in st.session_state: st.session_state.candidate=None
PAGES=["Overview","My timetable","Saved timetables","AI document import","Schedule optimizer","Repair schedule","Evaluation"]
NAV_LABELS={
    "Overview":"◈   Overview",
    "My timetable":"▦   My timetable",
    "Saved timetables":"▣   Saved timetables",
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
    st.caption("Local workspace · Save snapshots in Saved timetables.")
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
    page_header("My timetable","Build your schedule, review clashes, and export your classes.")
    rev=str(st.session_state.rev)
    issues=conflicts(rows)
    a,b,c=st.columns(3)
    a.metric("Class sessions",len(rows))
    b.metric("Subjects",len({r.course.casefold() for r in rows}))
    c.metric("Conflicting pairs",len(issues))
    feedback=st.session_state.pop("manual_feedback",None)
    if feedback: st.success(feedback)
    add_tab,manage_tab,bulk_tab=st.tabs(["Add class","Edit / delete","Bulk editor"])
    with add_tab:
        st.subheader("Add a class session")
        lesson=lesson_form("add_"+rev)
        if lesson:
            if lesson in rows: st.error("This exact class session is already in your timetable.")
            else: save_manual(rows+[lesson],"Class added. Check the conflict report below.")
    with manage_tab:
        if not rows: st.info("Add at least one class before editing.")
        else:
            selected=st.selectbox("Choose class",list(range(len(rows))),format_func=lambda i:class_label(i,rows),key="manage_idx_"+rev)
            lesson=lesson_form("edit_"+rev+"_"+str(selected),rows[selected],"Save changes")
            if lesson:
                if any(i!=selected and x==lesson for i,x in enumerate(rows)):
                    st.error("Another class already has these exact details.")
                else:
                    updated=list(rows); updated[selected]=lesson
                    save_manual(updated,"Class updated. Check the conflict report below.")
            confirm=st.checkbox("Confirm removal of this class",key="delete_confirm_"+rev+"_"+str(selected))
            if st.button("Delete selected class",icon=":material/delete:",disabled=not confirm,key="delete_"+rev+"_"+str(selected)):
                save_manual([r for i,r in enumerate(rows) if i!=selected],"Class deleted.")
    with bulk_tab:
        st.caption("Edit several sessions in the table, then save all changes.")
        df=editor(frame(rows),"edit_"+rev)
        if st.button("Save timetable",type="primary"):
            if commit(df):
                st.session_state.candidate=None
                st.session_state.manual_feedback="Timetable saved."
                st.rerun()
    st.divider()
    st.subheader("Conflict report")
    if issues:
        st.warning(f"{len(issues)} overlapping class pair(s). Review the shared resources or use the optimizer. Conflicting entries are retained so you can repair them.")
        st.dataframe(detailed_conflicts(rows,issues),hide_index=True,width="stretch")
        st.button("Resolve conflicts",type="primary",icon=":material/auto_awesome:",on_click=navigate,args=("Schedule optimizer",))
    elif rows:
        st.success("No detected section, instructor or room overlaps.")
    else:
        st.info("No timetable yet. Add a class to begin.")
    if any(not r.faculty or not r.room for r in rows):
        st.info("Some instructor or room fields are missing; those resources cannot be fully checked until completed.")
    st.subheader("Weekly timetable")
    if rows:
        sections=["All sections"]+sorted({r.section for r in rows})
        selected_section=st.selectbox("Filter by section",sections,key="manual_section")
        visible=[r for r in rows if selected_section=="All sections" or r.section==selected_section]
        grid(visible,DAYS[:6]+(["Sunday"] if any(r.day=="Sunday" for r in visible) else []))
        with st.expander("View all class details"):
            st.dataframe(frame(visible),hide_index=True,width="stretch")
    else:
        st.caption("Your timetable will appear here after adding a class.")
    st.subheader("Export")
    timetable_downloads(rows,"active_export",calendar=True)
    st.button("Save a named snapshot",on_click=navigate,args=("Saved timetables",))

elif page=="Saved timetables":
    saved_timetables_page(rows)

elif page=="AI document import":
    page_header("Document import","Read a timetable, choose your classes, then review and save the result.")
    notice=st.session_state.pop("import_notice",None)
    if notice:
        st.success(notice)
        st.button("Open my timetable",icon=":material/calendar_month:",on_click=navigate,args=("My timetable",))

    st.subheader("Upload a document")
    f=st.file_uploader("Timetable file",type=["csv","xlsx","xls","docx","pdf","png","jpg","jpeg","webp","bmp","txt"],key="source_upload")
    if f is None:
        st.session_state.pop("import_source",None)
        st.session_state.pop("import_preview",None)
        st.info("Choose an Excel, CSV, PDF, Word, image or text file to begin.")
    else:
        data=f.getvalue()
        token=document_token(data,f.name)
        source=st.session_state.get("import_source")
        if not source or source["token"]!=token:
            st.session_state.pop("import_source",None)
            st.session_state.pop("import_preview",None)
            source=None
        st.caption(f"{f.name} · {len(data)/1024:.1f} KB · Processed locally")
        if st.button("Read document",type="primary",icon=":material/description:",width="stretch"):
            st.session_state.pop("import_source",None)
            st.session_state.pop("import_preview",None)
            source=None
            try:
                with st.spinner("Reading tables and extracting text…"):
                    raw,candidates=extract(data,f.name)
                    source={"token":token,"raw":raw,"rows":candidates}
                    st.session_state.import_source=source
            except Exception as e:
                st.error(f"Could not read this file: {e}")

        if source:
            candidates=source["rows"]
            semesters=semesters_for(candidates)
            sections=sections_for(candidates)
            a,b,c=st.columns(3)
            a.metric("Detected sessions",len(candidates))
            b.metric("Section labels",len(sections))
            c.metric("Semesters detected",len(semesters))
            if "Detected weekly grid:" in source["raw"]:
                st.warning("Weekly grid detected: columns G–L are interpreted as Monday–Saturday and unmarked times 1–7 as PM. Verify these assumptions against your source.")
            if not candidates:
                st.warning("Text was read, but no recognizable timetable rows were found. Try local AI mode or add classes manually.")
            with st.expander("Review extracted source text"):
                st.text_area("Source",value=source["raw"][:50000],height=240,disabled=True,key="raw_"+token)
                st.download_button("Download extracted text",source["raw"],"extracted_timetable.txt","text/plain")
            st.divider()
            st.subheader("Choose classes")
            mode=st.radio("Extraction mode",["Structured filters","Text request (section / semester)","AI prompt (local Ollama)"],horizontal=True,key="import_mode_"+token)
            selection_sem,selection_section,prompt,model="","","",""
            ready=True
            if mode=="Structured filters":
                if not candidates:
                    ready=False
                left,right=st.columns(2)
                if semesters:
                    sem_options=semesters if len(semesters)==1 else ["Choose semester"]+semesters
                    choice=left.selectbox("Semester",sem_options,format_func=lambda s:f"Semester {s}" if s!="Choose semester" else s,key="import_sem_"+token)
                    selection_sem="" if choice=="Choose semester" else choice
                    if not selection_sem:
                        ready=False
                else:
                    left.caption("No semester labels detected in this document.")
                section_options=sections_for(candidates,selection_sem)
                choice=right.selectbox("Section",["All sections"]+section_options,disabled=not ready,key="import_sec_"+token+"_"+selection_sem)
                selection_section="" if choice=="All sections" else choice
                if semesters and not selection_sem:
                    st.info("Choose one semester to avoid mixing sections from different batches.")
                else:
                    st.caption("Choose the classes you want to import. You can edit their details in the preview.")
            elif mode.startswith("Text request"):
                prompt=st.text_area("Tell AI what to extract",placeholder="Extract Section A8 from 5th semester.",key="structured_request_"+token)
                st.caption("Local rules recognize section and semester names; this mode does not run a language model.")
                ready=bool(candidates and prompt.strip())
            else:
                with st.container(border=True):
                    st.subheader("Local AI assistant")
                    st.caption("Run AI on this computer. No API key is required.")
                    if st.button("Check AI connection",icon=":material/refresh:",width="stretch"):
                        try:
                            with st.spinner("Checking local Ollama…"):
                                names=ai.installed_models()
                            st.session_state.ollama_connection={"models":names,"error":""}
                        except ai.AIError as e:
                            st.session_state.ollama_connection={"models":[],"error":str(e)}
                    connection=st.session_state.get("ollama_connection",{})
                    names=connection.get("models",[])
                    if names:
                        st.success(f"Local Ollama is connected · {len(names)} installed model(s)")
                        default_index=names.index(ai.DEFAULT_MODEL) if ai.DEFAULT_MODEL in names else 0
                        model=st.selectbox("AI model",names,index=default_index,key="ollama_model_select")
                    elif connection.get("error"):
                        st.error(connection["error"])
                    else:
                        st.info("Open Ollama, download a local model, then check the connection.")
                    if not names:
                        st.code("ollama pull qwen2.5:3b",language="powershell")
                    prompt=st.text_area("Tell AI what to extract",placeholder="Extract Section A8 from 5th semester. Include days, times, instructors and rooms.",max_chars=ai.MAX_PROMPT_CHARS,key="ai_request_"+token)
                    if candidates:
                        left,right=st.columns(2)
                        if semesters:
                            choice=left.selectbox("Limit semester",["From prompt"]+semesters,key="ai_sem_"+token)
                            selection_sem="" if choice=="From prompt" else choice
                        else:
                            left.caption("No semester labels detected.")
                        choice=right.selectbox("Limit section",["From prompt"]+sections_for(candidates,selection_sem),key="ai_sec_"+token+"_"+selection_sem)
                        selection_section="" if choice=="From prompt" else choice
                        st.caption("AI selects original source rows rather than writing new timings or teachers. Use a narrow scope and check that no matching classes were missed.")
                    else:
                        st.warning("No structured rows found. AI will attempt to read the extracted text. Its proposed classes are not source-verified; compare each field with the document.")
                ready=bool(source["raw"].strip() and prompt.strip() and model)

            # Any change of file, extraction mode or filter makes the previous preview stale.
            scope=(token,mode,selection_sem,selection_section,prompt,model)
            preview=st.session_state.get("import_preview")
            if preview and preview["scope"]!=scope:
                st.session_state.pop("import_preview",None)
                preview=None
            if st.button("Prepare preview",type="primary",icon=":material/preview:",disabled=not ready,width="stretch"):
                st.session_state.pop("import_preview",None)
                preview=None
                try:
                    with st.spinner("Preparing selected sessions…"):
                        if mode=="Structured filters":
                            chosen=filter_document(candidates,selection_sem,selection_section)
                        elif mode.startswith("Text request"):
                            chosen=select(candidates,prompt)
                        else:
                            if candidates:
                                result=ai.select_with_ai(candidates,prompt,model,selection_sem,selection_section)
                                chosen=result.rows
                            else:
                                if len(source["raw"])>ai.MAX_INPUT_CHARS:
                                    raise ai.AIError("Extracted text is too long for this AI mode. Upload a smaller document or selected pages; no text was silently discarded.")
                                if model not in ai.installed_models():
                                    raise ai.AIError("Model no longer available. Check the AI connection again.")
                                chosen=select(local_ai(source["raw"],prompt,model),prompt)
                        st.session_state.import_rev=st.session_state.get("import_rev",0)+1
                        preview={"scope":scope,"rows":chosen,"rev":st.session_state.import_rev}
                        if mode=="AI prompt (local Ollama)":
                            if candidates:
                                preview["source_count"]=result.candidate_count
                            else:
                                preview["unverified_ai"]=True
                        st.session_state.import_preview=preview
                except Exception as e:
                    st.error(f"Could not prepare preview: {e}")

            if preview:
                st.divider()
                st.subheader("Review extracted entries")
                if "source_count" in preview:
                    st.info(f"AI selected {len(preview['rows'])} of {preview['source_count']} scoped source sessions. Selections can be incomplete; compare against the source before saving.")
                if preview.get("unverified_ai"):
                    st.warning("AI-generated text extraction is unverified. Compare every class, time, section, room and instructor with the original document.")
                if not preview["rows"]:
                    st.warning("No classes match the selected scope. Change the semester or section and prepare a new preview.")
                else:
                    st.caption("Adjust any incorrect cells before saving. Course, section, day and valid timings are required.")
                    df=editor(frame(preview["rows"]),"import_editor_"+str(preview["rev"]))
                    valid,errors=read_rows(df.fillna(""))
                    missing=sum(not r.faculty or not r.room or r.faculty.strip().casefold() in {"tba","tbd","unknown","n/a"} or r.room.strip().casefold() in {"tba","tbd","unknown","n/a"} for r in valid)
                    issues=conflicts(valid)
                    a,b,c=st.columns(3)
                    a.metric("Valid sessions",len(valid))
                    b.metric("Needs resource details",missing)
                    c.metric("Conflicting pairs",len(issues))
                    if errors:
                        for err in errors: st.error(err)
                    if missing:
                        st.warning("Missing or TBA instructors/rooms can be saved for personal planning, but must be verified for reliable resource optimization.")
                    if issues:
                        st.warning("Overlapping sessions detected. Saving keeps the source timetable unchanged so you can review the conflicts.")
                        st.dataframe(detailed_conflicts(valid,issues),hide_index=True,width="stretch")
                    if valid and len(valid)<=80:
                        with st.expander("Weekly calendar preview"):
                            grid(valid,DAYS[:6]+(["Sunday"] if any(r.day=="Sunday" for r in valid) else []))
                    st.subheader("Save to workspace")
                    action=st.radio("Save imported entries",["Replace current timetable","Append to current timetable"],horizontal=True,key="import_action_"+str(preview["rev"]))
                    append=action.startswith("Append")
                    output,added,skipped=unique_import(rows,valid,append)
                    if skipped: st.info(f"{skipped} exact duplicate session(s) will be skipped.")
                    confirmed=True
                    if not append and rows:
                        confirmed=st.checkbox(f"Replace the {len(rows)} sessions currently in my timetable.",key="confirm_replace_"+str(preview["rev"]))
                    source_reviewed=True
                    if preview.get("unverified_ai") or "source_count" in preview:
                        source_reviewed=st.checkbox("I checked these AI-selected or extracted sessions against the original document.",key="confirm_ai_source_"+str(preview["rev"]))
                    if st.button("Confirm and save",type="primary",disabled=not valid or bool(errors) or not confirmed or not source_reviewed or (append and not added),width="stretch"):
                        st.session_state.rows=output
                        st.session_state.rev+=1
                        st.session_state.candidate=None
                        st.session_state.pop("import_preview",None)
                        st.session_state.import_notice=f"Imported {added} session(s). Current timetable: {len(output)} sessions."
                        st.rerun()

elif page in ("Schedule optimizer","Repair schedule"):
    is_repair=page=="Repair schedule"
    page_header(page,"Configure real teaching resources and search for a conflict-free, preference-aware timetable." if not is_repair else "Identify unavailable resources and repair only the sessions that need to change.")
    if not rows:
        st.info("Add or import sessions first.")
    else:
        prefix="repair" if is_repair else "optimizer"
        known_rooms=sorted({r.room for r in rows if r.room.strip().casefold() not in UNKNOWN_RESOURCES},key=str.casefold)
        known_faculty=sorted({r.faculty for r in rows if r.faculty.strip().casefold() not in UNKNOWN_RESOURCES},key=str.casefold)
        missing=[r for r in rows if resource_missing(r)]
        if missing:
            st.warning(f"{len(missing)} class session(s) have unknown instructor or room details. Complete them in My timetable before university-wide optimization.")
        st.subheader("Scheduling constraints")
        with st.container(border=True):
            room_text=st.text_input("Available rooms (comma-separated)",", ".join(known_rooms),key=prefix+"_rooms_"+str(st.session_state.rev),help="List only rooms that the institution has confirmed are available.")
            rooms=list(dict.fromkeys(x.strip() for x in room_text.split(",") if x.strip() and x.strip().casefold() not in UNKNOWN_RESOURCES))
            days=st.multiselect("Teaching days",DAYS,default=DAYS[:6],key=prefix+"_days")
            a,b,c=st.columns(3)
            earliest=a.time_input("Teaching starts",value=time(8,0),step=300,key=prefix+"_start")
            latest=b.time_input("Teaching ends",value=time(19,0),step=300,key=prefix+"_end")
            step=c.selectbox("Time-slot interval (minutes)",[15,30,60],index=1,key=prefix+"_step")
            allow_move=st.checkbox("Allow room changes",value=True,key=prefix+"_room_move")
            st.caption("Every required session retains its original duration. Original start times are also considered when they fit the teaching window.")
            blocked=[]
            blocks_valid=True
            unlock=False
            if is_repair:
                st.subheader("Resource unavailability")
                block_count=st.number_input("Number of unavailable resources",min_value=1,max_value=8,value=1,step=1,key="repair_block_count")
                for idx in range(int(block_count)):
                    key=f"repair_block_{idx}_"
                    with st.expander(f"Unavailability {idx+1}",expanded=True):
                        kind=st.radio("Unavailable resource",["room","faculty"],horizontal=True,key=key+"kind",format_func=lambda x:"Classroom" if x=="room" else "Instructor")
                        names=list(dict.fromkeys(known_rooms+rooms)) if kind=="room" else known_faculty
                        left,right=st.columns(2)
                        target=left.selectbox("Resource",names,key=key+"target_"+kind) if names else ""
                        off=right.selectbox("Unavailable on",DAYS,key=key+"off")
                        full=st.checkbox("Unavailable for the whole day",value=True,key=key+"full")
                        start_block=end_block=None
                        if not full:
                            a,b=st.columns(2)
                            start_block=a.time_input("Unavailable from",value=time(9),step=300,key=key+"start").strftime("%H:%M")
                            end_block=b.time_input("Unavailable until",value=time(12),step=300,key=key+"end").strftime("%H:%M")
                        if not target:
                            blocks_valid=False
                            st.warning("Choose a known resource.")
                        else:
                            try:
                                block=ResourceBlock(kind,target,off,start_block,end_block)
                                if block not in blocked:
                                    blocked.append(block)
                            except ValueError as e:
                                blocks_valid=False
                                st.error(str(e))
                unlock=st.checkbox("Allow changes to unaffected sessions if necessary",value=False,key="repair_unlock")
                st.caption("By default, all unaffected sessions are locked. Unlock only when the restricted repair cannot schedule every class.")
        with st.expander("Preference priorities and search budget",expanded=True):
            a,b,c=st.columns(3)
            day_weight=a.slider("Keep original day",0,10,6,key=prefix+"_day_weight")
            time_weight=b.slider("Keep original start time",0,10,4,key=prefix+"_time_weight")
            room_weight=c.slider("Keep original room",0,10,2,key=prefix+"_room_weight")
            budget=st.selectbox("Search budget (seconds)",[3,5,10],key=prefix+"_budget")
            st.caption("Repair prioritizes scheduled count, then unchanged assignments, then weighted preferences." if is_repair else "Higher weights give a preference more importance. The number of scheduled classes always takes priority over preference points.")
        policy=None
        try:
            policy=SchedulePolicy(earliest=earliest.strftime("%H:%M"),latest=latest.strftime("%H:%M"),slot_minutes=step,day_weight=day_weight,time_weight=time_weight,room_weight=room_weight,allow_room_changes=allow_move)
        except ValueError as e:
            st.error(str(e))
        if is_repair and policy and blocks_valid and blocked and rows:
            affected=repair_affected(rows,rooms,days,blocked,policy)
            st.subheader("Impact analysis")
            st.info(f"{len(affected)} session(s) currently affected · {len(rows)-len(affected)} unaffected.")
            if affected:
                with st.expander("Affected sessions and reasons",expanded=True):
                    impact=[{"Session":i+1,"Course":rows[i].course,"Section":rows[i].section,"Reason":"; ".join(reasons)} for i,reasons in sorted(affected.items())]
                    st.dataframe(pd.DataFrame(impact),hide_index=True,width="stretch")
            else:
                st.caption("No original assignment violates the chosen unavailability or scheduling constraints.")
        settings=(st.session_state.rev,page,tuple(rooms),tuple(days),tuple(blocked),policy,budget,blocks_valid,unlock)
        candidate=st.session_state.candidate
        if candidate and (not isinstance(candidate,dict) or candidate.get("settings")!=settings):
            st.session_state.candidate=None
            candidate=None
        ready=bool(rooms and days and policy and not missing and (not is_repair or (blocked and blocks_valid)))
        if st.button("Find conflict-free schedule",type="primary",disabled=not ready,width="stretch"):
            st.session_state.candidate=None
            candidate=None
            try:
                with st.spinner("Searching with CSP, MRV, forward checking and utility optimization…"):
                    if is_repair:
                        output,metrics=repair_schedule(rows,rooms,days,blocked,policy=policy,allow_move_unaffected=unlock,seconds_limit=budget)
                    else:
                        output,metrics=solve(rows,rooms,days,policy=policy,seconds_limit=budget)
                candidate={"output":output,"metrics":metrics,"settings":settings}
                st.session_state.candidate=candidate
            except ValueError as e:
                st.error(f"Cannot {'repair' if is_repair else 'optimize'}: {e}")
        if candidate:
            output,m=candidate["output"],candidate["metrics"]
            st.divider()
            st.subheader("Repair result" if is_repair else "Optimization result")
            a,b,c,d=st.columns(4)
            a.metric("Scheduled",f"{m['scheduled']}/{m['requested']}")
            b.metric("Conflicts",m["conflicts"],delta=m["conflicts"]-len(conflicts(rows)),delta_color="inverse")
            c.metric("Preferences retained",f"{m['preference_pct']}%")
            d.metric("Solve time",f"{m['seconds']:.3f}s")
            safe_to_apply=m["complete"] and m["conflicts"]==0 and m.get("blocked_assignments",0)==0
            if safe_to_apply:
                st.success("All required sessions scheduled without resource conflicts or unavailability violations." if is_repair else "All required sessions scheduled without resource conflicts.")
            else:
                st.error("Incomplete or invalid schedule: the current timetable cannot be replaced.")
                if is_repair and not unlock:
                    st.info("If no complete repair is found, try unlocking unaffected sessions or widening the available room/day/time options.")
            if is_repair:
                a,b,c,d=st.columns(4)
                a.metric("Affected sessions",m["affected_count"])
                b.metric("Changed sessions",m["changed_count"])
                c.metric("Unchanged sessions",m["unchanged_count"])
                d.metric("Unavailable resource violations",m["blocked_assignments"])
                st.caption(f"Locked original sessions: {m['locked_count']} · Unaffected sessions moved: {m['unaffected_moved']}")
                if m["changes"]:
                    with st.expander("Repair changes and reasons",expanded=True):
                        changes=pd.DataFrame(m["changes"])
                        st.dataframe(changes,hide_index=True,width="stretch")
                        st.download_button("Export repair change report (CSV)",changes.to_csv(index=False),"repair_changes.csv","text/csv")
                elif safe_to_apply:
                    st.info("No assignment changes were necessary.")
            if m["unscheduled"]:
                st.warning("Unscheduled: "+", ".join(m["unscheduled"]))
            if m["search_limited"]:
                st.warning("Search budget reached. Best feasible result shown; global optimality is not guaranteed.")
            elif m["optimality_proven"]:
                st.caption("Minimum disruption is proven within the configured finite domain and locks." if is_repair else "Search completed; the best objective within the configured finite domain is proven.")
            st.write("Preference breakdown")
            a,b,c=st.columns(3)
            for col,label,key in [(a,"Original day","day_retained_pct"),(b,"Original start time","time_retained_pct"),(c,"Original room","room_retained_pct")]:
                col.caption(f"{label} · {m[key]}%")
                col.progress(m[key]/100)
            st.caption(f"Utility: {m['objective_score']}/{m['max_possible_score']} points · {m['nodes']} search states · {m['constraint_checks']} candidate checks")
            st.dataframe(frame(output),hide_index=True,width="stretch")
            if output:
                with st.expander("Weekly calendar preview",expanded=True):
                    grid(output,days)
            if m["complete"] and not is_repair:
                changes=[]
                for before,after in zip(rows,output):
                    old=(before.day,minutes(before.start),before.room.casefold())
                    new=(after.day,minutes(after.start),after.room.casefold())
                    if old!=new:
                        changes.append({"Course":before.course,"Section":before.section,"Original":f"{before.day} {before.start}–{before.end} · {before.room}","Proposed":f"{after.day} {after.start}–{after.end} · {after.room}"})
                with st.expander(f"Changed sessions ({len(changes)})"):
                    if changes:
                        st.dataframe(pd.DataFrame(changes),hide_index=True,width="stretch")
                    else:
                        st.info("All original assignments were preserved.")
            st.download_button("Export proposed schedule (CSV)",csv_bytes(output),"proposed_schedule.csv","text/csv",disabled=not output)
            if st.button("Apply this schedule",type="primary",disabled=not safe_to_apply,width="stretch"):
                st.session_state.rows=output
                st.session_state.rev+=1
                st.session_state.candidate=None
                st.rerun()

else:
    page_header("Algorithm evaluation","Measure scheduling quality and computational cost against the greedy baseline.")
    scenario_labels={
        "all":"All five synthetic scenarios",
        "clean":"Clean timetable",
        "sample_clashes":"Sample clashes",
        "congested":"Congested timetable",
        "faculty_outage":"Faculty unavailable",
        "capacity_limited":"Limited capacity",
        "active":"Current timetable",
    }
    demos=demo_cases()
    a,b,c=st.columns([2,1,1])
    selection=a.selectbox("Benchmark scenario",list(scenario_labels),format_func=lambda k:scenario_labels[k],key="eval_case")
    repeats=b.number_input("Trials per algorithm",min_value=1,max_value=3,value=1,step=1,key="eval_repeats")
    budget=c.selectbox("Time budget per run (s)",[0.5,1.0,2.0],index=1,key="eval_budget")
    if selection=="active":
        cases=(workspace_case(rows),) if rows else ()
    else:
        cases=demos if selection=="all" else tuple(x for x in demos if x.name==selection)
    st.caption(f"{len(cases)*2*int(repeats)} paired algorithm trials. Both algorithms use identical rooms, days, teaching windows and utility weights.")
    if len(cases)==1:
        st.caption(cases[0].description)
    if selection=="active":
        st.caption("Uses only the active timetable's listed rooms and teaching days. Your workspace will not be changed.")
    ready=bool(cases) and not (selection=="active" and any(resource_missing(r) for r in rows))
    if not ready:
        st.info("Load class sessions with complete room and instructor details first.")
    # A result belongs to its scenario, configuration and, for private data, current revision.
    signature=(selection,int(repeats),float(budget),st.session_state.rev if selection=="active" else None)
    previous=st.session_state.get("evaluation_result")
    if previous and previous["signature"]!=signature:
        st.session_state.pop("evaluation_result",None)
        previous=None
    if st.button("Run baseline comparison",type="primary",width="stretch",disabled=not ready):
        st.session_state.pop("evaluation_result",None)
        previous=None
        try:
            with st.spinner("Running measured greedy and CSP trials..."):
                trials=run_suite(cases,repeats=int(repeats),seconds_limit=float(budget))
            previous={"signature":signature,"trials":trials,"summary":summarize(trials)}
            st.session_state.evaluation_result=previous
        except (ValueError,RecursionError) as e:
            st.error(f"Cannot evaluate this timetable: {e}")
    if previous:
        trials=previous["trials"]
        summary=pd.DataFrame(previous["summary"])
        valid=sum(r["valid"] for r in trials)
        complete=sum(r["complete"] for r in trials)
        limited=sum(r["search_limited"] for r in trials)
        st.subheader("Measured results")
        a,b,c,d=st.columns(4)
        a.metric("Valid trials",f"{valid}/{len(trials)}")
        b.metric("Complete trials",f"{complete}/{len(trials)}")
        c.metric("Worst output conflicts",max(r["conflicts"] for r in trials))
        d.metric("Budget-limited trials",limited)
        if valid!=len(trials):
            st.error("At least one produced schedule failed independent validation. Inspect the trial details.")
        elif complete!=len(trials):
            st.warning("Some valid schedules are incomplete. Zero conflicts alone does not mean every class was scheduled.")
        else:
            st.success("Every measured trial scheduled all requested classes and passed constraint validation.")
        if limited:
            st.info("Some searches reached their budget; those results do not prove global optimality.")
        # Make each metric legible on its own scale and present exact values in a table.
        chart_data=summary.copy()
        chart_data["Scenario"]=chart_data.scenario.map({**scenario_labels,"active_workspace":"Current timetable"})
        chart_data["Algorithm"]=chart_data.algorithm.map({"greedy":"Greedy","optimized":"CSP optimizer"})
        def comparison_chart(field,title,unit,percent=False):
            y=alt.Y(field+":Q",title=unit,scale=alt.Scale(domain=[0,100] if percent else alt.Undefined,zero=True))
            chart=alt.Chart(chart_data).mark_bar(cornerRadiusTopLeft=3,cornerRadiusTopRight=3).encode(
                x=alt.X("Scenario:N",title=None,axis=alt.Axis(labelAngle=-20,labelLimit=160)),
                xOffset=alt.XOffset("Algorithm:N",sort=["Greedy","CSP optimizer"]),
                y=y,
                color=alt.Color("Algorithm:N",scale=alt.Scale(domain=["Greedy","CSP optimizer"],range=["#94a3b8","#6356dc"]),legend=alt.Legend(title=None,orient="top")),
                tooltip=[alt.Tooltip("Scenario:N"),alt.Tooltip("Algorithm:N"),alt.Tooltip(field+":Q",title=unit,format=".4f" if unit=="Seconds" else ".2f")],
            ).properties(title=title,height=220)
            st.altair_chart(chart,width="stretch")
        a,b=st.columns(2)
        with a:
            comparison_chart("median_preference_pct","Preference satisfaction","Percent",True)
            comparison_chart("max_conflicts","Maximum output conflicts","Overlapping pairs")
        with b:
            comparison_chart("median_completion_pct","Scheduling completion","Percent",True)
            comparison_chart("median_seconds","Median solve time","Seconds")
        st.subheader("Scenario comparison")
        visible=chart_data[["Scenario","Algorithm","requested","initial_conflicts","median_scheduled","max_unassigned","max_conflicts","median_preference_pct","median_seconds","valid_runs","complete_runs","limited_runs","proven_runs"]].rename(columns={
            "requested":"Required","initial_conflicts":"Input conflicts","median_scheduled":"Median scheduled",
            "max_unassigned":"Worst unassigned","max_conflicts":"Worst conflicts","median_preference_pct":"Preference %",
            "median_seconds":"Median seconds","valid_runs":"Valid trials","complete_runs":"Complete trials",
            "limited_runs":"Limited trials","proven_runs":"Optimality proven",
        })
        st.dataframe(visible,hide_index=True,width="stretch")
        st.caption("Utility awards original day (6), start time (4) and room (2); unassigned sessions earn no utility. The original number of sessions is the denominator. Greedy and CSP use the same policy; greedy may be faster. Results vary by hardware and search budget.")
        with st.expander("All measured trials"):
            st.dataframe(pd.DataFrame(trials),hide_index=True,width="stretch")
            st.caption("The search-state counters for chronological greedy and CSP have different meanings. Compare candidate checks and runtime as well.")
        a,b=st.columns(2)
        a.download_button("Download summary (CSV)",summary.to_csv(index=False),"benchmark_summary.csv","text/csv",key="eval_summary_csv")
        b.download_button("Download all trials (CSV)",pd.DataFrame(trials).to_csv(index=False),"benchmark_trials.csv","text/csv",key="eval_trials_csv")
