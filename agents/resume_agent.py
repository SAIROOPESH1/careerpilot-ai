import re

from ml.matching import requirements, skills


def analyze(text, role, target):
    sections = {}
    headings = {
        "Education": "education|academic background|qualifications",
        "Experience": "(?:work |professional )?experience|internships?",
        "Projects": "(?:personal |academic )?projects?",
        "Certifications": "certifications?|certificates",
        "Skills": "(?:technical )?skills",
    }
    # Split at headings, including "Skills: Python" on a single line.
    heading = re.compile(
        r"^[ \t]*("
        + "|".join(f"(?P<{key}>{pattern})" for key, pattern in headings.items())
        + r")[ \t]*(?::[ \t]*|$)",
        re.I | re.M,
    )
    text = text.replace("\r\n", "\n")
    matches = list(heading.finditer(text))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[match.end() : end].strip()
        if body:
            key = next(k for k, v in match.groupdict().items() if v)
            sections[key] = body[:350]
    detected = skills(text)
    if detected:
        sections["Skills"] = ", ".join(detected)
    missing = sorted(set.union(*requirements(target or role)) - set(detected))
    tips = [
        f"Add {k.lower()} details if applicable."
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
        bullet=(bullet or "[Relevant project]").rstrip(".")
        + " — using [tool you used], resulting in [verified outcome].",
    )
