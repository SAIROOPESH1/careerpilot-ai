import re

from ml.matching import requirements, skills


def analyze(text, role, target):
    sections = {}
    for key, pattern in {
        "Education": "education|academic background|qualifications",
        "Experience": "(?:work |professional )?experience|internships?",
        "Projects": "(?:personal |academic )?projects?",
        "Certifications": "certifications?|certificates",
        "Skills": "(?:technical )?skills",
    }.items():
        match = re.search(
            r"(?im)^\s*(?:" + pattern + r")\s*:?\s*(.*(?:\n.*){0,2})", text
        )
        if match:
            sections[key] = match.group(1)[:350].strip()
    detected = skills(text)
    if detected:
        sections["Skills"] = ", ".join(detected)
    missing = sorted(set.union(*requirements(target or role)) - set(detected))
    tips = [
        "Consider a " + k.lower() + " section if applicable."
        for k in ["Education", "Projects", "Skills", "Experience", "Certifications"]
        if k not in sections
    ]
    bullet = next(
        (
            line.strip(" •-*")
            for line in text.splitlines()
            if line.strip().startswith(("•", "-", "*"))
        ),
        None,
    )
    tips.append(
        f"For {role}, lead with your contribution, tool and measurable outcome. Only include facts you can verify."
    )
    if missing:
        tips.append("Add evidence if available for " + ", ".join(missing))
    return dict(
        skills=detected,
        sections=sections,
        quality=len(sections) * 20,
        missing=missing,
        tips=tips,
        bullet=(bullet or "[Relevant project]")
        + " — using [tool you used], resulting in [verified outcome].",
    )
