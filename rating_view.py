"""The resume rating screen."""
import streamlit as st

from rating import (chance, extract_company, load_companies, rate, save_company,
                    suggest_fixes)
from usp import next_best_skills, proof_map

NUMBERS = ("min_cgpa", "min_10th", "min_12th", "max_backlogs")
LISTS = ("branches", "years", "required_skills", "preferred_skills")
LABELS = {
    "name": "Company name", "role": "Role", "min_cgpa": "Minimum CGPA (blank if none)",
    "min_10th": "Minimum 10th %", "min_12th": "Minimum 12th %",
    "max_backlogs": "Maximum active backlogs", "branches": "Eligible branches (comma separated)",
    "years": "Graduation years", "required_skills": "Required skills (Java|Python = either)",
    "preferred_skills": "Preferred skills", "other_conditions": "Other conditions",
}


def add_company():
    with st.expander("Add a company from its placement notice"):
        notice = st.text_area("Paste the placement notice or job description")
        if st.button("Fill the form with Groq", disabled=not notice.strip()):
            try:
                with st.spinner("Reading the notice..."):
                    found = extract_company(notice)
                for key in LABELS:
                    value = found[key]
                    if key in LISTS:
                        value = ", ".join(map(str, value))
                    st.session_state[f"new_{key}"] = "" if value is None else str(value)
            except Exception as error:
                st.error(f"Could not read the notice: {error}")
        st.caption("Check every field against the notice before saving.")
        values = {key: st.text_input(label, key=f"new_{key}") for key, label in LABELS.items()}
        if st.button("Save company"):
            bad = []
            for key in NUMBERS:
                try:
                    if values[key].strip():
                        float(values[key])
                except ValueError:
                    bad.append(LABELS[key])
            for key in LISTS:
                values[key] = [v.strip() for v in values[key].split(",") if v.strip()]
            if bad:
                st.error("Use numbers only in: " + ", ".join(bad))
            elif not values["name"].strip() or not values["required_skills"]:
                st.error("Company name and at least one required skill are needed.")
            else:
                save_company(values)
                st.success("Saved. Choose it in the company list above.")
                st.rerun()


SAMPLE_STUDENT = {"cgpa": 8.1, "tenth": 85.0, "twelfth": 82.0, "backlogs": 0,
                  "branch": "CSE", "year": 2027}


def student_details(sample):
    """Entered details are kept when you switch between modes."""
    st.subheader("Your details")
    start = SAMPLE_STUDENT if sample else {
        "cgpa": None, "tenth": None, "twelfth": None, "backlogs": 0, "branch": "", "year": 2027}
    prefix = "sample" if sample else "mine"
    saved = st.session_state.setdefault(f"{prefix}_student", dict(start))
    keys = {name: f"{prefix}_{name}" for name in start}
    for name, key in keys.items():
        if key not in st.session_state:
            st.session_state[key] = saved[name]
    a, b, c = st.columns(3)
    a.number_input("CGPA (out of 10)", 0.0, 10.0, None, 0.1, key=keys["cgpa"])
    b.number_input("10th %", 0.0, 100.0, None, 1.0, key=keys["tenth"])
    c.number_input("12th / diploma %", 0.0, 100.0, None, 1.0, key=keys["twelfth"])
    a.number_input("Active backlogs", 0, 50, None, key=keys["backlogs"])
    b.text_input("Branch (e.g. CSE)", key=keys["branch"])
    c.number_input("Graduation year", 2020, 2035, None, key=keys["year"])
    for name, key in keys.items():
        saved[name] = st.session_state[key]
    return dict(saved)


def show_rating(resume, interview=None, evaluations=(), sample=False):
    st.header("Resume rating for placements")
    if not resume:
        st.info("Upload your resume in the sidebar.")
        return
    student = student_details(sample)
    try:
        companies = load_companies()
    except (OSError, ValueError, TypeError, AttributeError) as error:
        st.error(f"A company file is damaged: {error}")
        return
    labels = [f"{c['name']} - {c['role']}" for c in companies]
    chosen = st.multiselect("Companies to compare", labels, default=labels[:3])
    add_company()

    if any(value is None for value in student.values()) or not student["branch"]:
        st.info("Fill in all your details to see the ratings.")
        return
    results = [(label, company, rate(resume, student, company))
               for label, company in zip(labels, companies) if label in chosen]
    if not results:
        return
    if interview is None:
        st.caption("Finish at least 3 answers in a mock interview to include that score.")
    elif not st.checkbox(f"Include my mock interview score ({interview}/100)", value=True):
        interview = None

    order = {"High": 0, "Medium": 1, "Low": 2, "Not eligible": 3}
    icons = {"High": "🟢", "Medium": "🟡", "Low": "🔴", "Not eligible": "⛔"}
    chances = {label: chance(r, interview) for label, _, r in results}
    results.sort(key=lambda item: (order[chances[item[0]][0]], -chances[item[0]][1]))

    st.subheader("Your chance, company by company")
    st.table([{"Company": company["name"], "Role": company["role"],
               "Chance": f"{icons[chances[label][0]]} {chances[label][0]}",
               "Readiness /100": chances[label][1], "Resume /100": r["score"],
               "Why": chances[label][2]}
              for label, company, r in results])
    st.caption(
        "High: readiness 75 or more. Medium: 55 to 74. Low: below 55. "
        "Readiness is the resume score (required skills 50, preferred 15, quality 35)"
        + ("." if interview is None else ", weighted 60%, plus your mock interview, 40%.")
        + " These are practice rules, not a real selection probability: competition, "
        "openings and each company's own tests are not known to this app.")

    st.subheader("🧪 Skill Proof Map")
    st.caption("Does your interview back up your resume? An answer counts for a skill only "
               "when the question or topic names it.")
    rows = proof_map(resume, [company for _, company, _ in results], evaluations)
    proven = sum(row["Status"] == "Proven" for row in rows)
    tested = sum(row["Answers"] > 0 for row in rows)
    a, b, c = st.columns(3)
    a.metric("Skills companies want", len(rows))
    b.metric("Tested in interview", tested)
    c.metric("Proven", proven)
    st.table(rows)

    st.subheader("🚀 Next Best Skill")
    best = next_best_skills([(company, r) for _, company, r in results], interview)
    if best:
        st.table(best)
        st.caption("Simulated with this app's own scoring rules: what changes if the skill "
                   "is learned and honestly added to your resume. Total gain is readiness "
                   "points summed over the companies helped.")
    else:
        st.info("No missing skills found among the companies you are eligible for.")

    st.subheader("Company details")
    for label, company, r in results:
        with st.expander(f"{label}: {chances[label][0]} chance, resume {r['score']}/100"):
            for name, need, have, passed in r["eligibility"]:
                st.write(f"{'✅' if passed else '❌'} {name}: needs {need}, you have {have}")
            if company["other_conditions"]:
                st.warning(f"Check yourself: {company['other_conditions']}")
            for title, key in (("Required skills", "required"), ("Preferred skills", "preferred")):
                if r[key]:
                    st.markdown(f"**{title}**")
                    st.write("  ".join(f"{'✅' if ok else '❌'} {s.replace('|', ' or ')}"
                                       for s, ok in r[key].items()))
            st.markdown(f"**Resume quality: {r['quality']}/100**")
            for name, passed, _ in r["checks"]:
                st.write(f"{'✅' if passed else '❌'} {name}")
            # keyed by resume and company, so old advice is never shown for new data
            key = f"fix_{hash((resume, str(company)))}"
            if st.button("Suggest fixes with Groq", key=f"button_{label}"):
                try:
                    with st.spinner("Reviewing your resume..."):
                        st.session_state[key] = suggest_fixes(resume, company, r)
                except Exception as error:
                    st.error(f"Could not get suggestions: {error}")
            if key in st.session_state:
                st.markdown(st.session_state[key])
