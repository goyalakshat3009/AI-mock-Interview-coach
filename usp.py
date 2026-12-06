"""The two stand-out features. Plain Python, so every result can be explained."""
from rating import chance, has_skill, resume_score


def proof_map(resume, companies, evaluations):
    """Compare what the resume claims with what the interview answers showed.

    A graded answer counts for a skill when the question or its topic names the skill.
    """
    skills = {}
    for company in companies:
        for skill in company["required_skills"] + company["preferred_skills"]:
            skills.setdefault(skill.lower(), (skill, set()))[1].add(company["name"])
    rows = []
    for skill, wanted_by in skills.values():
        claimed = has_skill(skill, resume)
        scores = [e["score"] for e in evaluations
                  if has_skill(skill, f"{e['topic']}\n{e['question']}")]
        average = sum(scores) / len(scores) if scores else None
        if average is None:
            status = "Claimed, not tested" if claimed else "Missing"
        elif average >= 7:
            status = "Proven" if claimed else "Shown, but not on resume"
        elif average > 4:
            status = "Partly shown"
        else:
            status = "Claimed, but weak" if claimed else "Missing"
        rows.append({"Skill": skill.replace("|", " or "), "Status": status,
                     "Interview /10": "-" if average is None else f"{average:.1f}",
                     "Answers": len(scores), "Wanted by": len(wanted_by)})
    order = ["Claimed, but weak", "Missing", "Claimed, not tested", "Partly shown",
             "Shown, but not on resume", "Proven"]
    return sorted(rows, key=lambda r: (order.index(r["Status"]), -r["Wanted by"]))


def next_best_skills(items, interview=None, top=5):
    """What would learning each missing skill change?

    items is a list of (company, result of rate). Only eligible companies count,
    because a new skill cannot fix a cut-off such as CGPA.
    """
    gains = {}
    for company, result in items:
        if not result["eligible"]:
            continue
        level, before, _ = chance(result, interview)
        for group in ("required", "preferred"):
            for skill, found in result[group].items():
                if found:
                    continue
                changed = dict(result, **{group: dict(result[group], **{skill: True})})
                changed["score"] = resume_score(changed["required"], changed["preferred"],
                                                changed["quality"])
                new_level, after, _ = chance(changed, interview)
                entry = gains.setdefault(skill.lower(), {
                    "Skill": skill.replace("|", " or "), "Companies helped": 0,
                    "Total gain": 0, "Chance upgrades": []})
                entry["Companies helped"] += 1
                entry["Total gain"] += after - before
                if new_level != level:
                    entry["Chance upgrades"].append(f"{company['name']}: {level} to {new_level}")
    ranked = sorted(gains.values(),
                    key=lambda g: (-len(g["Chance upgrades"]), -g["Total gain"]))[:top]
    for entry in ranked:
        entry["Chance upgrades"] = "; ".join(entry["Chance upgrades"]) or "No level change"
    return ranked
